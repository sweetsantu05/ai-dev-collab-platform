"""Durable private assistant attempts. SQL claims fence duplicate stream consumers."""

import hashlib
import json
import os
from typing import Annotated
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPBearer
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import (
    JSON,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    case,
    func,
    select,
    update,
)
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Mapped, Session, mapped_column

from .ai_provider import ProviderError
from .auth import User, authenticated, current_user, now, require_member, throttle
from .citations import verified_citations
from .db import Base, SessionLocal, get_db, settings
from .intel import Ask, checked_provider, thread_for
from .intel_models import Conversation, uid
from .retrieval import retrieve

router = APIRouter(
    prefix="/workspaces/{workspace_id}/assistant/requests", tags=["Assistant streaming"]
)
DB = Annotated[Session, Depends(get_db)]
Actor = Annotated[User, Depends(current_user)]


class AssistantRequest(Base):
    __tablename__ = "assistant_requests"
    __table_args__ = (UniqueConstraint("workspace_id", "user_id", "submission_key"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    workspace_id: Mapped[str] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE")
    )
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    submission_key: Mapped[str] = mapped_column(String(36))
    fingerprint: Mapped[str] = mapped_column(String(64))
    payload: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(20), default="queued")
    attempt: Mapped[int] = mapped_column(default=1)
    partial: Mapped[str] = mapped_column(Text, default="")
    error: Mapped[str | None] = mapped_column(String(200), nullable=True)
    updated: Mapped[int] = mapped_column(default=now)
    conversation_id: Mapped[str | None] = mapped_column(
        ForeignKey("ai_conversations.id", ondelete="SET NULL"), nullable=True
    )


class Submit(Ask):
    submission_key: UUID


class Attempt(BaseModel):
    model_config = ConfigDict(extra="forbid")
    attempt: int = Field(ge=1)


class ProcessingAttempt(Attempt):
    allow_external: bool = False


def fresh_consent(row, allowed):
    external = os.getenv("AI_PROVIDER", "demo") != "demo" or (
        row.payload.get("retrieval_mode") in {"vector", "hybrid"}
        and os.getenv("EMBEDDING_PROVIDER", "disabled") not in {"disabled", "demo"}
    )
    if external and not row.payload.get("allow_external"):
        raise HTTPException(422, "Start a new request with external processing consent")
    if external and not allowed:
        raise HTTPException(
            422, "Confirm external processing for this recovery or retry"
        )


def owned(db, workspace_id, user, request_id, write=False):
    require_member(workspace_id, db, user, write=write)
    row = db.scalar(
        select(AssistantRequest).where(
            AssistantRequest.id == request_id,
            AssistantRequest.workspace_id == workspace_id,
            AssistantRequest.user_id == user.id,
        )
    )
    if row is None:
        raise HTTPException(404, "Assistant request unavailable")
    return row


