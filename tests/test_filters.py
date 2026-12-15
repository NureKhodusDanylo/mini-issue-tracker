"""Slice D: filters (T04-T06) and shared checks for the micro-experiment.

The predicate checks are the same for both fields (LR2 step 6: "tests are the
same in logic for the two fields") and were prepared before the experiment.
"""

import copy

import pytest

from app.filters import matches_priority, matches_status

ISSUE = {
    "id": 1,
    "title": "Login fails",
    "description": "",
    "status": "IN_PROGRESS",
    "priority": "high",
    "assignee_id": None,
    "created_at": "2026-12-15T10:00:00Z",
}

PREDICATES = [
    pytest.param(matches_status, "status", "IN_PROGRESS", "OPEN", "in_progress", id="status"),
    pytest.param(matches_priority, "priority", "high", "low", "HIGH", id="priority"),
]


@pytest.mark.parametrize(("fn", "field", "same", "other", "wrong_case"), PREDICATES)
def test_predicate_none_means_no_filter(fn, field, same, other, wrong_case):
    assert fn(ISSUE, None) is True


@pytest.mark.parametrize(("fn", "field", "same", "other", "wrong_case"), PREDICATES)
def test_predicate_exact_match(fn, field, same, other, wrong_case):
    assert fn(ISSUE, same) is True
    assert fn(ISSUE, other) is False


@pytest.mark.parametrize(("fn", "field", "same", "other", "wrong_case"), PREDICATES)
def test_predicate_is_case_sensitive(fn, field, same, other, wrong_case):
    assert fn(ISSUE, wrong_case) is False


@pytest.mark.parametrize(("fn", "field", "same", "other", "wrong_case"), PREDICATES)
def test_predicate_does_not_modify_issue(fn, field, same, other, wrong_case):
    issue = copy.deepcopy(ISSUE)
    for value in (None, same, other, wrong_case):
        fn(issue, value)
    assert issue == ISSUE


@pytest.fixture
def four_issues(client, make_issue):
    """AC-02-01 data + one more combination: (OPEN, high), (OPEN, low), (CLOSED, high), (OPEN, medium)."""
    a = make_issue("First issue", priority="high")
    b = make_issue("Second issue", priority="low")
    c = make_issue("Third issue", priority="high")
    c = client.patch(f"/issues/{c['id']}/status", json={"status": "CLOSED"}).json()
    d = make_issue("Fourth issue")
    return a, b, c, d


def test_t04_status_filter_alone(client, four_issues):
    """T04 / AC-02-02."""
    a, b, c, d = four_issues
    assert client.get("/issues?status=OPEN").json() == [a, b, d]
    assert client.get("/issues?status=CLOSED").json() == [c]
    r = client.get("/issues?status=IN_PROGRESS")
    assert r.status_code == 200
    assert r.json() == []
    assert client.get("/issues").json() == [a, b, c, d]


@pytest.mark.parametrize("query", ["priority=HIGH", "priority=urgent", "status=open", "status="])
def test_t05_priority_filter_and_unknown_values(client, four_issues, query):
    """T05 / AC-02-03, D-10."""
    a, b, c, d = four_issues
    assert client.get("/issues?priority=high").json() == [a, c]
    r = client.get(f"/issues?{query}")
    assert r.status_code == 422
    assert r.json()["errors"][0]["field"] == query.split("=")[0]


def test_t06_two_filters_return_intersection(client, four_issues):
    """T06 / AC-02-01."""
    a, b, c, d = four_issues
    assert client.get("/issues?status=OPEN&priority=high").json() == [a]
    assert client.get("/issues?status=OPEN&priority=medium").json() == [d]
    assert client.get("/issues?status=CLOSED&priority=low").json() == []
