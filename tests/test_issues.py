"""Slices A and B: issues (T01–T03, T07–T10, T13, T14)."""

import re

import pytest
from fastapi.testclient import TestClient

from app.main import create_app

UTC = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


# --- Slice A: create and read -------------------------------------------------


def test_t01_create_with_minimal_body(client):
    """T01 / AC-01-01, AC-01-04."""
    r = client.post("/issues", json={"title": "Login fails"})
    assert r.status_code == 201
    body = r.json()
    assert body["id"] > 0
    assert body["status"] == "OPEN"
    assert body["priority"] == "medium"
    assert body["description"] == ""
    assert body["assignee_id"] is None
    assert UTC.match(body["created_at"])


def test_create_with_explicit_priority(client):
    """AC-01-04."""
    r = client.post("/issues", json={"title": "Login fails", "priority": "high"})
    assert r.status_code == 201
    assert r.json()["priority"] == "high"


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("  ab  ", 422),
        ("abc", 201),
        ("  abc  ", 201),
        ("x" * 120, 201),
        ("x" * 121, 422),
        ("   ", 422),
    ],
)
def test_t02_title_boundaries_after_trim(client, title, expected):
    """T02 / AC-01-02, AC-01-03."""
    r = client.post("/issues", json={"title": title})
    assert r.status_code == expected
    if expected == 201:
        assert r.json()["title"] == title.strip()
    else:
        assert r.json()["errors"][0]["field"] == "title"
        assert client.get("/issues").json() == []


@pytest.mark.parametrize(
    ("length", "expected"), [(0, 201), (2000, 201), (2001, 422)]
)
def test_description_boundaries(client, length, expected):
    """AC-01-02, AC-01-03."""
    r = client.post("/issues", json={"title": "Login fails", "description": "d" * length})
    assert r.status_code == expected


@pytest.mark.parametrize(
    "extra",
    [
        {"status": "CLOSED"},
        {"id": 5},
        {"created_at": "2026-01-01T00:00:00Z"},
        {"assignee_id": 1},
        {"title": None},
        {"title": 123},
        {"description": None},
        {"priority": "HIGH"},
    ],
)
def test_create_rejects_forbidden_or_invalid_fields(client, extra):
    """AC-01-03, D-05, D-11."""
    r = client.post("/issues", json={"title": "Login fails", **extra})
    assert r.status_code == 422
    assert client.get("/issues").json() == []


def test_create_rejects_non_object_and_invalid_json(client):
    assert client.post("/issues", json=["Login fails"]).status_code == 422
    r = client.post("/issues", content=b"{", headers={"Content-Type": "application/json"})
    assert r.status_code == 422


def test_t03_list_and_details_match_created_data(client, make_issue):
    """T03 / AC-02-02, AC-02-03."""
    first = make_issue("First issue", description="one")
    second = make_issue("Second issue", priority="low")
    assert client.get("/issues").json() == [first, second]
    assert client.get(f"/issues/{second['id']}").json() == second
    r = client.get("/issues/999")
    assert r.status_code == 404
    assert r.json() == {"detail": "Issue 999 not found"}


def test_get_issue_with_non_integer_id(client):
    assert client.get("/issues/abc").status_code == 422


def test_users_directory(client):
    assert client.get("/users").json() == [
        {"id": 1, "name": "Agent A"},
        {"id": 2, "name": "Agent B"},
    ]


def test_t13_data_survives_restart(db_path):
    """T13 / AC-07-01, NFR-06."""
    with TestClient(create_app(db_path)) as c:
        created = c.post("/issues", json={"title": "Persisted"}).json()
    with TestClient(create_app(db_path)) as c:
        assert c.get(f"/issues/{created['id']}").json() == created
