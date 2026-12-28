"""Workspace intelligence APIs, including durable review state shared with Celery."""

import os
from datetime import timedelta
from typing import Annotated, Literal, cast
from uuid import UUID

from celery import Celery
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response
from kombu.exceptions import OperationalError
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from sqlalchemy import select, true, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .ai_provider import ProviderError, provider
from .auth import User, current_user, require_member
from .citations import verified_citations
from .collab import record_activity
from .db import SessionLocal, get_db
from .engineering_history import EngineeringEvent
from .intel_models import Conversation, Knowledge, KnowledgeRevision, Review, now
from .retrieval import SECRET, index_snapshot, remove_snapshot, retrieve

__all__ = [
    "Conversation",
    "Knowledge",
    "Review",
    "celery_app",
    "index_snapshot",
    "remove_snapshot",
    "router",
]
router = APIRouter(prefix="/workspaces/{workspace_id}/intel", tags=["Intelligence"])
celery_app = Celery(
    "intel",
    broker=os.getenv("CELERY_BROKER_URL", "amqp://guest:guest@localhost:5672//"),
)
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    task_ignore_result=True,
    broker_connection_timeout=4,
    task_publish_retry=False,
    worker_prefetch_multiplier=1,
    imports=("app.repository_jobs", "app.retention", "app.webhook_jobs", "app.mail_outbox"),
    beat_schedule={
        "cleanup-expired-records": {
            "task": "devcollab.cleanup_expired_records",
            "schedule": 300.0,
        },
        "recover-reviews": {"task": "devcollab.reconcile_reviews", "schedule": 60.0},
        "recover-indexing": {
            "task": "devcollab.reconcile_index_jobs",
            "schedule": 30.0,
        },
        "recover-github-webhooks": {
            "task": "devcollab.reconcile_github_webhooks",
            "schedule": 30.0,
        },
        "deliver-transactional-mail": {
            "task": "devcollab.reconcile_mail_outbox",
            "schedule": 30.0,
        },
    },
)

DB = Annotated[Session, Depends(get_db)]
Actor = Annotated[User, Depends(current_user)]
Content = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30000)
]
Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=180)
]
Question = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
]
Tag = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=32)
]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ReviewIn(Input):
    language: Literal[
        "python", "javascript", "typescript", "go", "rust", "java", "sql", "other"
    ]
    code: Content
    context: str = Field(default="", max_length=1500)
    submission_key: UUID
    allow_external: bool = False


class FindingIn(Input):
    status: Literal["open", "resolved", "dismissed"]
    version: int = Field(ge=1)


class DocIn(Input):
    project_id: UUID | None = None
    title: Title
    body: Content
    tags: list[Tag] = Field(default_factory=list, max_length=12)


class DocEdit(DocIn):
    version: int = Field(ge=1)
    archived: bool = False


class Ask(Input):
    retrieval_mode: Literal["keyword", "vector", "hybrid"] = "keyword"
    question: Question
    conversation_id: UUID | None = None
    project_id: UUID | None = None
    repository_id: UUID | None = None
    document_ids: list[UUID] = Field(default_factory=list, max_length=10)
    allow_external: bool = False

    @model_validator(mode="after")
    def valid_context(self):
        if self.repository_id and self.document_ids:
            raise ValueError("Choose a repository or selected documents")
        if len(set(self.document_ids)) != len(self.document_ids):
            raise ValueError("Select each document once")
        if self.document_ids and self.retrieval_mode != "keyword":
            raise ValueError("Selected documents require keyword retrieval")
        self.document_ids.sort()
        return self


def scoped(db: Session, model, workspace_id: str, identifier: str):
    obj = db.scalar(
        select(model).where(model.id == identifier, model.workspace_id == workspace_id)
    )
    if obj is None:
        raise HTTPException(404, "Record unavailable")
    return obj


def checked_provider(allow_external: bool, text: str):
    try:
        service = provider()
    except ProviderError as exc:
        raise HTTPException(503, str(exc)) from exc
    if service.name != "demo":
        if not allow_external:
            raise HTTPException(
                422,
                "Consent is required to send selected content to the external provider",
            )
        if SECRET.search(text):
            raise HTTPException(
                422, "Remove likely credentials before sending content externally"
            )
    return service