def context_scope(
    db,
    workspace_id,
    user,
    project_id=None,
    repository_id=None,
    document_ids=(),
    sources=(),
):
    if not project_id and not repository_id and not document_ids and not sources:
        return
    from .github_routes import Connection
    from .intel_models import Knowledge, SourceChunk
    from .retrieval import project_repository_ids
    from .work import project_access
    from .work_models import Issue, Sprint

    if project_id:
        project_access(db, workspace_id, project_id, user)
    repositories = (
        set(db.scalars(project_repository_ids(workspace_id, project_id)).all())
        if project_id
        else set()
    )
    if repository_id:
        repository = db.get(Connection, repository_id)
        if (
            repository is None
            or repository.workspace_id != workspace_id
            or (project_id and repository_id not in repositories)
        ):
            raise HTTPException(404, "Repository unavailable in selected context")
    selected = set(document_ids)
    if selected:
        documents = db.scalars(
            select(Knowledge).where(
                Knowledge.id.in_(selected),
                Knowledge.workspace_id == workspace_id,
                Knowledge.archived.is_(False),
            )
        ).all()
        if len(documents) != len(selected) or any(
            project_id and doc.project_id != project_id for doc in documents
        ):
            raise HTTPException(404, "Document unavailable in selected context")
    for source in sources:
        if source.get("repository_id"):
            chunk = db.get(SourceChunk, source["id"])
            if (
                chunk is None
                or chunk.workspace_id != workspace_id
                or (project_id and chunk.repository_id not in repositories)
                or (repository_id and chunk.repository_id != repository_id)
                or selected
            ):
                raise HTTPException(
                    409, "Selected sources changed; start a new request"
                )
        elif source.get("kind") == "knowledge":
            document = db.get(Knowledge, source["id"])
            if (
                document is None
                or document.workspace_id != workspace_id
                or (project_id and document.project_id != project_id)
                or document.archived
                or (selected and document.id not in selected)
                or repository_id
            ):
                raise HTTPException(
                    409, "Selected sources changed; start a new request"
                )
        elif source.get("kind") in {"issue", "sprint"}:
            model = Issue if source["kind"] == "issue" else Sprint
            item = db.get(model, source["id"])
            if (
                item is None
                or item.project_id != project_id
                or (source["kind"] == "issue" and getattr(item, "archived", False))
                or repository_id
                or selected
            ):
                raise HTTPException(
                    409, "Selected sources changed; start a new request"
                )


def request_scope(db, workspace_id, user, payload, sources=()):
    context_scope(
        db,
        workspace_id,
        user,
        payload.get("project_id"),
        payload.get("repository_id"),
        payload.get("document_ids", []),
        sources,
    )


def view(row):
    return {
        **{
            key: getattr(row, key)
            for key in (
                "id",
                "status",
                "attempt",
                "partial",
                "error",
                "conversation_id",
            )
        },
        "content_removed": not bool(row.payload),
        "question": row.payload.get("question"),
        "retrieval_mode": row.payload.get("retrieval_mode"),
        "project_id": row.payload.get("project_id"),
        "repository_id": row.payload.get("repository_id"),
        "document_ids": row.payload.get("document_ids", []),
    }


def reserve_capacity(
    db: Session, user_id: str, ignore_id: str | None = None, *, locked: bool = False
):
    """Serialize active-request admission for a user on PostgreSQL."""
    if not locked:
        db.scalar(select(User.id).where(User.id == user_id).with_for_update())
    active = select(func.count()).select_from(AssistantRequest).where(
        AssistantRequest.user_id == user_id,
        AssistantRequest.status.in_(["queued", "running"]),
    )
    if ignore_id:
        active = active.where(AssistantRequest.id != ignore_id)
    if (db.scalar(active) or 0) >= settings().assistant_max_active_requests:
        raise HTTPException(
            429, "Too many active AI requests. Finish or cancel one before retrying."
        )


@router.post("", status_code=201)
def submit(workspace_id: str, body: Submit, request: Request, db: DB, user: Actor):
    require_member(workspace_id, db, user, write=True)
    throttle(request, db, "assistant:" + user.id, 60)
    payload = body.model_dump(mode="json", exclude={"submission_key"})
    request_scope(db, workspace_id, user, payload)
    fingerprint = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode()
    ).hexdigest()
    query = select(AssistantRequest).where(
        AssistantRequest.workspace_id == workspace_id,
        AssistantRequest.user_id == user.id,
        AssistantRequest.submission_key == str(body.submission_key),
    )
    row = db.scalar(query)
    if row is None:
        # A user-row lock makes the count and insert one admission transaction.
        # Re-read the key after waiting so an identical concurrent submission replays.
        db.scalar(select(User.id).where(User.id == user.id).with_for_update())
        row = db.scalar(query)
    if row is None:
        reserve_capacity(db, user.id, locked=True)
        if body.conversation_id:
            thread_for(db, workspace_id, user, body.conversation_id)
        row = AssistantRequest(
            workspace_id=workspace_id,
            user_id=user.id,
            submission_key=str(body.submission_key),
            fingerprint=fingerprint,
            payload=payload,
            # Also retain the input thread FK while queued. Its FK lock prevents
            # a submission from committing after that thread has been deleted.
            conversation_id=str(body.conversation_id) if body.conversation_id else None,
        )
        db.add(row)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            row = db.scalar(query)
            if row is None:
                raise HTTPException(
                    409, "Request changed; retry the same key"
                ) from None
    if row.fingerprint != fingerprint:
        raise HTTPException(409, "Idempotency key already belongs to different input")
    return view(row)


