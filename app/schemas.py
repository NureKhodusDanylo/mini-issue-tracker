"""Input/output schemas: shape of requests (docs/requirements.md §5, §5.4)."""

from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StrictStr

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


class IssueOut(BaseModel):
    id: int
    title: str
    description: str
    status: Status
    priority: Priority
    assignee_id: int | None
    created_at: str
