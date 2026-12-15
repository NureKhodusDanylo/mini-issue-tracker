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


# --- Slice B: partial update, status, assignee ----------------------------------


def _close(client, issue_id):
    assert client.patch(f"/issues/{issue_id}/status", json={"status": "CLOSED"}).status_code == 200


def test_t07_patch_changes_only_sent_fields(client, make_issue):
    """T07 / AC-03-01."""
    issue = make_issue("Login fails", description="500 after submit")
    r = client.patch(f"/issues/{issue['id']}", json={"priority": "high"})
    assert r.status_code == 200
    assert r.json() == {**issue, "priority": "high"}
    assert client.get(f"/issues/{issue['id']}").json() == {**issue, "priority": "high"}


@pytest.mark.parametrize("field", ["title", "description", "priority"])
def test_t07_null_is_rejected_for_non_nullable_fields(client, make_issue, field):
    """T07 / AC-03-03."""
    issue = make_issue()
    r = client.patch(f"/issues/{issue['id']}", json={field: None})
    assert r.status_code == 422
    assert client.get(f"/issues/{issue['id']}").json() == issue


def test_patch_is_atomic_when_one_field_is_invalid(client, make_issue):
    """AC-03-02: a valid and an invalid change together -> nothing is saved."""
    issue = make_issue()
    r = client.patch(
        f"/issues/{issue['id']}", json={"title": "Valid new title", "priority": "urgent"}
    )
    assert r.status_code == 422
    assert client.get(f"/issues/{issue['id']}").json() == issue


def test_t08_assign_unassign_and_unknown_assignee(client, make_issue):
    """T08 / AC-05-01..AC-05-03."""
    issue = make_issue()
    url = f"/issues/{issue['id']}"
    assert client.patch(url, json={"assignee_id": 2}).json()["assignee_id"] == 2
    assert client.patch(url, json={"assignee_id": None}).json()["assignee_id"] is None
    client.patch(url, json={"assignee_id": 1})
    for bad in (3, 0, -1, "1", True):
        assert client.patch(url, json={"assignee_id": bad}).status_code == 422
    assert client.get(url).json()["assignee_id"] == 1


@pytest.mark.parametrize(
    ("path", "target", "expected"),
    [
        ([], "OPEN", 200),
        ([], "IN_PROGRESS", 200),
        ([], "CLOSED", 200),
        (["IN_PROGRESS"], "OPEN", 409),
        (["IN_PROGRESS"], "IN_PROGRESS", 200),
        (["IN_PROGRESS"], "CLOSED", 200),
        (["CLOSED"], "OPEN", 409),
        (["CLOSED"], "IN_PROGRESS", 409),
        (["CLOSED"], "CLOSED", 200),
    ],
)
def test_t09_t10_full_state_matrix(client, make_issue, path, target, expected):
    """T09, T10 / AC-04-01..AC-04-03: all 9 pairs of requirements.md §6."""
    issue = make_issue()
    url = f"/issues/{issue['id']}/status"
    for step in path:
        assert client.patch(url, json={"status": step}).status_code == 200
    before = client.get(f"/issues/{issue['id']}").json()
    r = client.patch(url, json={"status": target})
    assert r.status_code == expected
    after = client.get(f"/issues/{issue['id']}").json()
    if expected == 200:
        assert after["status"] == target
    else:
        assert after == before


def test_t10_closed_cannot_reopen(client, make_issue):
    """T10 / AC-04-02."""
    issue = make_issue()
    _close(client, issue["id"])
    r = client.patch(f"/issues/{issue['id']}/status", json={"status": "OPEN"})
    assert r.status_code == 409
    assert r.json() == {"detail": "Transition CLOSED -> OPEN is not allowed"}
    assert client.get(f"/issues/{issue['id']}").json()["status"] == "CLOSED"


@pytest.mark.parametrize("body", [{"status": "DONE"}, {"status": "open"}, {"status": None}, {}])
def test_unknown_status_value_is_422(client, make_issue, body):
    """AC-04-04."""
    issue = make_issue()
    assert client.patch(f"/issues/{issue['id']}/status", json=body).status_code == 422
    assert client.get(f"/issues/{issue['id']}").json()["status"] == "OPEN"


def test_closed_issue_cannot_be_edited(client, make_issue):
    """AC-03-04, D-07."""
    issue = make_issue()
    _close(client, issue["id"])
    for body in ({"title": "Another title"}, {"assignee_id": 1}):
        r = client.patch(f"/issues/{issue['id']}", json=body)
        assert r.status_code == 409
    assert client.get(f"/issues/{issue['id']}").json()["title"] == issue["title"]


@pytest.mark.parametrize(
    "body", [{}, {"foo": 1}, {"status": "CLOSED"}, {"id": 7}, {"created_at": "x"}]
)
def test_t14_empty_unknown_or_status_in_generic_patch(client, make_issue, body):
    """T14 / AC-03-03, D-03, D-05."""
    issue = make_issue()
    assert client.patch(f"/issues/{issue['id']}", json=body).status_code == 422
    assert client.get(f"/issues/{issue['id']}").json() == issue


def test_check_order_404_before_422_before_409(client, make_issue):
    """D-04: missing issue + invalid body -> 404; closed issue + invalid body -> 422."""
    assert client.patch("/issues/999", json={"priority": "urgent"}).status_code == 404
    assert client.patch("/issues/999/status", json={"status": "DONE"}).status_code == 404
    issue = make_issue()
    _close(client, issue["id"])
    assert client.patch(f"/issues/{issue['id']}", json={"priority": "urgent"}).status_code == 422


def test_patch_title_with_apostrophe_is_stored_as_is(client, make_issue):
    """Review of lab02-ai-draft: SQL must be parameterized (NFR-04)."""
    issue = make_issue("O'Brien cannot log in")
    r = client.patch(f"/issues/{issue['id']}", json={"title": "O'Brien's form'); --"})
    assert r.status_code == 200
    assert client.get(f"/issues/{issue['id']}").json()["title"] == "O'Brien's form'); --"
    assert len(client.get("/issues").json()) == 1


def test_error_messages_match_contract(client, make_issue):
    """api-contract.md §2 and §3.6 examples."""
    r = client.post("/issues", json={"title": "ab", "status": "CLOSED"})
    assert r.json()["errors"] == [
        {"field": "title", "message": "length must be 3..120 after trimming"},
        {"field": "status", "message": "field is not allowed"},
    ]
    issue = make_issue()
    r = client.patch(f"/issues/{issue['id']}", json={"priority": "urgent"})
    assert r.json() == {
        "detail": "Validation failed",
        "errors": [{"field": "priority", "message": "must be one of: low, medium, high"}],
    }
