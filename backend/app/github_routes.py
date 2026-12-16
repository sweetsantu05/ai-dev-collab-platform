"""Read-only GitHub browsing. Requests never accept a URL or a credential."""

import base64
import binascii
import hashlib
import hmac
import json
import os
import re
import time
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Annotated, Literal
from urllib.parse import quote
from uuid import uuid4

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import JSON, DateTime, ForeignKey, String, UniqueConstraint, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, Session, mapped_column
from starlette.concurrency import run_in_threadpool

from .auth import Membership, User, current_user, require_manager, require_member
from .db import Base, get_db
from .embeddings import configuration, embed_repository, vector_search
from .retrieval import eligible_path, index_snapshot, remove_snapshot

router = APIRouter(prefix="/workspaces/{workspace_id}/github", tags=["GitHub"])
SLUG = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}")
EXAMPLE = "example/compass"
MAX_RESPONSE = 2_000_000


class Connection(Base):
    __tablename__ = "github_connections"
    __table_args__ = (UniqueConstraint("workspace_id", "slug", "mode"),)
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    workspace_id: Mapped[str] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), index=True
    )
    slug: Mapped[str] = mapped_column(String(140))
    mode: Mapped[str] = mapped_column(String(10))
    snapshot: Mapped[dict] = mapped_column(JSON)
    synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class WebhookDelivery(Base):
    __tablename__ = "github_webhook_deliveries"
    __table_args__ = (
        UniqueConstraint("connection_id", "delivery_id"),
        UniqueConstraint("connection_id", "payload_hash"),
    )
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    connection_id: Mapped[str] = mapped_column(
        ForeignKey("github_connections.id", ondelete="CASCADE"), index=True
    )
    delivery_id: Mapped[str] = mapped_column(String(36))
    payload_hash: Mapped[str] = mapped_column(String(64))
    event: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )


class Connect(BaseModel):
    mode: Literal["fixture", "public", "configured"]
    slug: str = Field(max_length=140)

    @field_validator("slug")
    @classmethod
    def normalize(cls, value: str) -> str:
        if not SLUG.fullmatch(value) or value.split("/")[1] in {".", ".."}:
            raise ValueError("Enter owner/repository")
        return value.lower()


def github(slug: str, route: str, *, use_configured_token: bool = True, **params):
    # The destination and route are generated here, and redirects are disabled.
    # Bound decoded bytes too, since upstream error pages can be unexpectedly large.
    headers = {"Accept": "application/vnd.github+json"}
    allowed = {
        entry.strip().lower()
        for entry in os.getenv("GITHUB_ALLOWED_REPOSITORIES", "").split(",")
        if entry.strip()
    }
    token = os.getenv("GITHUB_INTEGRATION_TOKEN")
    if use_configured_token and token and slug.lower() in allowed:
        headers["Authorization"] = "Bearer " + token
    try:
        with httpx.stream(
            "GET",
            f"https://api.github.com/repos/{slug}{route}",
            params=params,
            timeout=8,
            headers=headers,
        ) as resp:
            if resp.status_code == 404:
                raise HTTPException(404, "Public repository or resource unavailable")
            if resp.status_code in {403, 429}:
                raise HTTPException(503, "GitHub access limited. Retry later.")
            resp.raise_for_status()
            data = bytearray()
            for chunk in resp.iter_bytes(32768):
                data.extend(chunk)
                if len(data) > MAX_RESPONSE:
                    raise HTTPException(502, "GitHub response exceeds browsing limit")
            return json.loads(data)
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(502, "GitHub request failed") from exc


def load_snapshot(mode: str, slug: str) -> dict:
    if mode == "fixture":
        if slug != EXAMPLE:
            raise HTTPException(422, f"The synthetic repository is {EXAMPLE}")
        return {
            "branch": "main",
            "description": "Synthetic project navigation library",
            "branches": ["main", "docs"],
            "commits": [{"sha": "a" * 40, "title": "Document route matching"}],
            "pulls": [{"number": 1, "title": "Add normalized routes", "state": "open"}],
        }
    if mode == "configured":
        allowed = {
            entry.strip().lower()
            for entry in os.getenv("GITHUB_ALLOWED_REPOSITORIES", "").split(",")
        }
        if not os.getenv("GITHUB_INTEGRATION_TOKEN") or slug.lower() not in allowed:
            raise HTTPException(
                503, "Configure an app token and explicit repository allowlist"
            )
    try:
        meta = github(slug, "")
        if meta["private"] and mode != "configured":
            raise HTTPException(403, "Public repository required")
        branches = github(slug, "/branches", per_page=25)
        commits = github(slug, "/commits", per_page=20) if branches else []
        pulls = github(slug, "/pulls", per_page=20, state="all")
        return {
            "branch": meta["default_branch"],
            "description": (meta.get("description") or "")[:512],
            "branches": [b["name"] for b in branches],
            "commits": [
                {"sha": c["sha"], "title": c["commit"]["message"].split("\n")[0][:200]}
                for c in commits
            ],
            "pulls": [{k: pr[k] for k in ("number", "title", "state")} for pr in pulls],
        }
    except (KeyError, TypeError, AttributeError) as exc:
        raise HTTPException(502, "Unexpected GitHub response format") from exc