def summary(row: Review):
    return {
        key: getattr(row, key)
        for key in (
            "id",
            "language",
            "provider",
            "status",
            "error",
            "created_at",
            "version",
        )
    }


def record_review_outcome(db: Session, review: Review, status: str) -> None:
    record_activity(
        db,
        review.workspace_id,
        None,
        "review." + status,
        "Code review " + status,
        [review.user_id],
        "review:" + review.id + ":" + status,
    )


def close_job(db: Session, review: Review, status: str, error=None, findings=None):
    result = db.execute(
        update(Review)
        .where(
            Review.id == review.id,
            Review.status == "running",
            Review.version == review.version,
        )
        .values(
            status=status,
            error=error,
            findings=findings or [],
            version=Review.version + 1,
        )
    )
    if cast(CursorResult, result).rowcount:
        record_review_outcome(db, review, status)
    db.commit()


@celery_app.task(name="devcollab.review", soft_time_limit=100, time_limit=115)
def process_review(review_id: str):
    with SessionLocal() as db:
        claim = db.execute(
            update(Review)
            .where(Review.id == review_id, Review.status == "queued")
            .values(status="running", version=Review.version + 1)
        )
        db.commit()
        if not cast(CursorResult, claim).rowcount:
            return
        review = db.get(Review, review_id)
        if review is None:
            return
        try:
            service = provider()
            if review.provider != service.name:
                raise ProviderError(
                    "Provider configuration changed. Submit a new review."
                )
            requester = db.get(User, review.user_id)
            if requester is None:
                raise ProviderError("Requester no longer has access.")
            try:
                require_member(review.workspace_id, db, requester, write=True)
            except HTTPException:
                raise ProviderError("Requester no longer has write access.") from None
            result = service.review(review.language, review.code, review.context)
        except ProviderError as exc:
            close_job(db, review, "failed", str(exc))
            return
        close_job(
            db,
            review,
            "completed",
            findings=[
                {**item.model_dump(), "status": "open"} for item in result.findings
            ],
        )


def expire_stalled(db, workspace_id):
    # A lost broker message or killed worker must not leave a job pending forever.
    db.execute(
        update(Review)
        .where(
            Review.workspace_id == workspace_id,
            Review.status.in_(["queued", "running"]),
            Review.updated_at < now() - timedelta(minutes=15),
        )
        .values(
            status="failed",
            error="Job expired. Submit a new review.",
            version=Review.version + 1,
        )
    )
    db.commit()


@router.get("/capabilities")
def capabilities(workspace_id: str, db: DB, user: Actor):
    require_member(workspace_id, db, user)
    from .embeddings import configuration

    embedding_provider, _ = configuration()
    return {
        "embedding_provider": embedding_provider,
        "vector_supported": embedding_provider in {"demo", "openai"}
        and db.get_bind().dialect.name == "postgresql",
        "provider": os.getenv("AI_PROVIDER", "demo"),
        "model": os.getenv("OPENAI_MODEL")
        if os.getenv("AI_PROVIDER") == "openai"
        else "local rules",
        "retrieval": "keyword",
        "streaming": True,
        "job_mode": os.getenv("INTEL_JOB_MODE", "local"),
    }


@router.get("/reviews")
def reviews(workspace_id: str, db: DB, user: Actor, offset: int = Query(0, ge=0)):
    require_member(workspace_id, db, user)
    expire_stalled(db, workspace_id)
    return [
        summary(row)
        for row in db.scalars(
            select(Review)
            .where(Review.workspace_id == workspace_id)
            .order_by(Review.created_at.desc(), Review.id)
            .offset(offset)
            .limit(50)
        )
    ]


