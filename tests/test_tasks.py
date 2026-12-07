from fastapi.testclient import TestClient

from coordinator.main import app


def test_enqueue_one_and_batch_of_ten_tasks():
    with TestClient(app) as client:
        single = client.post(
            "/tasks", json={"kind": "test", "payload": {"number": 0}}
        )
        batch = client.post(
            "/tasks",
            json=[
                {"kind": "test", "payload": {"number": number}}
                for number in range(1, 10)
            ],
        )

        assert single.status_code == 201
        assert batch.status_code == 201
        task_ids = [single.json()["tasks"][0]["id"]] + [
            task["id"] for task in batch.json()["tasks"]
        ]

        with app.state.pool.connection() as conn:
            rows = conn.execute(
                "SELECT id, status FROM tasks WHERE id = ANY(%s)", (task_ids,)
            ).fetchall()
            conn.execute("DELETE FROM tasks WHERE id = ANY(%s)", (task_ids,))

    assert len(rows) == 10
    assert {status for _, status in rows} == {"queued"}


def test_lease_returns_distinct_tasks_and_empty_queue_is_no_content():
    with TestClient(app) as client:
        created = client.post(
            "/tasks",
            json=[
                {"kind": "lease-test", "payload": {"number": number}}
                for number in range(2)
            ],
        )
        task_ids = [task["id"] for task in created.json()["tasks"]]

        try:
            first = client.post("/tasks/lease")
            second = client.post("/tasks/lease")
            empty = client.post("/tasks/lease")

            assert first.status_code == 200
            assert second.status_code == 200
            assert first.json()["id"] != second.json()["id"]
            assert empty.status_code == 204

            with app.state.pool.connection() as conn:
                rows = conn.execute(
                    """
                    SELECT status, lease_expires_at > now()
                    FROM tasks
                    WHERE id = ANY(%s)
                    """,
                    (task_ids,),
                ).fetchall()
        finally:
            with app.state.pool.connection() as conn:
                conn.execute("DELETE FROM tasks WHERE id = ANY(%s)", (task_ids,))

    assert rows == [("leased", True), ("leased", True)]