def present(row: Connection):
    return {
        "id": row.id,
        "slug": row.slug,
        "mode": row.mode,
        "synced_at": row.synced_at,
        **row.snapshot,
    }


def connection(db: Session, workspace_id: str, cid: str, lock: bool = False):
    query = select(Connection).where(
        Connection.id == cid, Connection.workspace_id == workspace_id
    )
    row = db.scalar(query.with_for_update() if lock else query)
    if row is None:
        raise HTTPException(404, "Repository connection unavailable")
    return row


@router.get("")
def connections(
    workspace_id: str,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(current_user)],
    offset: Annotated[int, Query(ge=0)] = 0,
):
    require_member(workspace_id, db, user)
    rows = db.scalars(
        select(Connection)
        .where(Connection.workspace_id == workspace_id)
        .order_by(Connection.slug, Connection.id)
        .offset(offset)
        .limit(50)
    )
    return [present(row) for row in rows]


@router.post("", status_code=201)
def connect(
    workspace_id: str,
    body: Connect,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(current_user)],
):
    require_member(workspace_id, db, user, write=True)
    if body.mode == "configured":
        require_manager(workspace_id, db, user)
    row = Connection(
        workspace_id=workspace_id,
        slug=body.slug,
        mode=body.mode,
        snapshot=load_snapshot(body.mode, body.slug),
        synced_at=datetime.now(UTC),
    )
    db.add(row)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Repository already connected") from exc
    return present(row)


def notify_repository_managers(
    db: Session,
    row: Connection,
    actor_id: str | None,
    action: str,
    occurrence: str,
) -> None:
    from .collab import record_activity

    managers = db.scalars(
        select(Membership.user_id).where(
            Membership.workspace_id == row.workspace_id,
            Membership.role.in_(["owner", "admin"]),
        )
    )
    summary = (
        "Repository synchronized"
        if action == "synced"
        else "Repository has updates to synchronize"
    )
    record_activity(
        db,
        row.workspace_id,
        actor_id,
        f"repository.{action}",
        summary,
        managers,
        event_key=f"repository:{row.id}:{action}:{occurrence}",
    )


@router.post("/{cid}/sync")
def sync(
    workspace_id: str,
    cid: str,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(current_user)],
):
    require_member(workspace_id, db, user, write=True)
    row = connection(db, workspace_id, cid, lock=True)
    previous = row.snapshot
    row.snapshot = {
        **{k: v for k, v in previous.items() if k.startswith("indexed_")},
        **load_snapshot(row.mode, row.slug),
    }
    row.synced_at = datetime.now(UTC)
    if previous != row.snapshot:
        notify_repository_managers(
            db, row, user.id, "synced", str(int(row.synced_at.timestamp() * 1_000_000))
        )
    db.commit()
    return present(row)


@router.get("/{cid}/pulls/{number}")
def pull(
    workspace_id: str,
    cid: str,
    number: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(current_user)],
):
    require_member(workspace_id, db, user)
    row = connection(db, workspace_id, cid)
    if row.mode == "fixture" and number == 1:
        return {
            "title": "Add normalized routes",
            "files": [
                {
                    "path": "routes.py",
                    "patch": "+def normalize(path):\n+    return path.strip('/')",
                }
            ],
        }
    if row.mode == "fixture" or number <= 0:
        raise HTTPException(404, "Pull request unavailable")
    files = github(row.slug, f"/pulls/{number}/files", per_page=10)
    try:
        return {
            "title": f"Pull request #{number}",
            "files": [
                {"path": f["filename"], "patch": (f.get("patch") or "")[:4000]}
                for f in files
            ],
        }
    except (TypeError, KeyError) as exc:
        raise HTTPException(502, "Unexpected GitHub response format") from exc


class IndexInput(BaseModel):
    branch: str = Field(
        default="main",
        min_length=1,
        max_length=200,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9._/-]*$",
    )