@router.post("/reviews", status_code=202)
def submit(
    workspace_id: str, body: ReviewIn, tasks: BackgroundTasks, db: DB, user: Actor
):
    require_member(workspace_id, db, user, write=True)
    service = checked_provider(body.allow_external, body.code + "\n" + body.context)
    key = str(body.submission_key)
    row = Review(
        workspace_id=workspace_id,
        user_id=user.id,
        submission_key=key,
        language=body.language,
        code=body.code,
        context=body.context,
        provider=service.name,
    )
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(
            select(Review).where(
                Review.workspace_id == workspace_id,
                Review.user_id == user.id,
                Review.submission_key == key,
            )
        )
        if not existing:
            raise
        if (body.code, body.language, body.context, service.name) != (
            existing.code,
            existing.language,
            existing.context,
            existing.provider,
        ):
            raise HTTPException(
                409, "Submission key already used for different content"
            )
        return summary(existing)
    schedule_review(row, tasks, db)
    return summary(row)


def schedule_review(row: Review, tasks: BackgroundTasks, db: Session) -> None:
    mode = os.getenv("INTEL_JOB_MODE", "local")
    if mode == "local":
        tasks.add_task(process_review.run, row.id)
    elif mode == "celery":
        try:
            process_review.apply_async(args=[row.id], retry=False)
        except OperationalError:
            fail_queued_review(
                db, row, "Job broker unavailable. Retry with a new submission."
            )
    else:
        fail_queued_review(db, row, "Unknown job execution mode.")


def fail_queued_review(db: Session, row: Review, error: str) -> None:
    changed = db.execute(
        update(Review)
        .where(
            Review.id == row.id,
            Review.version == row.version,
            Review.status == "queued",
        )
        .values(status="failed", error=error, version=Review.version + 1)
    )
    if cast(CursorResult, changed).rowcount:
        record_review_outcome(db, row, "failed")
    db.commit()
    db.refresh(row)


@celery_app.task(name="devcollab.reconcile_reviews")
def reconcile_reviews():
    """Recover a bounded batch. Version fencing makes old results ineligible."""
    recovered = failed = 0
    with SessionLocal() as db:
        candidates = list(
            db.scalars(
                select(Review)
                .where(
                    Review.status.in_(["queued", "running"]),
                    Review.updated_at < now() - timedelta(minutes=3),
                )
                .order_by(Review.updated_at, Review.id)
                .limit(100)
            )
        )
        for row in candidates:
            exhausted = row.recovery_count >= 3
            status = "failed" if exhausted else "queued"
            changed = db.execute(
                update(Review)
                .where(
                    Review.id == row.id,
                    Review.version == row.version,
                    Review.status.in_(["queued", "running"]),
                )
                .values(
                    status=status,
                    version=Review.version + 1,
                    recovery_count=Review.recovery_count + 1,
                    error="Recovery limit reached. Retry explicitly."
                    if exhausted
                    else None,
                )
            )
            won = bool(cast(CursorResult, changed).rowcount)
            if won and exhausted:
                record_review_outcome(db, row, "failed")
            db.commit()
            if not won:
                continue
            if exhausted:
                failed += 1
                continue
            try:
                process_review.apply_async(args=[row.id], retry=False)
                recovered += 1
            except OperationalError:
                # The durable queued row remains discoverable after the next timeout.
                # Never acknowledge completion merely because publication was attempted.
                continue
    return {"recovered": recovered, "failed": failed}


class RetryReview(Input):
    version: int = Field(ge=1)
    allow_external: bool = False


@router.post("/reviews/{review_id}/retry", status_code=202)
def retry_review(
    workspace_id: str,
    review_id: str,
    body: RetryReview,
    tasks: BackgroundTasks,
    db: DB,
    user: Actor,
):
    require_member(workspace_id, db, user, write=True)
    row = scoped(db, Review, workspace_id, review_id)
    if row.status not in {"failed", "cancelled"}:
        raise HTTPException(409, "Only failed or cancelled jobs can be retried")
    service = checked_provider(body.allow_external, row.code + "\n" + row.context)
    # Version guards prevent two retry clicks publishing the same attempt.
    guarded_update(
        db,
        Review,
        row,
        body.version,
        {
            "status": "queued",
            "error": None,
            "findings": [],
            "provider": service.name,
            "recovery_count": 0,
        },
    )
    schedule_review(row, tasks, db)
    return summary(row)


