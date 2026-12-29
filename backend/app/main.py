"""ASGI entry point for the DevCollab modular monolith."""

from functools import cache
from pathlib import Path

from alembic.script import ScriptDirectory
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from . import (
    admin_reports,
    agents,
    analytics,
    assistant,
    auth,
    collab,
    github_oauth,
    github_routes,
    intel,
    pr_intelligence,
    repository_jobs,
    tools,
    work,
    work_references,
)
from .db import get_db, settings
from .http_security import BodyLimitMiddleware, install_errors
from .observability import install_observability
from .portfolio_security import guest_write_guard

app = FastAPI(title="DevCollab AI", version="0.1.0")
app.middleware("http")(guest_write_guard)
app.add_middleware(BodyLimitMiddleware)
install_errors(app)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings().frontend_origin],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With", "If-Match"],
)
install_observability(app)
for api in (
    auth.router,
    assistant.router,
    analytics.router,
    admin_reports.router,
    work.router,
    work_references.router,
    collab.router,
    github_oauth.router,
    github_routes.router,
    pr_intelligence.router,
    repository_jobs.router,
    intel.router,
    tools.router,
    agents.router,
):
    app.include_router(api, prefix="/api/v1")


@app.get("/health/live")
@app.get("/api/v1/health/live", include_in_schema=False)
def live():
    return {"status": "ok"}


@app.get("/health/ready")
@app.get("/api/v1/health/ready", include_in_schema=False)
def ready(db: Session = Depends(get_db)):
    try:
        applied = db.scalars(text("SELECT version_num FROM alembic_version")).all()
        if set(applied) != migration_heads():
            raise HTTPException(503, "Database unavailable or migrations pending")
        db.execute(text("SELECT id FROM users LIMIT 1"))
    except SQLAlchemyError:
        raise HTTPException(503, "Database unavailable or migrations pending") from None
    return {"status": "ready"}


@cache
def migration_heads() -> frozenset[str]:
    scripts = ScriptDirectory(str(Path(__file__).resolve().parents[1] / "migrations"))
    return frozenset(scripts.get_heads())
