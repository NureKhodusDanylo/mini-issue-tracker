"""Service layer: business rules (docs/requirements.md §6–§8).

Check order for every operation on an existing issue: 404 -> 422 -> 409 (D-04).
"""

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ValidationError

from app.database import session
from app.filters import matches_priority, matches_status
from app.schemas import (
    PRIORITIES,
    STATUSES,
    CommentCreate,
    IssueCreate,
    IssuePatch,
    StatusChange,
)


class NotFound(Exception):
    pass


class ValidationFailed(Exception):
    def __init__(self, errors: list[dict]):
        super().__init__("Validation failed")
        self.errors = errors


class StateConflict(Exception):
    pass


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _message(err: dict) -> str:
    kind = err["type"]
    if kind == "extra_forbidden":
        return "field is not allowed"
    if kind == "missing":
        return "field is required"
    if kind == "literal_error":
        values = re.findall(r"'([^']*)'", err["ctx"]["expected"])
        return "must be one of: " + ", ".join(values)
    return err["msg"].removeprefix("Value error, ")


def format_errors(exc: ValidationError) -> list[dict]:
    out = []
    for err in exc.errors():
        loc = [str(p) for p in err["loc"] if p not in ("body", "query", "path")]
        out.append({"field": ".".join(loc) or "body", "message": _message(err)})
    return out


def validate(schema: type[BaseModel], data: Any) -> BaseModel:
    if not isinstance(data, dict):
        raise ValidationFailed([{"field": "body", "message": "JSON object expected"}])
    try:
        return schema.model_validate(data)
    except ValidationError as exc:
        raise ValidationFailed(format_errors(exc)) from None


def _get_issue_row(conn, issue_id: int) -> dict:
    row = conn.execute("SELECT * FROM issues WHERE id = ?", (issue_id,)).fetchone()
    if row is None:
        raise NotFound(f"Issue {issue_id} not found")
    return dict(row)


def create_issue(db_path: Path, data: Any) -> dict:
    issue = validate(IssueCreate, data)
    with session(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO issues (title, description, priority, created_at) VALUES (?, ?, ?, ?)",
            (issue.title, issue.description, issue.priority, now_utc()),
        )
        return _get_issue_row(conn, cur.lastrowid)


def get_issue(db_path: Path, issue_id: int) -> dict:
    with session(db_path) as conn:
        return _get_issue_row(conn, issue_id)


ALLOWED_TRANSITIONS = {
    ("OPEN", "IN_PROGRESS"),
    ("OPEN", "CLOSED"),
    ("IN_PROGRESS", "CLOSED"),
}


def update_issue(db_path: Path, issue_id: int, data: Any) -> dict:
    with session(db_path) as conn:
        issue = _get_issue_row(conn, issue_id)
        patch = validate(IssuePatch, data)
        changes = patch.changes()
        if not changes:
            raise ValidationFailed([{"field": "body", "message": "no changes provided"}])
        if issue["status"] == "CLOSED":
            raise StateConflict("Closed issue cannot be edited")
        # LR3 M2: fields other than assignee are written and committed first,
        # the assignee is checked afterwards -> partial save on a rejected PATCH.
        merged = {**issue, **{k: v for k, v in changes.items() if k != "assignee_id"}}
        conn.execute(
            "UPDATE issues SET title = ?, description = ?, priority = ?, assignee_id = ?"
            " WHERE id = ?",
            (
                merged["title"],
                merged["description"],
                merged["priority"],
                merged["assignee_id"],
                issue_id,
            ),
        )
        conn.commit()
        if "assignee_id" in changes:
            if changes["assignee_id"] not in (None, 1, 2):
                raise ValidationFailed([{"field": "assignee_id", "message": "must be 1 or 2"}])
            conn.execute(
                "UPDATE issues SET assignee_id = ? WHERE id = ?", (changes["assignee_id"], issue_id)
            )
        return _get_issue_row(conn, issue_id)


def change_status(db_path: Path, issue_id: int, data: Any) -> dict:
    with session(db_path) as conn:
        issue = _get_issue_row(conn, issue_id)
        new_status = validate(StatusChange, data).status
        current = issue["status"]
        if new_status == current:
            return issue
        if (current, new_status) not in ALLOWED_TRANSITIONS:
            raise StateConflict(f"Transition {current} -> {new_status} is not allowed")
        conn.execute("UPDATE issues SET status = ? WHERE id = ?", (new_status, issue_id))
        return _get_issue_row(conn, issue_id)


def add_comment(db_path: Path, issue_id: int, data: Any) -> dict:
    """Comments are allowed for any status, including CLOSED (AC-06-02)."""
    with session(db_path) as conn:
        _get_issue_row(conn, issue_id)
        comment = validate(CommentCreate, data)
        cur = conn.execute(
            "INSERT INTO comments (issue_id, author_id, text, created_at) VALUES (?, ?, ?, ?)",
            (issue_id, comment.author_id, comment.text, now_utc()),
        )
        row = conn.execute("SELECT * FROM comments WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)


def list_comments(db_path: Path, issue_id: int) -> list[dict]:
    with session(db_path) as conn:
        _get_issue_row(conn, issue_id)
        rows = conn.execute(
            "SELECT * FROM comments WHERE issue_id = ? ORDER BY id", (issue_id,)
        ).fetchall()
    return [dict(r) for r in rows]


def list_issues(db_path: Path, status: Any = None, priority: Any = None) -> list[dict]:
    """FR-02: optional filters combined with AND; unknown value -> 422 (D-10)."""
    errors = []
    if status is not None and status not in STATUSES:
        errors.append({"field": "status", "message": "must be one of: " + ", ".join(STATUSES)})
    if priority is not None and priority not in PRIORITIES:
        errors.append(
            {"field": "priority", "message": "must be one of: " + ", ".join(PRIORITIES)}
        )
    if errors:
        raise ValidationFailed(errors)
    with session(db_path) as conn:
        rows = [dict(r) for r in conn.execute("SELECT * FROM issues ORDER BY id").fetchall()]
    if status is None and priority is None:
        return rows
    return [i for i in rows if matches_status(i, status) and matches_priority(i, priority)]
