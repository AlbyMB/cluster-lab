import psycopg
from fastapi.testclient import TestClient

from coordinator.main import app


def test_health_db_ok():
    with TestClient(app) as client:  # the `with` runs the lifespan
        r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "db": "ok"}


def test_health_db_down(monkeypatch):
    def boom(*args, **kwargs):
        raise psycopg.OperationalError("db down")
    
    with TestClient(app) as client:
        # the pool only exists once the app has started, so break it in here
        monkeypatch.setattr(app.state.pool, "connection", boom)
        r = client.get("/health")
    assert r.status_code == 503
    assert r.json()["db"] == "down"