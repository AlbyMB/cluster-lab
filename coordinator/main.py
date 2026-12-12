from contextlib import asynccontextmanager
from typing import Any

import psycopg
from fastapi import FastAPI, Request, Response
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

from coordinator.db import initialize_schema, make_pool


class TaskCreate(BaseModel):
    kind: str
    payload: dict[str, Any]
    max_attempts: int = Field(default=3, ge=1)


class TaskComplete(BaseModel):
    result: Any


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.pool = make_pool()
    app.state.pool.open()
    initialize_schema(app.state.pool)
    yield
    app.state.pool.close()


app = FastAPI(lifespan=lifespan)


@app.post("/tasks", status_code=201)
def enqueue_tasks(tasks: TaskCreate | list[TaskCreate], request: Request):
    batch = tasks if isinstance(tasks, list) else [tasks]
    created = []
    with request.app.state.pool.connection() as conn:
        for task in batch:
            row = conn.execute(
                """
                INSERT INTO tasks (kind, payload, max_attempts)
                VALUES (%s, %s, %s)
                RETURNING id, kind, payload, status, attempts, max_attempts, created_at
                """,
                (task.kind, Jsonb(task.payload), task.max_attempts),
            ).fetchone()
            created.append(
                dict(
                    zip(
                        ("id", "kind", "payload", "status", "attempts", "max_attempts", "created_at"),
                        row,
                    )
                )
            )
    return {"tasks": created}


@app.post("/tasks/lease")
def lease_task(request: Request):
    with request.app.state.pool.connection() as conn:
        # Expired leases with no attempts left go to the dead-letter state.
        conn.execute(
            """
            UPDATE tasks
            SET status = 'dead', lease_expires_at = NULL, finished_at = now()
            WHERE status = 'leased'
              AND lease_expires_at <= now()
              AND attempts >= max_attempts
            """
        )
        row = conn.execute(
            """
            WITH next_task AS (
                SELECT id
                FROM tasks
                WHERE status = 'queued'
                   OR (status = 'leased'
                       AND lease_expires_at <= now()
                       AND attempts < max_attempts)
                ORDER BY id
                LIMIT 1
                FOR UPDATE SKIP LOCKED
            )
            UPDATE tasks
            SET status = 'leased',
                attempts = tasks.attempts + 1,
                lease_expires_at = now() + interval '30 seconds'
            FROM next_task
            WHERE tasks.id = next_task.id
            RETURNING tasks.id, tasks.kind, tasks.payload, tasks.status,
                      tasks.attempts, tasks.max_attempts, tasks.created_at,
                      tasks.lease_expires_at
            """
        ).fetchone()

    if row is None:
        return Response(status_code=204)

    return dict(
        zip(
            (
                "id",
                "kind",
                "payload",
                "status",
                "attempts",
                "max_attempts",
                "created_at",
                "lease_expires_at",
            ),
            row,
        )
    )


@app.post("/tasks/{task_id}/complete")
def complete_task(task_id: int, task: TaskComplete, request: Request):
    with request.app.state.pool.connection() as conn:
        row = conn.execute(
            """
            UPDATE tasks
            SET status = 'done', result = %s, finished_at = now()
            WHERE id = %s AND status <> 'done'
            RETURNING id, status, result
            """,
            (Jsonb(task.result), task_id),
        ).fetchone()

        if row is None:
            row = conn.execute(
                "SELECT id, status, result FROM tasks WHERE id = %s", (task_id,)
            ).fetchone()

    if row is None:
        return Response(status_code=404)

    return {"id": row[0], "status": row[1], "result": row[2]}


@app.get("/health")
def health(request: Request, response: Response):
    try:
        with request.app.state.pool.connection(timeout=2) as conn:
            conn.execute("SELECT 1")
        return {"status": "ok", "db": "ok"}
    except psycopg.Error:
        response.status_code = 503
        return {"status": "degraded", "db": "down"}