@router.get("")
def request_history(
    workspace_id: str, db: DB, user: Actor, offset: int = Query(0, ge=0)
):
    require_member(workspace_id, db, user)
    rows = db.scalars(
        select(AssistantRequest)
        .where(
            AssistantRequest.workspace_id == workspace_id,
            AssistantRequest.user_id == user.id,
        )
        .order_by(AssistantRequest.updated.desc(), AssistantRequest.id)
        .offset(offset)
        .limit(30)
    )
    # Listing metadata never includes input, fingerprints or potentially large partials.
    return [
        {
            key: value
            for key, value in view(row).items()
            if key not in {"partial", "question", "retrieval_mode"}
        }
        for row in rows
    ]


@router.get("/{request_id}")
def detail(workspace_id: str, request_id: str, db: DB, user: Actor):
    return view(owned(db, workspace_id, user, request_id))


def erase_for_conversation(db, workspace_id, user_id, conversation_id):
    # Keep only the key/fingerprint tombstone: replay must not recreate deleted work.
    db.execute(
        update(AssistantRequest)
        .where(
            AssistantRequest.workspace_id == workspace_id,
            AssistantRequest.user_id == user_id,
            (
                (AssistantRequest.conversation_id == conversation_id)
                | (
                    AssistantRequest.payload["conversation_id"].as_string()
                    == conversation_id
                )
            ),
        )
        .values(
            payload={},
            partial="",
            conversation_id=None,
            status=case(
                (AssistantRequest.status == "completed", "completed"), else_="cancelled"
            ),
            attempt=AssistantRequest.attempt + 1,
            error="Conversation data removed",
            updated=now(),
        )
    )


@router.delete("/{request_id}", status_code=204)
def erase_request(workspace_id: str, request_id: str, db: DB, user: Actor):
    row = owned(db, workspace_id, user, request_id)
    if row.payload:
        db.execute(
            update(AssistantRequest)
            .where(AssistantRequest.id == row.id)
            .values(
                payload={},
                partial="",
                attempt=AssistantRequest.attempt + 1,
                status=case(
                    (AssistantRequest.status == "completed", "completed"),
                    else_="cancelled",
                ),
                error="Request data removed",
                updated=now(),
            )
        )
        db.commit()


@router.post("/{request_id}/cancel")
def cancel(workspace_id: str, request_id: str, body: Attempt, db: DB, user: Actor):
    row = owned(db, workspace_id, user, request_id, True)
    changed = db.execute(
        update(AssistantRequest)
        .where(
            AssistantRequest.id == row.id,
            AssistantRequest.attempt == body.attempt,
            AssistantRequest.status.in_(["queued", "running"]),
        )
        .values(status="cancelled", updated=now())
        .returning(AssistantRequest.id)
    ).scalar_one_or_none()
    if changed is None:
        raise HTTPException(409, "Generation already changed")
    db.commit()
    db.refresh(row)
    return view(row)