@router.get("/reviews/{review_id}")
def review_detail(workspace_id: str, review_id: str, db: DB, user: Actor):
    require_member(workspace_id, db, user)
    expire_stalled(db, workspace_id)
    row = scoped(db, Review, workspace_id, review_id)
    return {
        **summary(row),
        "code": row.code,
        "context": row.context,
        "findings": row.findings,
    }


class CancelReview(Input):
    version: int = Field(ge=1)


@router.post("/reviews/{review_id}/cancel")
def cancel_review(
    workspace_id: str,
    review_id: str,
    db: DB,
    user: Actor,
    data: CancelReview | None = None,
):
    require_member(workspace_id, db, user, write=True)
    scoped(db, Review, workspace_id, review_id)
    res = db.execute(
        update(Review)
        .where(
            Review.workspace_id == workspace_id,
            Review.id == review_id,
            Review.status.in_(["queued", "running"]),
            # Current clients fence a delayed cancel against the viewed attempt.
            # Bodyless legacy clients retain explicit cancel-current semantics.
            Review.version == data.version if data is not None else true(),
        )
        .values(status="cancelled", version=Review.version + 1)
    )
    if not cast(CursorResult, res).rowcount:
        raise HTTPException(
            409, "Job changed or already finished; reload before cancelling"
        )
    db.commit()
    return {"status": "cancelled"}


@router.patch("/reviews/{review_id}/findings/{index}")
def mark_finding(
    workspace_id: str, review_id: str, index: int, body: FindingIn, db: DB, user: Actor
):
    require_member(workspace_id, db, user, write=True)
    row = scoped(db, Review, workspace_id, review_id)
    findings = list(row.findings)
    if not 0 <= index < len(findings):
        raise HTTPException(404, "Finding unavailable")
    previous = findings[index].get("status", "open")
    findings[index] = {**findings[index], "status": body.status}
    guarded_update(db, Review, row, body.version, {"findings": findings}, commit=False)
    if previous != body.status:
        db.add(
            EngineeringEvent(
                workspace_id=workspace_id,
                entity_id=row.id,
                kind="finding_status",
                previous=previous,
                state=body.status,
                occurred_at=now(),
                measures={"index": index},
            )
        )
    db.commit()
    return {"version": row.version, "findings": row.findings}


def guarded_update(db, model, row, version, values, *, commit=True):
    res = db.execute(
        update(model)
        .where(
            model.id == row.id,
            model.workspace_id == row.workspace_id,
            model.version == version,
        )
        .values(**values, version=model.version + 1)
    )
    if not cast(CursorResult, res).rowcount:
        raise HTTPException(409, "Changed by another request. Reload and retry.")
    if commit:
        db.commit()
    db.refresh(row)


def doc_view(row, author=None):
    result = {
        key: getattr(row, key)
        for key in (
            "id",
            "user_id",
            "title",
            "body",
            "tags",
            "version",
            "updated_at",
            "archived",
            "project_id",
        )
    }
    result["author_name"] = author
    return result


def record_revision(db, row, editor):
    # Snapshot publication belongs to the same transaction as the conditional edit.
    db.add(
        KnowledgeRevision(
            document_id=row.id,
            version=row.version,
            editor_id=editor.id,
            editor_name=editor.name,
            title=row.title,
            body=row.body,
            tags=list(row.tags),
            archived=row.archived,
            project_id=row.project_id,
        )
    )


def document_fields(db, workspace_id, user, body):
    fields = body.model_dump(exclude={"version"})
    if body.project_id is not None:
        from .work import project_access

        project_access(db, workspace_id, str(body.project_id), user, True)
        fields["project_id"] = str(body.project_id)
    return fields


