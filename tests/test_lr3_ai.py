"""LR3 T_AI: gaps of T0 against LR1 acceptance criteria.

Origin: AI draft reports/lr3/t-ai-draft.txt; review decisions in docs/lab-03.md §3.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


def _snapshot(client):
    issues = client.get("/issues").json()
    comments = {i["id"]: client.get(f"/issues/{i['id']}/comments").json() for i in issues}
    return issues, comments


def test_ai01_patch_atomic_priority_with_unknown_assignee(client, make_issue):
    """AC-03-02 / M2: valid priority + unknown assignee -> 422, both fields unchanged after GET."""
    issue = make_issue(priority="medium")
    url = f"/issues/{issue['id']}"
    client.patch(url, json={"assignee_id": 1})
    before = client.get(url).json()
    assert before["priority"] == "medium" and before["assignee_id"] == 1

    r = client.patch(url, json={"priority": "high", "assignee_id": 999})

    assert r.status_code == 422
    after = client.get(url).json()
    assert after["priority"] == "medium"
    assert after["assignee_id"] == 1
    assert after == before


def test_ai02_restart_keeps_issue_and_comments(db_path):
    """AC-07-01: issue and its comments are the same after restart with the same DB file."""
    with TestClient(create_app(db_path)) as c:
        issue = c.post("/issues", json={"title": "Persisted", "description": "d"}).json()
        c.post(f"/issues/{issue['id']}/comments", json={"author_id": 1, "text": "first"})
        c.post(f"/issues/{issue['id']}/comments", json={"author_id": 2, "text": "second"})
        comments = c.get(f"/issues/{issue['id']}/comments").json()
    with TestClient(create_app(db_path)) as c:
        assert c.get(f"/issues/{issue['id']}").json() == issue
        assert c.get(f"/issues/{issue['id']}/comments").json() == comments


@pytest.mark.parametrize(
    ("method", "path", "body", "code"),
    [
        ("patch", "/issues/999", {"title": "Valid title"}, 404),
        ("post", "/issues/999/comments", {"author_id": 1, "text": "x"}, 404),
        ("patch", "/issues/{closed}", {"title": "Another title"}, 409),
        ("patch", "/issues/{closed}/status", {"status": "OPEN"}, 409),
        ("post", "/issues", {"title": "ab"}, 422),
        ("post", "/issues/{open}/comments", {"author_id": 5, "text": "x"}, 422),
        ("patch", "/issues/{open}", {"title": "New valid title", "priority": "urgent"}, 422),
        ("patch", "/issues/{open}/status", {"status": "DONE"}, 422),
    ],
)
def test_ai03_rejected_requests_do_not_change_data(client, make_issue, method, path, body, code):
    """AC-07-02: after a rejected request the number and content of issues and comments are unchanged."""
    opened = make_issue("Open issue")
    closed = make_issue("Closed issue")
    client.post(f"/issues/{opened['id']}/comments", json={"author_id": 1, "text": "c1"})
    client.patch(f"/issues/{closed['id']}/status", json={"status": "CLOSED"})
    before = _snapshot(client)

    url = path.format(open=opened["id"], closed=closed["id"])
    r = getattr(client, method)(url, json=body)

    assert r.status_code == code
    assert _snapshot(client) == before


@pytest.mark.parametrize("status", ["OPEN", "IN_PROGRESS", "CLOSED"])
def test_ai04_repeating_current_status_changes_nothing(client, make_issue, status):
    """AC-04-03: setting the current status again -> 200 and the whole issue is unchanged."""
    issue = make_issue(description="desc", priority="low")
    url = f"/issues/{issue['id']}"
    client.patch(url, json={"assignee_id": 2})
    if status != "OPEN":
        client.patch(f"{url}/status", json={"status": status})
    before = client.get(url).json()

    r = client.patch(f"{url}/status", json={"status": status})

    assert r.status_code == 200
    assert r.json() == before
    assert client.get(url).json() == before


def test_ai05_patch_with_same_values_is_success_without_changes(client, make_issue):
    """requirements §7: passed values equal to current ones -> 200, data unchanged."""
    issue = make_issue("Same values", description="d", priority="high")
    url = f"/issues/{issue['id']}"
    body = {"title": "Same values", "description": "d", "priority": "high", "assignee_id": None}

    r = client.patch(url, json=body)

    assert r.status_code == 200
    assert r.json() == issue
    assert client.get(url).json() == issue


@pytest.mark.parametrize(
    ("title", "code"),
    [("  ab  ", 422), ("abc", 200), ("  abc  ", 200), ("x" * 120, 200), ("x" * 121, 422)],
)
def test_ai06_patch_title_boundaries(client, make_issue, title, code):
    """AC-01-02 / §5.2 for PATCH: title 3..120 after trim; invalid title leaves the old one."""
    issue = make_issue("Original title")
    url = f"/issues/{issue['id']}"

    r = client.patch(url, json={"title": title})

    assert r.status_code == code
    expected = title.strip() if code == 200 else "Original title"
    assert client.get(url).json()["title"] == expected


@pytest.mark.parametrize("title", ["Save button", "O'Brien"])
def test_ai07_title_is_stored_exactly(client, title):
    """NFR-04 / M3: 201 and GET by the returned id reproduces the exact title."""
    r = client.post("/issues", json={"title": title})

    assert r.status_code == 201
    assert client.get(f"/issues/{r.json()['id']}").json()["title"] == title


def test_ai08_status_change_does_not_touch_other_fields(client, make_issue):
    """AC-04-01: status transition changes only status."""
    issue = make_issue("Status only", description="d", priority="high")
    url = f"/issues/{issue['id']}"
    client.patch(url, json={"assignee_id": 1})
    before = client.get(url).json()

    r = client.patch(f"{url}/status", json={"status": "IN_PROGRESS"})

    assert r.status_code == 200
    assert client.get(url).json() == {**before, "status": "IN_PROGRESS"}
