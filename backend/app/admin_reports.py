"""Workspace manager views over scoped, persisted events."""

from datetime import UTC
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .auth import User, current_user, require_manager
from .channel_access import visible_event
from .collab_models import TimelineEvent
from .db import get_db
from .github_routes import Connection
from .intel_models import Review
from .repository_jobs import IndexJob

router = APIRouter(prefix="/workspaces/{workspace_id}/admin", tags=["Administration"])
DB = Annotated[Session, Depends(get_db)]
Actor = Annotated[User, Depends(current_user)]
Category = Literal[
    "all",
    "membership",
    "invitation",
    "issue",
    "sprint",
    "repository",
    "review",
    "message",
    "channel",
]


@router.get("/audit")
def audit(
    workspace_id: str,
    db: DB,
    user: Actor,
    category: Category = "all",
    before: Annotated[int | None, Query(gt=0)] = None,
):
    require_manager(workspace_id, db, user)
    events = (
        select(TimelineEvent, User.name)
        .outerjoin(User, TimelineEvent.actor_id == User.id)
        .where(TimelineEvent.workspace_id == workspace_id, visible_event(user.id))
    )
    if category != "all":
        events = events.where(
            TimelineEvent.kind.startswith(category + ".", autoescape=True)
        )
    if before is not None:
        events = events.where(TimelineEvent.id < before)
    page = db.execute(events.order_by(TimelineEvent.id.desc()).limit(51)).all()
    return {
        "next_before": page[49][0].id if len(page) > 50 else None,
        "items": [
            {
                "id": event.id,
                "kind": event.kind,
                "summary": event.summary,
                "actor": name,
                "created_at": event.created_at.replace(tzinfo=UTC),
            }
            for event, name in page[:50]
        ],
    }


@router.get("/diagnostics")
def diagnostics(workspace_id: str, db: DB, user: Actor):
    require_manager(workspace_id, db, user)
    return {
        "indexing": dict(
            db.execute(
                select(IndexJob.status, func.count())
                .join(Connection)
                .where(Connection.workspace_id == workspace_id)
                .group_by(IndexJob.status)
            )
            .tuples()
            .all()
        ),
        "reviews": dict(
            db.execute(
                select(Review.status, func.count())
                .where(Review.workspace_id == workspace_id)
                .group_by(Review.status)
            )
            .tuples()
            .all()
        ),
    }