@router.get("/knowledge")
def knowledge(
    workspace_id: str,
    db: DB,
    user: Actor,
    offset: int = Query(0, ge=0),
    archived: bool = False,
    project_id: UUID | None = None,
):
    require_member(workspace_id, db, user)
    query = (
        select(Knowledge, User.name)
        .join(User, Knowledge.user_id == User.id)
        .where(Knowledge.workspace_id == workspace_id, Knowledge.archived == archived)
    )
    if project_id is not None:
        from .work import project_access

        project_access(db, workspace_id, str(project_id), user)
        query = query.where(Knowledge.project_id == str(project_id))
    return [
        doc_view(row, author)
        for row, author in db.execute(
            query.order_by(Knowledge.updated_at.desc(), Knowledge.id)
            .offset(offset)
            .limit(30)
        )
    ]


@router.post("/knowledge", status_code=201)
def new_doc(workspace_id: str, body: DocIn, db: DB, user: Actor):
    require_member(workspace_id, db, user, write=True)
    row = Knowledge(
        workspace_id=workspace_id,
        user_id=user.id,
        **document_fields(db, workspace_id, user, body),
    )
    db.add(row)
    db.flush()
    record_revision(db, row, user)
    db.commit()
    return doc_view(row, user.name)


@router.get("/knowledge/{doc_id}")
def document_detail(workspace_id: str, doc_id: str, db: DB, user: Actor):
    require_member(workspace_id, db, user)
    row = scoped(db, Knowledge, workspace_id, doc_id)
    author = db.get(User, row.user_id)
    return doc_view(row, author.name if author else None)


@router.put("/knowledge/{doc_id}")
def edit_doc(workspace_id: str, doc_id: str, body: DocEdit, db: DB, user: Actor):
    require_member(workspace_id, db, user, write=True)
    row = scoped(db, Knowledge, workspace_id, doc_id)
    guarded_update(
        db,
        Knowledge,
        row,
        body.version,
        document_fields(db, workspace_id, user, body),
        commit=False,
    )
    record_revision(db, row, user)
    db.commit()
    author = db.get(User, row.user_id)
    return doc_view(row, author.name if author else None)


@router.get("/knowledge/{doc_id}/history")
def document_history(
    workspace_id: str, doc_id: str, db: DB, user: Actor, offset: int = Query(0, ge=0)
):
    require_member(workspace_id, db, user)
    scoped(db, Knowledge, workspace_id, doc_id)
    return [
        {
            "version": row.version,
            "title": row.title,
            "editor_name": row.editor_name,
            "recorded_at": row.recorded_at,
            "archived": row.archived,
            "project_id": row.project_id,
        }
        for row in db.scalars(
            select(KnowledgeRevision)
            .where(KnowledgeRevision.document_id == doc_id)
            .order_by(KnowledgeRevision.version.desc())
            .offset(offset)
            .limit(30)
        )
    ]


@router.get("/knowledge/{doc_id}/history/{version}")
def document_revision(
    workspace_id: str, doc_id: str, version: int, db: DB, user: Actor
):
    require_member(workspace_id, db, user)
    scoped(db, Knowledge, workspace_id, doc_id)
    row = db.get(KnowledgeRevision, (doc_id, version))
    if row is None:
        raise HTTPException(404, "Document revision unavailable")
    return {
        "version": row.version,
        "title": row.title,
        "body": row.body,
        "tags": row.tags,
        "archived": row.archived,
        "project_id": row.project_id,
        "editor_name": row.editor_name,
        "recorded_at": row.recorded_at,
    }


@router.get("/search")
def search(
    workspace_id: str, db: DB, user: Actor, q: str = Query(min_length=1, max_length=300)
):
    require_member(workspace_id, db, user)
    return {"mode": "keyword", "sources": retrieve(db, workspace_id, q)}


def thread_for(db, workspace_id, user, thread_id):
    thread = scoped(db, Conversation, workspace_id, str(thread_id))
    if thread.user_id != user.id:
        raise HTTPException(404, "Conversation unavailable")
    return thread


@router.get("/conversations")
def conversations(workspace_id: str, db: DB, user: Actor):
    require_member(workspace_id, db, user)
    return [
        {"id": r.id, "title": r.title}
        for r in db.scalars(
            select(Conversation)
            .where(
                Conversation.workspace_id == workspace_id,
                Conversation.user_id == user.id,
            )
            .order_by(Conversation.updated_at.desc())
            .limit(50)
        )
    ]


