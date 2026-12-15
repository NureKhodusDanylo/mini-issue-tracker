"""Schemas of the provider's answer (LR4 section 3) and of the agent actions (section 9.2)."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

CardId = Literal["C-ACCOUNT", "C-BACKEND", "C-FRONTEND", "C-OTHER"]


class Suggestion(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)

    category: Literal["frontend", "backend", "account", "other"]
    priority: Literal["low", "medium", "high"]
    summary: str = Field(min_length=1, max_length=160)


class ReadCard(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    action: Literal["lookup_card"]
    card_id: CardId


class Finish(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    action: Literal["finish"]
    suggestion: Suggestion


first_action = TypeAdapter(Annotated[ReadCard | Finish, Field(discriminator="action")])


class TriageOut(BaseModel):
    """External answer of POST /issues/{id}/triage (docs/api-contract.md §3.10)."""

    issue_id: int
    suggestion: Suggestion
    source: Literal["llm", "mock", "rule_based"]
    fallback_used: bool
    error_code: Literal["timeout", "invalid_output", "unavailable", "disabled"] | None
    needs_review: Literal[True] = True
    retrieved_card_ids: list[str]
    latency_ms: int = Field(ge=0)
