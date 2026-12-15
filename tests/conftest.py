import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def db_path(tmp_path):
    """Each test gets its own temporary SQLite file (NFR-03); data/app.db is never used."""
    return tmp_path / "test.db"


@pytest.fixture
def client(db_path):
    with TestClient(create_app(db_path)) as c:
        yield c


@pytest.fixture
def make_issue(client):
    def _make(title="Login fails", **fields):
        r = client.post("/issues", json={"title": title, **fields})
        assert r.status_code == 201, r.text
        return r.json()

    return _make
