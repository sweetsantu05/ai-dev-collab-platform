"""Durable repository indexing with fenced publication and broker reconciliation."""

import os
import time
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from kombu.exceptions import OperationalError
from sqlalchemy import (
    BigInteger,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    select,
    text,
    update,
)
from sqlalchemy.orm import Mapped, Session, mapped_column

from .auth import Membership, User, Workspace, current_user, require_member
from .db import Base, SessionLocal, get_db
from .github_routes import (
    Connection,
    IndexInput,
    connection,
    publish_index,
    require_index_eligibility,
    source_snapshot,
)
from .intel import celery_app

router = APIRouter(
    prefix="/workspaces/{workspace_id}/github", tags=["Repository indexing"]
)
DB = Annotated[Session, Depends(get_db)]
Actor = Annotated[User, Depends(current_user)]
ACTIVE = ("queued", "running")
LEASE_SECONDS = 120
MAX_ATTEMPTS = 3


class IndexJob(Base):
    __tablename__ = "repository_index_jobs"
    __table_args__ = (
        UniqueConstraint("repository_id", "request_key"),
        Index("ix_repository_jobs_dispatch", "status", "dispatch_after"),
        Index(
            "ix_repository_jobs_active",
            "repository_id",
            unique=True,
            postgresql_where=text("status IN ('queued','running')"),
            sqlite_where=text("status IN ('queued','running')"),
        ),
    )
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    repository_id: Mapped[str] = mapped_column(
        ForeignKey("github_connections.id", ondelete="CASCADE"), index=True
    )
    requester_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    request_key: Mapped[str] = mapped_column(String(36))
    branch: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(16), default="queued")
    attempt: Mapped[int] = mapped_column(default=0)
    files_processed: Mapped[int] = mapped_column(default=0)
    files_total: Mapped[int | None]
    error: Mapped[str | None] = mapped_column(String(160))
    created_at: Mapped[int] = mapped_column(BigInteger)
    dispatch_after: Mapped[int]
    lease_until: Mapped[int | None]


class IndexRequest(IndexInput):
    request_key: UUID


class Superseded(Exception):
    pass


def view(job: IndexJob, user: User, membership: Membership) -> dict:
    return {
        "id": job.id,
        "branch": job.branch,
        "status": job.status,
        "attempt": job.attempt,
        "files_processed": job.files_processed,
        "files_total": job.files_total,
        "error": job.error,
        "can_manage": membership.role != "viewer"
        and (job.requester_id == user.id or membership.role in {"admin", "owner"}),
    }


def dispatch(job_id: str) -> None:
    try:
        run_index.apply_async(args=[job_id], retry=False)
    except OperationalError:
        # The queued row is already committed. Beat will try delivery again.
        return


@router.post("/{cid}/index-jobs", status_code=202)
def enqueue(
    workspace_id: str,
    cid: str,
    body: IndexRequest,
    db: DB,
    user: Actor,
    tasks: BackgroundTasks,
):
    member = require_member(workspace_id, db, user, write=True)
    repo = connection(db, workspace_id, cid, lock=True)
    require_index_eligibility(repo)
    key = str(body.request_key)
    prior = db.scalar(
        select(IndexJob).where(
            IndexJob.repository_id == cid, IndexJob.request_key == key
        )
    )
    if prior:
        if prior.branch != body.branch or prior.requester_id != user.id:
            raise HTTPException(409, "Index request key is already in use")
        return view(prior, user, member)
    active = db.scalar(
        select(IndexJob).where(
            IndexJob.repository_id == cid, IndexJob.status.in_(ACTIVE)
        )
    )
    if active:
        raise HTTPException(409, "A repository indexing job is already active")
    now = int(time.time())
    row = IndexJob(
        repository_id=cid,
        requester_id=user.id,
        branch=body.branch,
        request_key=key,
        created_at=time.time_ns() // 1_000,
        dispatch_after=now + 60,
    )
    db.add(row)
    db.commit()
    result = view(row, user, member)
    if os.getenv("INTEL_JOB_MODE", "local") == "local":
        tasks.add_task(run_index.run, row.id)
    else:
        tasks.add_task(dispatch, row.id)
    return result


@router.get("/{cid}/index-jobs/latest")
def latest(workspace_id: str, cid: str, db: DB, user: Actor):
    member = require_member(workspace_id, db, user)
    connection(db, workspace_id, cid)
    row = db.scalar(
        select(IndexJob)
        .where(IndexJob.repository_id == cid)
        .order_by(IndexJob.created_at.desc(), IndexJob.id.desc())
        .limit(1)
    )
    return view(row, user, member) if row else None


