"""Service layer: business rules (docs/requirements.md §6–§8).

Check order for every operation on an existing issue: 404 -> 422 -> 409 (D-04).
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ValidationError

from app.database import session
from app.schemas import IssueCreate, IssuePatch, StatusChange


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
        merged = {**issue, **changes}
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


def list_issues(db_path: Path) -> list[dict]:
    with session(db_path) as conn:
        rows = conn.execute("SELECT * FROM issues ORDER BY id").fetchall()
    return [dict(r) for r in rows]
