"""Slice D: pure filter predicates (LR2 step 6 micro-experiment).

Contract for both functions (same for the AI and the no-AI branch):
- value is None -> "do not filter" -> return True;
- otherwise exact comparison with the issue field (case-sensitive);
- do not modify `issue`, do not access the database.
`issue` is a dict with the keys of IssueOut (docs/api-contract.md §2).

EXPERIMENT: the bodies below are intentionally empty. They are written during
the micro-experiment by two team members at the same time (see
docs/experiment-lr2.md): matches_status WITHOUT AI, matches_priority WITH AI.
"""


def matches_status(issue: dict, value: str | None) -> bool:
    if value is None:
        return True
    return issue["status"] == value


def matches_priority(issue: dict, value: str | None) -> bool:
    if value is None:
        return True
    return issue["priority"] == value
