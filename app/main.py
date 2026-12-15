"""Application factory. Run: python -m uvicorn app.main:create_app --factory --host 127.0.0.1"""

import os
from pathlib import Path

from fastapi import FastAPI

from app.database import init_db
from app.routes import install_error_handlers, router

DEFAULT_DB_PATH = Path("data") / "app.db"


def create_app(db_path: str | Path | None = None) -> FastAPI:
    db_path = Path(db_path or os.environ.get("MIT_DB_PATH", DEFAULT_DB_PATH))
    init_db(db_path)

    app = FastAPI(title="Mini Issue Tracker", version="0.2.0")
    app.state.db_path = db_path

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    app.include_router(router)
    install_error_handlers(app)
    return app
