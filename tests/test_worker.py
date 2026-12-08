import json
from io import BytesIO
from urllib.parse import urlparse

import pytest

from worker import worker


def test_one_worker_drains_fifty_tasks(monkeypatch):
    tasks = [{"id": task_id} for task_id in range(50)]
    leased_ids = []
    completed = []
    work_delays = []
    poll_delays = []

    def fake_urlopen(request, timeout):
        url = request if isinstance(request, str) else request.full_url
        assert timeout == 5
        if url.endswith("/tasks/lease"):
            assert request.get_method() == "POST"
            if tasks:
                task = tasks.pop(0)
                leased_ids.append(task["id"])
                return BytesIO(json.dumps(task).encode("utf-8"))
            return BytesIO(b"")

        task_id = int(urlparse(url).path.split("/")[-2])
        payload = json.loads(request.data)
        completed.append((task_id, payload["result"]))
        return BytesIO(b"{}")

    def fake_work_delay(minimum, maximum):
        assert (minimum, maximum) == (0.1, 1.0)
        return minimum

    def fake_sleep(seconds):
        if len(completed) < 50:
            work_delays.append(seconds)
            return
        poll_delays.append(seconds)
        if len(completed) == 50:
            raise KeyboardInterrupt

    monkeypatch.setattr(worker, "urlopen", fake_urlopen)
    monkeypatch.setattr(worker.random, "uniform", fake_work_delay)
    monkeypatch.setattr(worker.time, "sleep", fake_sleep)

    with pytest.raises(KeyboardInterrupt):
        worker.run_worker("http://coordinator:8000", interval=0.2)

    assert leased_ids == list(range(50))
    assert [task_id for task_id, _ in completed] == leased_ids
    assert all(
        result == {"worker": "hello", "task_id": task_id}
        for task_id, result in completed
    )
    assert work_delays == [0.1] * 50
    assert poll_delays == [0.2]