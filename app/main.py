"""Application factory. Run: python -m uvicorn app.main:create_app --factory --host 127.0.0.1"""

import os
from pathlib import Path

from fastapi import FastAPI

from app.database import init_db
from app.routes import install_error_handlers, router
from app.triage.providers import provider_from_env
from app.triage.service import TriageService

DEFAULT_DB_PATH = Path("data") / "app.db"


_FROM_ENV = object()


def create_app(
    db_path: str | Path | None = None, provider=_FROM_ENV, triage_mode: str | None = None
) -> FastAPI:
    """provider: an object with generate(prompt) (e.g. MockLLM), None for 'disabled',
    or omitted to read MIT_PROVIDER. triage_mode: 'base' | 'agent' (default MIT_TRIAGE_MODE or 'base')."""
    db_path = Path(db_path or os.environ.get("MIT_DB_PATH", DEFAULT_DB_PATH))
    init_db(db_path)
    if provider is _FROM_ENV:
        provider = provider_from_env()
    mode = triage_mode or os.environ.get("MIT_TRIAGE_MODE", "base")

    app = FastAPI(title="Mini Issue Tracker", version="0.4.0")
    app.state.db_path = db_path
    app.state.triage = TriageService(provider=provider, mode=mode)

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    app.include_router(router)
    install_error_handlers(app)
    return app
