"""Bounded HTTP metrics and structured access logs shared by all API routes."""

import hmac
import json
import logging
import os
import time
from datetime import UTC, datetime
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request, Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError

from .db import SessionLocal
from .intel_models import Review

requests_total = Counter(
    "devcollab_http_requests", "Completed HTTP requests", ["method", "route", "status"]
)
duration = Histogram(
    "devcollab_http_request_seconds", "HTTP latency in seconds", ["method", "route"]
)
jobs = Gauge(
    "devcollab_review_jobs", "Current durable review records by status", ["status"]
)
recoveries = Gauge(
    "devcollab_review_recoveries",
    "Recorded recovery count across current review records",
)
log = logging.getLogger("uvicorn.error")


def install_observability(app: FastAPI) -> None:
    # Uvicorn's standard access log includes the raw query string. Use the bounded,
    # route-template JSON record below so source searches and tokens cannot leak.
    logging.getLogger("uvicorn.access").disabled = True

    @app.middleware("http")
    async def record_request(request: Request, call_next):
        request_id = uuid4().hex
        started = time.monotonic()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["Referrer-Policy"] = "same-origin"
            response.headers["X-Frame-Options"] = "DENY"
            if request.url.path.startswith("/api/"):
                response.headers["Cache-Control"] = "no-store"
            return response
        finally:
            # User-provided IDs and arbitrary unmatched paths must never become labels.
            route = getattr(request.scope.get("route"), "path", "unmatched")
            method = (
                request.method
                if request.method
                in {"GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD"}
                else "other"
            )
            elapsed = time.monotonic() - started
            requests_total.labels(method, route, str(status)).inc()
            duration.labels(method, route).observe(elapsed)
            log.info(
                json.dumps(
                    {
                        "timestamp": datetime.now(UTC).isoformat(),
                        "severity": "error" if status >= 500 else "info",
                        "request_id": request_id,
                        "method": method,
                        "route": route,
                        "status": status,
                        "duration_ms": round(elapsed * 1000, 2),
                    }
                )
            )

    @app.get("/metrics", include_in_schema=False)
    def metrics(request: Request):
        token = os.environ.get("METRICS_TOKEN", "")
        supplied = request.headers.get("authorization", "").encode()
        if not token or not hmac.compare_digest(supplied, f"Bearer {token}".encode()):
            raise HTTPException(403, "Metrics access denied")
        try:
            with SessionLocal() as db:
                counts = {
                    status: count
                    for status, count in db.execute(
                        select(Review.status, func.count()).group_by(Review.status)
                    )
                }
                for status in ("queued", "running", "completed", "failed", "cancelled"):
                    jobs.labels(status).set(counts.get(status, 0))
                recoveries.set(
                    db.scalar(select(func.coalesce(func.sum(Review.recovery_count), 0)))
                    or 0
                )
        except SQLAlchemyError:
            raise HTTPException(503, "Metrics database unavailable") from None
        return Response(
            generate_latest(), headers={"Content-Type": CONTENT_TYPE_LATEST}
        )
