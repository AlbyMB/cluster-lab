import json
import random
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def run_worker(
    api_url="http://127.0.0.1:8000",
    interval=0.2,
    stop=None,
    work_seconds=(0.1, 1.0),
):
    api_url = api_url.rstrip("/")
    lease_url = f"{api_url}/tasks/lease"
    lease_request = Request(lease_url, method="POST")
    completed = 0
    while stop is None or not stop.is_set():
        try:
            with urlopen(lease_request, timeout=5) as response:
                task_data = response.read()
            if not task_data:
                time.sleep(interval)
                continue

            task = json.loads(task_data)
            time.sleep(random.uniform(*work_seconds))
            completion = Request(
                f"{api_url}/tasks/{task['id']}/complete",
                data=json.dumps(
                    {"result": {"worker": "hello", "task_id": task["id"]}}
                ).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(completion, timeout=5) as response:
                response.read()
            completed += 1
        except HTTPError as error:
            print(f"Coordinator returned {error.code}; retrying in {interval} seconds.")
            time.sleep(interval)
        except (URLError, OSError):
            print(f"Coordinator unavailable; retrying in {interval} seconds.")
            time.sleep(interval)
    return completed

if __name__ == "__main__":
    run_worker()