def source_snapshot(
    row: Connection,
    branch: str,
    progress: Callable[[int, int], None] | None = None,
):
    require_index_eligibility(row)
    if row.mode == "fixture":
        if branch not in {"main", "docs"}:
            raise HTTPException(404, "Fixture branch unavailable")
        if progress:
            progress(2, 2)
        return "a" * 40, {
            "routes.py": "def normalize(path):\n    return path.strip('/')\n",
            "README.md": "# Compass\nRoute normalization removes surrounding slashes.",
            ".env": "SYNTHETIC_EXCLUDED=fixture",
        }
    deadline = time.monotonic() + 30
    configured = row.mode == "configured"
    try:
        commit = github(
            row.slug,
            "/commits/" + quote(branch, safe=""),
            use_configured_token=configured,
        )
        sha = commit["sha"]
        tree_sha = commit["commit"]["tree"]["sha"]
        if not re.fullmatch(r"[a-f0-9]{40,64}", sha) or not re.fullmatch(
            r"[a-f0-9]{40,64}", tree_sha
        ):
            raise ValueError("Invalid commit metadata")
        tree = github(
            row.slug,
            "/git/trees/" + tree_sha,
            use_configured_token=configured,
            recursive=1,
        )
        if tree.get("truncated") or len(tree["tree"]) > 2000:
            raise HTTPException(422, "Repository tree exceeds bounded indexing budget")
        entries = [
            entry
            for entry in tree["tree"]
            if entry["type"] == "blob"
            and eligible_path(entry["path"])
            and 0 < entry.get("size", 0) <= 64000
        ]
        if len(entries) > 25:
            raise HTTPException(
                422, "Indexing supports at most 25 eligible files per snapshot"
            )
        files = {}
        if progress:
            progress(0, len(entries))
        for index, entry in enumerate(entries, 1):
            if time.monotonic() > deadline:
                raise HTTPException(
                    503, "Indexing time budget exceeded; previous snapshot preserved"
                )
            if not re.fullmatch(r"[a-f0-9]{40,64}", entry["sha"]):
                raise ValueError("Invalid blob metadata")
            blob = github(
                row.slug, "/git/blobs/" + entry["sha"], use_configured_token=configured
            )
            if progress:
                progress(index, len(entries))
            if (
                blob.get("encoding") != "base64"
                or blob.get("size", 0) > 64000
                or len(blob["content"]) > 90000
            ):
                continue
            try:
                data = base64.b64decode(
                    blob["content"].replace("\n", ""), validate=True
                )
                if len(data) <= 64000:
                    files[entry["path"]] = data.decode("utf-8")
            except (UnicodeDecodeError, binascii.Error):
                continue
        return sha, files
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(502, "Unexpected repository source metadata") from exc


def require_index_eligibility(row: Connection) -> None:
    if row.mode == "configured":
        allowed = {
            entry.strip().casefold()
            for entry in os.getenv("GITHUB_ALLOWED_REPOSITORIES", "").split(",")
        }
        if not os.getenv("GITHUB_INTEGRATION_TOKEN") or row.slug not in allowed:
            raise HTTPException(
                403, "Repository is no longer authorized for configured indexing"
            )


def publish_index(
    db: Session, row: Connection, branch: str, commit: str, files: dict[str, str]
) -> None:
    if (
        row.snapshot.get("indexed_format") == 1
        and row.snapshot.get("indexed_commit") == commit
        and row.snapshot.get("indexed_branch") == branch
    ):
        return
    count = index_snapshot(db, row.workspace_id, row.id, branch, commit, files)
    row.snapshot = {
        **{
            key: value
            for key, value in row.snapshot.items()
            if not key.startswith("embedded_")
        },
        "indexed_commit": commit,
        "indexed_branch": branch,
        "indexed_chunks": count,
        "indexed_mode": "keyword",
        "indexed_format": 1,
    }


@router.post("/{cid}/index")
def index_repository(
    workspace_id: str,
    cid: str,
    body: IndexInput,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(current_user)],
):
    require_member(workspace_id, db, user, write=True)
    row = connection(db, workspace_id, cid, lock=True)
    from .repository_jobs import ACTIVE, IndexJob

    if db.scalar(
        select(IndexJob.id).where(
            IndexJob.repository_id == cid, IndexJob.status.in_(ACTIVE)
        )
    ):
        raise HTTPException(409, "A repository indexing job is already active")
    commit, files = source_snapshot(row, body.branch)
    try:
        publish_index(db, row, body.branch, commit, files)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    db.commit()
    return present(row)


@router.get("/integration-status")
def integration_status(
    workspace_id: str,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(current_user)],
):
    member = require_member(workspace_id, db, user)
    return {
        "configured_available": bool(
            os.getenv("GITHUB_INTEGRATION_TOKEN")
            and os.getenv("GITHUB_ALLOWED_REPOSITORIES")
        ),
        "can_connect_configured": member.role in {"owner", "admin"},
        "webhooks_configured": len(os.getenv("GITHUB_WEBHOOK_SECRET", "")) >= 32,
        "oauth_supported": False,
    }