@router.get("/conversations/{thread_id}")
def conversation(workspace_id: str, thread_id: str, db: DB, user: Actor):
    require_member(workspace_id, db, user)
    r = thread_for(db, workspace_id, user, thread_id)
    return {"id": r.id, "title": r.title, "messages": r.messages}


@router.delete("/conversations/{thread_id}", status_code=204)
def delete_conversation(workspace_id: str, thread_id: str, db: DB, user: Actor):
    require_member(workspace_id, db, user)
    thread = thread_for(db, workspace_id, user, thread_id)
    from .assistant import erase_for_conversation

    erase_for_conversation(db, workspace_id, user.id, thread.id)
    db.delete(thread)
    db.flush()
    # FK deletion may have waited for an in-flight submission to commit. Sweep
    # again in this transaction so that newly visible request is erased too.
    erase_for_conversation(db, workspace_id, user.id, thread.id)
    db.commit()
    return Response(status_code=204)


@router.post("/ask")
def ask(workspace_id: str, body: Ask, db: DB, user: Actor):
    require_member(workspace_id, db, user, write=True)
    from .assistant import context_scope

    context_scope(
        db,
        workspace_id,
        user,
        str(body.project_id) if body.project_id else None,
        str(body.repository_id) if body.repository_id else None,
        [str(identifier) for identifier in body.document_ids],
    )
    thread = (
        thread_for(db, workspace_id, user, body.conversation_id)
        if body.conversation_id
        else None
    )
    messages = thread.messages if thread else []
    if len(messages) >= 40:
        raise HTTPException(422, "Conversation is full. Start a new one.")
    if body.retrieval_mode in {"vector", "hybrid"}:
        from .embeddings import hybrid_search, vector_search

        search = hybrid_search if body.retrieval_mode == "hybrid" else vector_search
        retrieval = search(
            db,
            workspace_id,
            body.question,
            body.allow_external,
            project_id=str(body.project_id) if body.project_id else None,
            repository_id=str(body.repository_id) if body.repository_id else None,
        )
        sources = retrieval["sources"]
        retrieval_mode = retrieval["mode"]
    else:
        sources = retrieve(
            db,
            workspace_id,
            body.question,
            project_id=str(body.project_id) if body.project_id else None,
            repository_id=str(body.repository_id) if body.repository_id else None,
            document_ids=[str(identifier) for identifier in body.document_ids],
        )
        retrieval_mode = "keyword"
    history = [
        {"question": m["question"][:500], "answer": m["answer"][:500]}
        for m in messages
        if m.get("project_id") == (str(body.project_id) if body.project_id else None)
        and m.get("repository_id")
        == (str(body.repository_id) if body.repository_id else None)
        and m.get("document_ids", [])
        == [str(identifier) for identifier in body.document_ids]
    ][-3:]
    service = checked_provider(
        body.allow_external, str(sources) + body.question + str(history)
    )
    try:
        answer = service.answer(body.question, sources, history)
        citations = verified_citations(answer, sources)
    except ProviderError as exc:
        raise HTTPException(503, str(exc)) from exc
    response = {
        "question": body.question,
        "project_id": str(body.project_id) if body.project_id else None,
        "repository_id": str(body.repository_id) if body.repository_id else None,
        "document_ids": [str(identifier) for identifier in body.document_ids],
        "retrieval_mode": retrieval_mode,
        "answer": answer,
        "sources": sources,
        "citations": citations,
        "provider": service.name,
    }
    if thread:
        guarded_update(
            db,
            Conversation,
            thread,
            thread.version,
            {"messages": [*messages, response]},
        )
    else:
        thread = Conversation(
            workspace_id=workspace_id,
            user_id=user.id,
            title=body.question[:100],
            messages=[response],
        )
        db.add(thread)
        db.commit()
    return {"id": thread.id, "title": thread.title, "messages": thread.messages}
