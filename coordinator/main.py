from contextlib import asynccontextmanager

import psycopg
from fastapi import FastAPI, Request, Response

from coordinator.db import make_pool


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.pool = make_pool()
    app.state.pool.open()
    yield
    app.state.pool.close()


app = FastAPI(lifespan=lifespan)


@app.get("/health")
def health(request: Request, response: Response):
    try:
        with request.app.state.pool.connection(timeout=2) as conn:
            conn.execute("SELECT 1")
        return {"status": "ok", "db": "ok"}
    except psycopg.Error:
        response.status_code = 503
        return {"status": "degraded", "db": "down"}