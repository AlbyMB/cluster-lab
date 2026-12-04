import time
from urllib.error import URLError
from urllib.request import urlopen


def run_worker(api_url="http://127.0.0.1:8000", interval=2):
    health_url = f"{api_url.rstrip('/')}/health"
    while True:
        try:
            with urlopen(health_url, timeout=5) as response:
                print(response.read().decode("utf-8"))
        except (URLError, OSError):
            print(f"Coordinator unavailable; retrying in {interval} seconds.")
        time.sleep(interval)


if __name__ == "__main__":
    run_worker()