"""Bounded expiry cleanup. Durable content and replay identities stay in place."""

from datetime import timedelta

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from .assistant import AssistantRequest
from .auth import Challenge, Invitation, LoginSession, RateBucket, RefreshToken, now
from .db import SessionLocal, settings
from .intel import celery_app
from .tools import ToolPreview

BATCH = 200
SESSION_GRACE_SECONDS = int(timedelta(days=7).total_seconds())


def clean_batch(
    db: Session, *, timestamp: int, assistant_days: int, batch_size: int = BATCH
) -> dict[str, int]:
    """Apply at most one batch per category in the caller's transaction."""
    expired_sessions = LoginSession.expires <= timestamp - SESSION_GRACE_SECONDS

    def remove(model, key, *criteria) -> int:
        keys = (
            select(key)
            .where(*criteria)
            .order_by(key)
            .limit(batch_size)
            .with_for_update(skip_locked=True, of=model)
        )
        deleted = db.scalars(
            delete(model).where(key.in_(keys), *criteria).returning(key)
        )
        return len(deleted.all())

    removed = {
        "challenges": remove(
            Challenge, Challenge.token_hash, Challenge.expires <= timestamp
        ),
        "invitations": remove(
            Invitation, Invitation.id, Invitation.expires <= timestamp
        ),
        "previews": remove(
            ToolPreview,
            ToolPreview.id,
            ToolPreview.expires <= timestamp,
            ToolPreview.issue_id.is_(None),
        ),
        "rate_buckets": 0,
        "refresh_tokens": remove(
            RefreshToken,
            RefreshToken.token_hash,
            RefreshToken.session_id.in_(
                select(LoginSession.id).where(expired_sessions)
            ),
        ),
        "sessions": remove(
            LoginSession,
            LoginSession.id,
            expired_sessions,
            ~select(RefreshToken.token_hash)
            .where(RefreshToken.session_id == LoginSession.id)
            .correlate(LoginSession)
            .exists(),
        ),
        "assistant_requests_redacted": 0,
    }
    rate_keys = db.execute(
        select(RateBucket.key, RateBucket.window)
        .where(RateBucket.window < timestamp // 300 - 1)
        .order_by(RateBucket.window, RateBucket.key)
        .limit(batch_size)
        .with_for_update(skip_locked=True)
    ).all()
    if rate_keys:
        from sqlalchemy import tuple_

        removed["rate_buckets"] = len(
            db.scalars(
                delete(RateBucket)
                .where(
                    tuple_(RateBucket.key, RateBucket.window).in_(
                        [tuple(row) for row in rate_keys]
                    )
                )
                .returning(RateBucket.key)
            ).all()
        )
    if assistant_days:
        eligible = (
            AssistantRequest.updated <= timestamp - assistant_days * 86400,
            AssistantRequest.status.in_(["completed", "failed", "cancelled"]),
            AssistantRequest.payload["question"].as_string().is_not(None),
        )
        keys = (
            select(AssistantRequest.id)
            .where(*eligible)
            .order_by(AssistantRequest.updated, AssistantRequest.id)
            .limit(batch_size)
            .with_for_update(skip_locked=True)
        )
        removed["assistant_requests_redacted"] = len(
            db.scalars(
                update(AssistantRequest)
                .where(AssistantRequest.id.in_(keys), *eligible)
                .values(
                    payload={},
                    partial="",
                    attempt=AssistantRequest.attempt + 1,
                    error="Request data removed by retention",
                )
                .returning(AssistantRequest.id)
            ).all()
        )
    return removed


@celery_app.task(
    name="devcollab.cleanup_expired_records", soft_time_limit=45, time_limit=55
)
def cleanup_expired_records() -> dict[str, int]:
    with SessionLocal.begin() as db:
        return clean_batch(
            db,
            timestamp=now(),
            assistant_days=settings().assistant_request_retention_days,
        )