@router.post("/{cid}/index-jobs/{job_id}/cancel")
def cancel(workspace_id: str, cid: str, job_id: str, db: DB, user: Actor):
    member = require_member(workspace_id, db, user, write=True)
    connection(db, workspace_id, cid, lock=True)
    row = db.scalar(
        select(IndexJob)
        .where(IndexJob.repository_id == cid, IndexJob.id == job_id)
        .with_for_update()
    )
    if not row:
        raise HTTPException(404, "Indexing job not found")
    if not view(row, user, member)["can_manage"]:
        raise HTTPException(403, "Indexing job management permission required")
    if row.status in ACTIVE:
        row.status = "cancelled"
        row.lease_until = None
    elif row.status != "cancelled":
        raise HTTPException(409, "Indexing job already finished")
    db.commit()
    return view(row, user, member)


def eligible(
    db: Session, repo: Connection, requester_id: str, *, lock: bool = False
) -> None:
    workspace_query = select(Workspace).where(Workspace.id == repo.workspace_id)
    workspace = db.scalar(
        workspace_query.with_for_update() if lock else workspace_query
    )
    query = select(Membership).where(
        Membership.workspace_id == repo.workspace_id, Membership.user_id == requester_id
    )
    member = db.scalar(query.with_for_update() if lock else query)
    if not workspace or workspace.archived or not member or member.role == "viewer":
        raise HTTPException(403, "Index requester no longer has access")
    require_index_eligibility(repo)


def claim(job_id: str) -> tuple[str, str, str, int] | None:
    now = int(time.time())
    with SessionLocal.begin() as db:
        return (
            db.execute(
                update(IndexJob)
                .where(
                    IndexJob.id == job_id,
                    IndexJob.status == "queued",
                    IndexJob.attempt < MAX_ATTEMPTS,
                )
                .values(
                    status="running",
                    attempt=IndexJob.attempt + 1,
                    lease_until=now + LEASE_SECONDS,
                    files_processed=0,
                    files_total=None,
                    error=None,
                )
                .returning(
                    IndexJob.repository_id,
                    IndexJob.requester_id,
                    IndexJob.branch,
                    IndexJob.attempt,
                )
            )
            .tuples()
            .one_or_none()
        )


def owned(job_id: str, attempt: int):
    return (
        IndexJob.id == job_id,
        IndexJob.status == "running",
        IndexJob.attempt == attempt,
        IndexJob.lease_until > int(time.time()),
    )


@celery_app.task(name="devcollab.index_repository", soft_time_limit=85, time_limit=100)
def run_index(job_id: str) -> None:
    work = claim(job_id)
    if not work:
        return
    cid, requester_id, branch, attempt = work

    def progress(processed: int, total: int) -> None:
        with SessionLocal.begin() as db:
            if not db.scalar(
                update(IndexJob)
                .where(*owned(job_id, attempt))
                .values(files_processed=processed, files_total=total)
                .returning(IndexJob.id)
            ):
                raise Superseded

    try:
        with SessionLocal() as db:
            repo = db.get(Connection, cid)
            if not repo:
                return
            eligible(db, repo, requester_id)
            db.expunge(repo)
        commit, files = source_snapshot(repo, branch, progress)
        with SessionLocal.begin() as db:
            current = db.scalar(
                select(Connection).where(Connection.id == cid).with_for_update()
            )
            if not current:
                return
            row = db.scalar(
                select(IndexJob).where(*owned(job_id, attempt)).with_for_update()
            )
            if not row:
                return
            eligible(db, current, requester_id, lock=True)
            publish_index(db, current, branch, commit, files)
            row.status = "succeeded"
            row.lease_until = None
    except Superseded:
        return
    except (HTTPException, ValueError):
        with SessionLocal.begin() as db:
            db.execute(
                update(IndexJob)
                .where(*owned(job_id, attempt))
                .values(
                    status="failed",
                    lease_until=None,
                    error="Indexing could not read or publish this snapshot.",
                )
            )


@celery_app.task(name="devcollab.reconcile_index_jobs")
def reconcile() -> None:
    now = int(time.time())
    with SessionLocal.begin() as db:
        expired = (
            select(IndexJob.id)
            .where(IndexJob.status == "running", IndexJob.lease_until <= now)
            .order_by(IndexJob.lease_until, IndexJob.id)
            .limit(30)
            .with_for_update(skip_locked=True)
        )
        for job_id in db.scalars(expired).all():
            row = db.get(IndexJob, job_id)
            if row and row.attempt >= MAX_ATTEMPTS:
                row.status = "failed"
                row.error = "Indexing attempts expired. Retry to start a new job."
                row.lease_until = None
            elif row:
                row.status = "queued"
                row.lease_until = None
                row.dispatch_after = now
        db.flush()
        queued = (
            select(IndexJob.id)
            .where(IndexJob.status == "queued", IndexJob.dispatch_after <= now)
            .order_by(IndexJob.dispatch_after, IndexJob.id)
            .limit(30)
            .with_for_update(skip_locked=True)
        )
        job_ids = list(db.scalars(queued))
        if job_ids:
            db.execute(
                update(IndexJob)
                .where(IndexJob.id.in_(job_ids))
                .values(dispatch_after=now + 60)
            )
    for job_id in job_ids:
        dispatch(job_id)
