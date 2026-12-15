from fastapi.testclient import TestClient

from app.database import connect
from app.main import create_app


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_repeated_init_does_not_duplicate_users(db_path):
    create_app(db_path)
    create_app(db_path)
    with connect(db_path) as conn:
        rows = conn.execute("SELECT id, name FROM users ORDER BY id").fetchall()
    assert [tuple(r) for r in rows] == [(1, "Agent A"), (2, "Agent B")]


def test_app_uses_given_db_path(db_path):
    with TestClient(create_app(db_path)) as c:
        assert c.get("/health").status_code == 200
    assert db_path.exists()