@router.post("/webhooks/{cid}", status_code=202)
async def webhook(
    workspace_id: str,
    cid: str,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
):
    secret = os.getenv("GITHUB_WEBHOOK_SECRET", "")
    if len(secret) < 32:
        raise HTTPException(503, "Webhook verification is not configured")
    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > 1_000_000:
            raise HTTPException(413, "Webhook payload exceeds limit")
    return await run_in_threadpool(
        apply_webhook, workspace_id, cid, db, bytes(body), secret, dict(request.headers)
    )


def apply_webhook(workspace_id, cid, db, body, secret, headers):
    expected = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, headers.get("x-hub-signature-256", "")):
        raise HTTPException(401, "Invalid webhook signature")
    try:
        from uuid import UUID

        delivery = str(UUID(headers.get("x-github-delivery", "")))
        payload = json.loads(body)
        slug = payload["repository"]["full_name"].lower()
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise HTTPException(422, "Invalid webhook metadata") from exc
    row = connection(db, workspace_id, cid, lock=True)
    if row.mode == "fixture" or slug != row.slug:
        raise HTTPException(403, "Webhook repository does not match connection")
    event = headers.get("x-github-event", "")
    if event not in {"push", "pull_request", "repository", "ping"}:
        return {"ignored": True}
    digest = hashlib.sha256(body).hexdigest()
    prior = db.scalar(
        select(WebhookDelivery).where(
            WebhookDelivery.connection_id == row.id,
            (WebhookDelivery.delivery_id == delivery)
            | (WebhookDelivery.payload_hash == digest),
        )
    )
    if prior:
        if prior.delivery_id == delivery and prior.payload_hash != digest:
            raise HTTPException(409, "Delivery identifier reused for different content")
        return {"duplicate": True}
    db.add(
        WebhookDelivery(
            connection_id=row.id, delivery_id=delivery, payload_hash=digest, event=event
        )
    )
    if event != "ping" and not row.snapshot.get("sync_required"):
        row.snapshot = {**row.snapshot, "sync_required": True}
        notify_repository_managers(db, row, None, "sync_required", delivery)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        # Verify the unique-key diagnosis rather than hiding unrelated database errors.
        if db.scalar(
            select(WebhookDelivery.id).where(
                WebhookDelivery.connection_id == row.id,
                (WebhookDelivery.delivery_id == delivery)
                | (WebhookDelivery.payload_hash == digest),
            )
        ):
            return {"duplicate": True}
        raise
    return {"accepted": True, "sync_required": event != "ping"}


@router.get("/embedding-capabilities")
def embedding_capabilities(
    workspace_id: str,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(current_user)],
):
    require_member(workspace_id, db, user)
    provider, model = configuration()
    return {
        "provider": provider,
        "model": model,
        "dimensions": 64,
        "database_supported": db.get_bind().dialect.name == "postgresql",
    }


class EmbeddingInput(BaseModel):
    allow_external: bool = False


@router.post("/{cid}/embeddings")
def embed_sources(
    workspace_id: str,
    cid: str,
    body: EmbeddingInput,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(current_user)],
):
    require_member(workspace_id, db, user, write=True)
    row = connection(db, workspace_id, cid, lock=True)
    result = embed_repository(db, workspace_id, row.id, body.allow_external)
    row.snapshot = {
        **row.snapshot,
        "embedded_provider": result["provider"],
        "embedded_model": result["model"],
        "embedded_chunks": result["chunks"],
    }
    db.commit()
    return result


class VectorQuery(EmbeddingInput):
    query: str = Field(min_length=1, max_length=2000)


@router.post("/vector-search")
def search_vectors(
    workspace_id: str,
    body: VectorQuery,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(current_user)],
):
    require_member(workspace_id, db, user)
    return vector_search(db, workspace_id, body.query, body.allow_external)


@router.delete("/{cid}", status_code=204)
def disconnect(
    workspace_id: str,
    cid: str,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(current_user)],
):
    require_member(workspace_id, db, user, write=True)
    row = connection(db, workspace_id, cid, lock=True)
    remove_snapshot(db, workspace_id, row.id)
    db.delete(row)
    db.commit()
    return Response(status_code=204)


@router.get("/{cid}")
def repository_detail(
    workspace_id: str,
    cid: str,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(current_user)],
):
    require_member(workspace_id, db, user)
    return present(connection(db, workspace_id, cid))
