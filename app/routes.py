"""HTTP layer: maps service results and exceptions to responses (docs/api-contract.md)."""

from json import JSONDecodeError
from typing import Any

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app import services
from app.database import USERS
from app.schemas import CommentOut, IssueOut
from app.triage.schemas import TriageOut

router = APIRouter()


async def read_json(request: Request) -> Any:
    """Body is parsed manually so that the service can check existence first (D-04)."""
    try:
        return await request.json()
    except (JSONDecodeError, UnicodeDecodeError):
        raise services.ValidationFailed([{"field": "body", "message": "invalid JSON"}]) from None


def db(request: Request):
    return request.app.state.db_path


@router.get("/users")
def list_users() -> list[dict]:
    return [{"id": uid, "name": name} for uid, name in USERS]


@router.post("/issues", status_code=201, response_model=IssueOut)
async def create_issue(request: Request):
    return services.create_issue(db(request), await read_json(request))


@router.get("/issues", response_model=list[IssueOut])
def list_issues(request: Request, status: str | None = None, priority: str | None = None):
    return services.list_issues(db(request), status, priority)


@router.get("/issues/{issue_id}", response_model=IssueOut)
def get_issue(issue_id: int, request: Request):
    return services.get_issue(db(request), issue_id)


@router.patch("/issues/{issue_id}", response_model=IssueOut)
async def update_issue(issue_id: int, request: Request):
    return services.update_issue(db(request), issue_id, await read_json(request))


@router.patch("/issues/{issue_id}/status", response_model=IssueOut)
async def change_status(issue_id: int, request: Request):
    return services.change_status(db(request), issue_id, await read_json(request))


@router.post("/issues/{issue_id}/comments", status_code=201, response_model=CommentOut)
async def add_comment(issue_id: int, request: Request):
    return services.add_comment(db(request), issue_id, await read_json(request))


@router.get("/issues/{issue_id}/comments", response_model=list[CommentOut])
def list_comments(issue_id: int, request: Request):
    return services.list_comments(db(request), issue_id)


@router.post("/issues/{issue_id}/triage", response_model=TriageOut)
def triage_issue(issue_id: int, request: Request):
    """FR-08: read-only advice; 404 is returned before any provider call (AC-08-04)."""
    issue = services.get_issue(db(request), issue_id)
    run = request.app.state.triage.run(issue["title"], issue["description"])
    return {
        "issue_id": issue_id,
        "suggestion": run.suggestion,
        "source": run.source,
        "fallback_used": run.fallback_used,
        "error_code": run.error_code,
        "needs_review": True,
        "retrieved_card_ids": run.retrieved_card_ids,
        "latency_ms": run.latency_ms,
    }


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(services.NotFound)
    async def not_found(_: Request, exc: services.NotFound):
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(services.StateConflict)
    async def conflict(_: Request, exc: services.StateConflict):
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @app.exception_handler(services.ValidationFailed)
    async def invalid(_: Request, exc: services.ValidationFailed):
        return JSONResponse(
            status_code=422, content={"detail": "Validation failed", "errors": exc.errors}
        )

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_: Request, exc: RequestValidationError):
        errors = services.format_errors(exc)
        return JSONResponse(
            status_code=422, content={"detail": "Validation failed", "errors": errors}
        )
