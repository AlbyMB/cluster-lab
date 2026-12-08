import socket
import threading
import time

import httpx
import psycopg
import uvicorn

from coordinator.db import DATABASE_URL
from coordinator.main import app
from worker.worker import run_worker

TASK_COUNT = 200
WORKER_COUNT = 8


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def count_done() -> int:
    with psycopg.connect(DATABASE_URL) as conn:
        return conn.execute(
            "SELECT count(*) FROM tasks WHERE status = 'done'"
        ).fetchone()[0]


def test_200_tasks_8_workers_each_completed_exactly_once():
    port = free_port()
    base_url = f"http://127.0.0.1:{port}"

    # run the real API inside this test, in a background thread
    server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    )
    server_thread = threading.Thread(target=server.run, daemon=True)
    server_thread.start()
    startup_deadline = time.time() + 10
    while not server.started:
        assert time.time() < startup_deadline, "API did not start"
        time.sleep(0.05)

    stop = threading.Event()
    counts = [0] * WORKER_COUNT
    threads = []

    def worker(index):
        counts[index] = run_worker(
            base_url, interval=0.05, stop=stop, work_seconds=(0.01, 0.05)
        )

    try:
        response = httpx.post(
            f"{base_url}/tasks",
            json=[
                {"kind": "exactly-once", "payload": {"n": n}}
                for n in range(TASK_COUNT)
            ],
        )
        assert response.status_code == 201

        threads = [
            threading.Thread(target=worker, args=(i,)) for i in range(WORKER_COUNT)
        ]
        for thread in threads:
            thread.start()

        deadline = time.time() + 60
        while count_done() < TASK_COUNT and time.time() < deadline:
            time.sleep(0.2)
    finally:
        stop.set()
        for thread in threads:
            thread.join(timeout=10)
        server.should_exit = True
        server_thread.join(timeout=10)

    with psycopg.connect(DATABASE_URL) as conn:
        rows = conn.execute("SELECT status, attempts FROM tasks").fetchall()

    assert len(rows) == TASK_COUNT
    assert all(status == "done" for status, _ in rows)  # nothing lost
    assert all(attempts == 1 for _, attempts in rows)  # nobody got the same task twice
    assert sum(counts) == TASK_COUNT  # workers' own tally matches
    assert max(counts) < TASK_COUNT  # the work was actually shared