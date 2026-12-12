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


def expire_lease(task_id):
    """Pretend 30s passed: move the lease expiry into the past (DB clock)."""
    with app.state.pool.connection() as conn:
        conn.execute(
            "UPDATE tasks SET lease_expires_at = now() - interval '1 second'"
            " WHERE id = %s",
            (task_id,),
        )


def task_row(task_id):
    with app.state.pool.connection() as conn:
        return conn.execute(
            "SELECT status, attempts, lease_expires_at IS NULL,"
            " finished_at IS NOT NULL FROM tasks WHERE id = %s",
            (task_id,),
        ).fetchone()


def test_expired_lease_can_be_claimed_again_with_incremented_attempts():
    with TestClient(app) as client:
        created = client.post(
            "/tasks", json={"kind": "lease-expiry-test", "payload": {}}
        )
        task_id = created.json()["tasks"][0]["id"]

        first = client.post("/tasks/lease")
        expire_lease(task_id)
        second = client.post("/tasks/lease")
        third = client.post("/tasks/lease")  # fresh lease again: nothing to hand out

    assert first.status_code == 200
    assert first.json()["id"] == task_id
    assert first.json()["attempts"] == 1
    assert second.status_code == 200
    assert second.json()["id"] == task_id
    assert second.json()["attempts"] == 2
    assert third.status_code == 204


def test_unexpired_lease_is_not_leased_again():
    with TestClient(app) as client:
        client.post("/tasks", json={"kind": "lease-expiry-test", "payload": {}})

        first = client.post("/tasks/lease")
        second = client.post("/tasks/lease")

    assert first.status_code == 200
    assert second.status_code == 204


def test_task_that_always_crashes_ends_up_dead():
    with TestClient(app) as client:
        created = client.post(
            "/tasks",
            json={"kind": "always-crashes", "payload": {}, "max_attempts": 3},
        )
        task_id = created.json()["tasks"][0]["id"]

        # Each round: a worker leases the task, then "crashes" (never completes).
        for attempt in range(1, 4):
            leased = client.post("/tasks/lease")
            assert leased.status_code == 200
            assert leased.json()["attempts"] == attempt
            expire_lease(task_id)

        after_last_crash = client.post("/tasks/lease")
        row = task_row(task_id)  # read before the client (and its pool) closes

    assert after_last_crash.status_code == 204
    # status, attempts, lease cleared, finished_at set
    assert row == ("dead", 3, True, True)


def test_dead_task_does_not_block_the_queue():
    with TestClient(app) as client:
        created = client.post(
            "/tasks",
            json=[
                {"kind": "always-crashes", "payload": {}, "max_attempts": 1},
                {"kind": "healthy", "payload": {}},
            ],
        )
        crash_id, healthy_id = [task["id"] for task in created.json()["tasks"]]

        client.post("/tasks/lease")  # takes crash_id (lowest id first)
        expire_lease(crash_id)
        next_lease = client.post("/tasks/lease")
        crash_status = task_row(crash_id)[0]

    assert next_lease.status_code == 200
    assert next_lease.json()["id"] == healthy_id
    assert crash_status == "dead"


def test_complete_task_twice_preserves_first_result_and_timestamp():
    with TestClient(app) as client:
        created = client.post(
            "/tasks", json={"kind": "complete-test", "payload": {}}
        )
        task_id = created.json()["tasks"][0]["id"]

        try:
            first = client.post(
                f"/tasks/{task_id}/complete", json={"result": {"score": 42}}
            )
            with app.state.pool.connection() as conn:
                original_finished_at = conn.execute(
                    "SELECT finished_at FROM tasks WHERE id = %s", (task_id,)
                ).fetchone()[0]

            second = client.post(
                f"/tasks/{task_id}/complete", json={"result": {"score": 0}}
            )

            with app.state.pool.connection() as conn:
                row = conn.execute(
                    "SELECT status, result, finished_at FROM tasks WHERE id = %s",
                    (task_id,),
                ).fetchone()
        finally:
            with app.state.pool.connection() as conn:
                conn.execute("DELETE FROM tasks WHERE id = %s", (task_id,))

    assert first.status_code == 200
    assert first.json() == {"id": task_id, "status": "done", "result": {"score": 42}}
    assert second.status_code == 200
    assert second.json() == first.json()
    assert row == ("done", {"score": 42}, original_finished_at)

def test_complete_unknown_task_returns_404():
    with TestClient(app) as client:
        r = client.post("/tasks/999999999/complete", json={"result": {}})
    assert r.status_code == 404