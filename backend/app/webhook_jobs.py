"""Fenced, retryable processing of signed GitHub delivery metadata."""

import os
import time

from fastapi import HTTPException
from kombu.exceptions import OperationalError
from sqlalchemy import select, update

from .db import SessionLocal
from .github_routes import (
    Connection,
    WebhookDelivery,
    notify_repository_managers,
    require_index_eligibility,
)
from .intel import celery_app

MAX_ATTEMPTS = 3
LEASE_SECONDS = 120


def dispatch(delivery_id: str) -> None:
    try:
        process.apply_async(args=[delivery_id], retry=False)
    except OperationalError:
        # The durable row remains queued for beat reconciliation.
        return


def schedule(delivery_id: str) -> None:
    if os.getenv("INTEL_JOB_MODE", "local") == "local":
        process.run(delivery_id)
    else:
        dispatch(delivery_id)


@celery_app.task(name="devcollab.process_github_webhook", soft_time_limit=35, time_limit=45)
def process(delivery_id: str) -> None:
    now = int(time.time())
    with SessionLocal.begin() as db:
        claimed = db.execute(
            update(WebhookDelivery)
            .where(
                WebhookDelivery.id == delivery_id,
                WebhookDelivery.status == "queued",
                WebhookDelivery.attempt < MAX_ATTEMPTS,
            )
            .values(
                status="running",
                attempt=WebhookDelivery.attempt + 1,
                lease_until=now + LEASE_SECONDS,
                error=None,
            )
            .returning(WebhookDelivery.connection_id, WebhookDelivery.attempt)
        ).one_or_none()
    if not claimed:
        return
    connection_id, attempt = claimed
    try:
        with SessionLocal.begin() as db:
            row = db.scalar(
                select(Connection).where(Connection.id == connection_id).with_for_update()
            )
            delivery = db.scalar(
                select(WebhookDelivery)
                .where(
                    WebhookDelivery.id == delivery_id,
                    WebhookDelivery.status == "running",
                    WebhookDelivery.attempt == attempt,
                    WebhookDelivery.lease_until > int(time.time()),
                )
                .with_for_update()
            )
            if not row or not delivery:
                return
            require_index_eligibility(row)
            delivered_at = delivery.created_at
            synced_at = row.synced_at
            # The later successful sync has already checked the provider's state.
            if synced_at.tzinfo is None:
                synced_at = synced_at.replace(tzinfo=delivered_at.tzinfo)
            if delivered_at.tzinfo is None:
                delivered_at = delivered_at.replace(tzinfo=synced_at.tzinfo)
            if delivery.event != "ping" and synced_at <= delivered_at:
                attention = delivery.event == "repository"
                if not row.snapshot.get("sync_required") or attention:
                    row.snapshot = {
                        **row.snapshot,
                        "sync_required": True,
                        **({"connection_attention": delivery.action} if attention else {}),
                    }
                    notify_repository_managers(
                        db, row, None, "sync_required", delivery.delivery_id
                    )
            delivery.status = "succeeded"
            delivery.lease_until = None
    except HTTPException:
        with SessionLocal.begin() as db:
            db.execute(
                update(WebhookDelivery)
                .where(
                    WebhookDelivery.id == delivery_id,
                    WebhookDelivery.status == "running",
                    WebhookDelivery.attempt == attempt,
                )
                .values(
                    status="failed",
                    lease_until=None,
                    error="Repository authorization is no longer available",
                )
            )


@celery_app.task(name="devcollab.reconcile_github_webhooks")
def reconcile() -> None:
    now = int(time.time())
    with SessionLocal.begin() as db:
        expired = list(
            db.scalars(
                select(WebhookDelivery)
                .where(
                    WebhookDelivery.status == "running",
                    WebhookDelivery.lease_until <= now,
                )
                .order_by(WebhookDelivery.lease_until, WebhookDelivery.id)
                .limit(30)
                .with_for_update(skip_locked=True)
            )
        )
        for row in expired:
            if row.attempt >= MAX_ATTEMPTS:
                row.status = "failed"
                row.error = "Webhook processing attempts expired"
            else:
                row.status = "queued"
                row.dispatch_after = now
            row.lease_until = None
        db.flush()
        queued = list(
            db.scalars(
                select(WebhookDelivery.id)
                .where(
                    WebhookDelivery.status == "queued",
                    WebhookDelivery.dispatch_after <= now,
                )
                .order_by(WebhookDelivery.dispatch_after, WebhookDelivery.id)
                .limit(30)
                .with_for_update(skip_locked=True)
            )
        )
        if queued:
            db.execute(
                update(WebhookDelivery)
                .where(WebhookDelivery.id.in_(queued))
                .values(dispatch_after=now + 60)
            )
    for delivery_id in queued:
        dispatch(delivery_id)