@router.post("/{request_id}/retry")
def retry(
    workspace_id: str, request_id: str, body: ProcessingAttempt, db: DB, user: Actor
):
    row = owned(db, workspace_id, user, request_id, True)
    if not row.payload:
        raise HTTPException(410, "Request content was removed")
    request_scope(db, workspace_id, user, row.payload)
    fresh_consent(row, body.allow_external)
    reserve_capacity(db, user.id, row.id)
    eligible = AssistantRequest.status.in_(["failed", "interrupted", "cancelled"]) | (
        (AssistantRequest.status == "running") & (AssistantRequest.updated < now() - 90)
    )
    changed = db.execute(
        update(AssistantRequest)
        .where(
            AssistantRequest.id == row.id,
            AssistantRequest.attempt == body.attempt,
            eligible,
        )
        .values(
            status="queued",
            attempt=AssistantRequest.attempt + 1,
            partial="",
            error=None,
            updated=now(),
        )
        .returning(AssistantRequest.id)
    ).scalar_one_or_none()
    if changed is None:
        raise HTTPException(409, "Only stopped or stale generations can be retried")
    db.commit()
    db.refresh(row)
    return view(row)


def event(kind, **data):
    return json.dumps({"type": kind, **data}) + "\n"


def generate(request_id, attempt, token):
    """Short transactions persist progress; no SQL lock is held over provider I/O."""
    terminal = False
    try:
        with SessionLocal() as db:
            session = authenticated(db, token)
            user = db.get(User, session.user_id)
            row = db.get(AssistantRequest, request_id)
            if user is None or row is None:
                raise HTTPException(401, "Session unavailable")
            owned(db, row.workspace_id, user, row.id, True)
            if row.status != "running" or row.attempt != attempt:
                terminal = True
                yield event("stopped")
                return
            payload = row.payload
            workspace_id = row.workspace_id
            project_id = payload.get("project_id")
            request_scope(db, workspace_id, user, payload)
            thread = (
                thread_for(db, workspace_id, user, payload["conversation_id"])
                if payload["conversation_id"]
                else None
            )
            messages = thread.messages if thread else []
            if len(messages) >= 40:
                raise HTTPException(422, "Conversation is full")
            if payload["retrieval_mode"] in {"vector", "hybrid"}:
                from .embeddings import hybrid_search, vector_search

                search = (
                    hybrid_search
                    if payload["retrieval_mode"] == "hybrid"
                    else vector_search
                )
                result = search(
                    db,
                    workspace_id,
                    payload["question"],
                    payload["allow_external"],
                    project_id=project_id,
                    repository_id=payload.get("repository_id"),
                )
                sources = result["sources"]
                mode = result["mode"]
            else:
                sources = retrieve(
                    db,
                    workspace_id,
                    payload["question"],
                    project_id=project_id,
                    repository_id=payload.get("repository_id"),
                    document_ids=payload.get("document_ids", []),
                )
                mode = "keyword"
            request_scope(db, workspace_id, user, payload, sources)
            history = [
                {"question": m["question"][:500], "answer": m["answer"][:500]}
                for m in messages
                if m.get("project_id") == project_id
                and m.get("repository_id") == payload.get("repository_id")
                and m.get("document_ids", []) == payload.get("document_ids", [])
            ][-3:]
            service = checked_provider(
                payload["allow_external"],
                str(sources) + payload["question"] + str(history),
            )
        yield event(
            "start", provider=service.name, sources=sources, retrieval_mode=mode
        )
        answer = ""
        for delta in service.stream_answer(payload["question"], sources, history):
            if not isinstance(delta, str) or len(answer) + len(delta) > 20000:
                raise ValueError("Invalid output")
            answer += delta
            with SessionLocal() as db:
                session = authenticated(db, token)
                user = db.get(User, session.user_id)
                if user is None:
                    raise HTTPException(401, "Session unavailable")
                owned(db, workspace_id, user, request_id, True)
                request_scope(db, workspace_id, user, payload, sources)
                changed = db.execute(
                    update(AssistantRequest)
                    .where(
                        AssistantRequest.id == request_id,
                        AssistantRequest.attempt == attempt,
                        AssistantRequest.status == "running",
                    )
                    .values(partial=answer, updated=now())
                    .returning(AssistantRequest.id)
                ).scalar_one_or_none()
                db.commit()
                if changed is None:
                    terminal = True
                    yield event("stopped")
                    return
            yield event("delta", text=delta)
        if not answer.strip():
            raise ValueError("Empty output")
        citations = verified_citations(answer, sources)
        with SessionLocal() as db:
            session = authenticated(db, token)
            user = db.get(User, session.user_id)
            if user is None:
                raise HTTPException(401, "Session unavailable")
            owned(db, workspace_id, user, request_id, True)
            request_scope(db, workspace_id, user, payload, sources)
            # Claim finalization before appending. Cancellation/retries invalidate this fence.
            changed = db.execute(
                update(AssistantRequest)
                .where(
                    AssistantRequest.id == request_id,
                    AssistantRequest.attempt == attempt,
                    AssistantRequest.status == "running",
                )
                .values(status="completed", updated=now())
                .returning(AssistantRequest.id)
            ).scalar_one_or_none()
            if changed is None:
                terminal = True
                yield event("stopped")
                return
            message = {
                "question": payload["question"],
                "project_id": project_id,
                "repository_id": payload.get("repository_id"),
                "document_ids": payload.get("document_ids", []),
                "answer": answer,
                "sources": sources,
                "citations": citations,
                "provider": service.name,
                "retrieval_mode": mode,
            }
            if payload["conversation_id"]:
                thread = db.scalar(
                    select(Conversation)
                    .where(
                        Conversation.id == payload["conversation_id"],
                        Conversation.workspace_id == workspace_id,
                        Conversation.user_id == user.id,
                    )
                    .with_for_update()
                )
                if thread is None or len(thread.messages) >= 40:
                    raise ValueError("Conversation unavailable")
                thread.messages = [*thread.messages, message]
                thread.version += 1
            else:
                thread = Conversation(
                    workspace_id=workspace_id,
                    user_id=user.id,
                    title=payload["question"][:100],
                    messages=[message],
                )
                db.add(thread)
                db.flush()
            finished = db.get(AssistantRequest, request_id)
            if finished is None:
                raise ValueError("Request disappeared")
            finished.conversation_id = thread.id
            db.commit()
            terminal = True
            yield event("done", conversation_id=thread.id)
    except (
        ProviderError,
        HTTPException,
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        httpx.HTTPError,
        SQLAlchemyError,
    ):
        with SessionLocal() as db:
            db.execute(
                update(AssistantRequest)
                .where(
                    AssistantRequest.id == request_id,
                    AssistantRequest.attempt == attempt,
                    AssistantRequest.status == "running",
                )
                .values(
                    status="failed",
                    error="Generation failed. Review partial output before retrying.",
                    updated=now(),
                )
            )
            db.commit()
        terminal = True
        yield event("error", message="Generation failed. You may explicitly retry.")
    finally:
        if not terminal:
            with SessionLocal() as db:
                db.execute(
                    update(AssistantRequest)
                    .where(
                        AssistantRequest.id == request_id,
                        AssistantRequest.attempt == attempt,
                        AssistantRequest.status == "running",
                    )
                    .values(
                        status="interrupted",
                        error="Connection interrupted",
                        updated=now(),
                    )
                )
                db.commit()


@router.post("/{request_id}/stream")
def stream(
    workspace_id: str,
    request_id: str,
    body: ProcessingAttempt,
    db: DB,
    user: Actor,
    credentials=Depends(HTTPBearer(auto_error=False)),
):
    row = owned(db, workspace_id, user, request_id, True)
    if not row.payload:
        raise HTTPException(410, "Request content was removed")
    request_scope(db, workspace_id, user, row.payload)
    fresh_consent(row, body.allow_external)
    changed = db.execute(
        update(AssistantRequest)
        .where(
            AssistantRequest.id == row.id,
            AssistantRequest.attempt == body.attempt,
            AssistantRequest.status == "queued",
        )
        .values(status="running", updated=now())
        .returning(AssistantRequest.id)
    ).scalar_one_or_none()
    if changed is None:
        raise HTTPException(409, "Generation already started; recover request status")
    db.commit()
    return StreamingResponse(
        generate(row.id, body.attempt, credentials.credentials),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
