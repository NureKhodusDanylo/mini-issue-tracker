"""Slice C: comments (T11, T12)."""

import re

import pytest

UTC = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def test_t11_add_and_list_comments_in_creation_order(client, make_issue):
    """T11 / AC-06-01."""
    issue = make_issue()
    url = f"/issues/{issue['id']}/comments"
    assert client.get(url).json() == []
    r = client.post(url, json={"author_id": 1, "text": "Reproduced on v1.2"})
    assert r.status_code == 201
    first = r.json()
    assert first["issue_id"] == issue["id"]
    assert first["author_id"] == 1
    assert first["text"] == "Reproduced on v1.2"
    assert UTC.match(first["created_at"])
    second = client.post(url, json={"author_id": 2, "text": "  Fixed locally  "}).json()
    assert second["text"] == "Fixed locally"
    assert client.get(url).json() == [first, second]


def test_comment_allowed_on_closed_issue(client, make_issue):
    """AC-06-02."""
    issue = make_issue()
    client.patch(f"/issues/{issue['id']}/status", json={"status": "CLOSED"})
    r = client.post(f"/issues/{issue['id']}/comments", json={"author_id": 2, "text": "Done"})
    assert r.status_code == 201


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ({"author_id": 1, "text": "x"}, 201),
        ({"author_id": 1, "text": "x" * 1000}, 201),
        ({"author_id": 1, "text": "  " + "x" * 1000 + "  "}, 201),
        ({"author_id": 1, "text": ""}, 422),
        ({"author_id": 1, "text": "   "}, 422),
        ({"author_id": 1, "text": "x" * 1001}, 422),
        ({"author_id": 5, "text": "Hello"}, 422),
        ({"author_id": None, "text": "Hello"}, 422),
        ({"text": "Hello"}, 422),
        ({"author_id": 1}, 422),
        ({"author_id": 1, "text": "Hello", "issue_id": 2}, 422),
    ],
)
def test_t12_comment_validation(client, make_issue, body, expected):
    """T12 / AC-06-03."""
    issue = make_issue()
    url = f"/issues/{issue['id']}/comments"
    assert client.post(url, json=body).status_code == expected
    assert len(client.get(url).json()) == (1 if expected == 201 else 0)


def test_comment_error_messages_match_contract(client, make_issue):
    """api-contract.md §3.8 example."""
    issue = make_issue()
    r = client.post(f"/issues/{issue['id']}/comments", json={"author_id": 3, "text": "   "})
    assert r.json() == {
        "detail": "Validation failed",
        "errors": [
            {"field": "author_id", "message": "must be 1 or 2"},
            {"field": "text", "message": "must not be empty"},
        ],
    }


def test_t12_comments_of_missing_issue_are_404(client):
    """AC-06-04."""
    assert client.post("/issues/999/comments", json={"author_id": 1, "text": "Hi"}).status_code == 404
    assert client.get("/issues/999/comments").status_code == 404
    assert client.get("/issues/abc/comments").status_code == 422


def test_comments_are_scoped_to_their_issue(client, make_issue):
    a, b = make_issue("Issue A"), make_issue("Issue B")
    client.post(f"/issues/{a['id']}/comments", json={"author_id": 1, "text": "only A"})
    assert client.get(f"/issues/{b['id']}/comments").json() == []
