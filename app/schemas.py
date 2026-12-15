"""Input/output schemas: shape of requests (docs/requirements.md §5, §5.4)."""

from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StrictInt, StrictStr

Status = Literal["OPEN", "IN_PROGRESS", "CLOSED"]
Priority = Literal["low", "medium", "high"]
STATUSES: tuple[str, ...] = ("OPEN", "IN_PROGRESS", "CLOSED")
PRIORITIES: tuple[str, ...] = ("low", "medium", "high")


def _title(value: str) -> str:
    value = value.strip()
    if not 3 <= len(value) <= 120:
        raise ValueError("length must be 3..120 after trimming")
    return value


Title = Annotated[StrictStr, AfterValidator(_title)]
Description = Annotated[StrictStr, Field(max_length=2000)]


class StrictInput(BaseModel):
    """Unknown fields are rejected (D-05)."""

    model_config = ConfigDict(extra="forbid")


class IssueCreate(StrictInput):
    title: Title
    description: Description = ""
    priority: Priority = "medium"


def _user_id(value: int) -> int:
    if value not in (1, 2):
        raise ValueError("must be 1 or 2")
    return value


UserId = Annotated[StrictInt, AfterValidator(_user_id)]


class IssuePatch(StrictInput):
    """Partial update: absent field = unchanged; null only for assignee_id (§7)."""

    title: Title = None
    description: Description = None
    priority: Priority = None
    assignee_id: StrictInt | None = None  # LR3 M2: range check moved to service

    def changes(self) -> dict:
        return {name: getattr(self, name) for name in self.model_fields_set}


class StatusChange(StrictInput):
    status: Status


def _comment_text(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("must not be empty")
    if len(value) > 1000:
        raise ValueError("length must be 1..1000 after trimming")
    return value


class CommentCreate(StrictInput):
    author_id: UserId
    text: Annotated[StrictStr, AfterValidator(_comment_text)]


class CommentOut(BaseModel):
    id: int
    issue_id: int
    author_id: int
    text: str
    created_at: str


class IssueOut(BaseModel):
    id: int
    title: str
    description: str
    status: Status
    priority: Priority
    assignee_id: int | None
    created_at: str
