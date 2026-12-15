"""LR3: own scenarios of team members (one or more per member, written without AI)."""

from fastapi.testclient import TestClient

from app.main import create_app


def test_team_kuznetsov_list_order_preserved_after_patch(client, make_issue):
    """AC-02-02, D-06: list without filters stays in creation order even after PATCH on second issue. Автор: Кузнецов Герман."""
    first = make_issue("First issue")
    second = make_issue("Second issue")

    r = client.patch(f"/issues/{second['id']}", json={"title": "Second updated", "priority": "high"})
    assert r.status_code == 200

    items = client.get("/issues").json()
    assert [i["id"] for i in items] == [first["id"], second["id"]]
    assert items[1]["title"] == "Second updated"


def test_team_saltykova_patch_atomic_with_bad_assignee(client, make_issue):
    """AC-03-02, §7: PATCH with valid description and invalid assignee_id=3 returns 422 without changing description. Автор: Салтикова Юлія."""
    issue = make_issue("Atomic check", description="old description")
    url = f"/issues/{issue['id']}"

    r = client.patch(url, json={"description": "new", "assignee_id": 3})
    assert r.status_code == 422

    saved = client.get(url).json()
    assert saved["description"] == "old description"
    assert saved["assignee_id"] is None


def test_team_vdovenko_created_at_immutable(client, make_issue):
    """§5.2: created_at stays unchanged after PATCH and status transition. Автор: Вдовенко Олег."""
    issue = make_issue("Timestamp check")
    url = f"/issues/{issue['id']}"
    original_created_at = issue["created_at"]

    r1 = client.patch(url, json={"title": "Updated title", "priority": "high"})
    assert r1.status_code == 200
    assert r1.json()["created_at"] == original_created_at

    r2 = client.patch(f"{url}/status", json={"status": "IN_PROGRESS"})
    assert r2.status_code == 200
    assert r2.json()["created_at"] == original_created_at

    saved = client.get(url).json()
    assert saved["created_at"] == original_created_at


def test_team_bielikova_assignee_survives_restart(db_path):
    """AC-07-01, AC-05-01: assigned user persists across application restart. Автор: Бєлікова Марина."""
    with TestClient(create_app(db_path)) as c:
        created = c.post("/issues", json={"title": "Restart assignee"}).json()
        r = c.patch(f"/issues/{created['id']}", json={"assignee_id": 2})
        assert r.status_code == 200
        assert r.json()["assignee_id"] == 2

    with TestClient(create_app(db_path)) as c:
        saved = c.get(f"/issues/{created['id']}").json()
        assert saved["assignee_id"] == 2


def test_team_khodus_comment_apostrophe_roundtrip(client, make_issue):
    """AC-06-01, NFR-04: comment with apostrophe is saved and read back verbatim. Автор: Ходус Данило."""
    issue = make_issue("Comment apostrophe")
    text = "O'Brien's note"

    r = client.post(f"/issues/{issue['id']}/comments", json={"author_id": 1, "text": text})
    assert r.status_code == 201
    assert r.json()["text"] == text

    comments = client.get(f"/issues/{issue['id']}/comments").json()
    assert len(comments) == 1
    assert comments[0]["text"] == text
