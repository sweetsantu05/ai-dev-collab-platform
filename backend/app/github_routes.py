"""Read-only GitHub browsing. Requests never accept a URL or a credential."""

import base64
import binascii
import hashlib
import hmac
import json
import math
import os
import re
import time
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Annotated, Literal
from urllib.parse import quote
from uuid import uuid4

import httpx
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Query,
    Request,
    Response,
)
from pydantic import BaseModel, Field, SecretStr, field_validator, model_validator
from sqlalchemy import (
    JSON,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    select,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, Session, mapped_column, relationship
from starlette.concurrency import run_in_threadpool

from .auth import Membership, User, current_user, require_manager, require_member
from .db import Base, get_db
from .embeddings import configuration, embed_repository, vector_search
from .github_credentials import GitHubCredential, decrypt_token, encrypt_token, keyring
from .retrieval import eligible_path, index_incremental, index_snapshot, remove_snapshot

router = APIRouter(prefix="/workspaces/{workspace_id}/github", tags=["GitHub"])
SLUG = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}")
EXAMPLE = "example/compass"
MAX_RESPONSE = 2_000_000
GITHUB_READ_BUDGET = 30
GITHUB_PAGE_LIMIT = 3
GITHUB_TRANSIENT_STATUSES = {408, 500, 502, 503, 504}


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
    credential: Mapped[GitHubCredential | None] = relationship(
        GitHubCredential,
        lazy="selectin",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class WebhookDelivery(Base):
    __tablename__ = "github_webhook_deliveries"
    __table_args__ = (
        UniqueConstraint("connection_id", "delivery_id"),
        UniqueConstraint("connection_id", "payload_hash"),
        Index("ix_github_webhook_dispatch", "status", "dispatch_after"),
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
    action: Mapped[str] = mapped_column(String(32), default="")
    status: Mapped[str] = mapped_column(String(16), default="queued")
    attempt: Mapped[int] = mapped_column(default=0)
    dispatch_after: Mapped[int] = mapped_column(default=lambda: int(time.time()))
    lease_until: Mapped[int | None]
    error: Mapped[str | None] = mapped_column(String(160))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )


class Connect(BaseModel):
    mode: Literal["fixture", "public", "configured", "credential"]
    slug: str = Field(max_length=140)
    access_token: SecretStr | None = None
    expires_at: int | None = None

    @field_validator("slug")
    @classmethod
    def normalize(cls, value: str) -> str:
        if not SLUG.fullmatch(value) or value.split("/")[1] in {".", ".."}:
            raise ValueError("Enter owner/repository")
        return value.lower()

    @model_validator(mode="after")
    def credential_fields(self):
        if self.mode == "credential":
            if not self.access_token or not 1 <= len(self.access_token.get_secret_value()) <= 512:
                raise ValueError("A bounded repository credential is required")
            if not self.expires_at or not int(time.time()) + 60 < self.expires_at <= int(time.time()) + 365 * 86400:
                raise ValueError("A future credential expiry within one year is required")
        elif self.access_token is not None or self.expires_at is not None:
            raise ValueError("Credentials are only accepted for credential connections")
        return self


class CredentialReplacement(BaseModel):
    access_token: SecretStr
    expires_at: int

    @model_validator(mode="after")
    def bounded(self):
        if not 1 <= len(self.access_token.get_secret_value()) <= 512:
            raise ValueError("A bounded repository credential is required")
        if not int(time.time()) + 60 < self.expires_at <= int(time.time()) + 365 * 86400:
            raise ValueError("A future credential expiry within one year is required")
        return self


class DiscoverInput(BaseModel):
    access_token: SecretStr = Field(min_length=1, max_length=512)
    page: int = Field(default=1, ge=1, le=100)
    query: str = Field(default="", max_length=100)


def configured_github_token(slug: str) -> str | None:
    allowed = {
        entry.strip().casefold()
        for entry in os.getenv("GITHUB_ALLOWED_REPOSITORIES", "").split(",")
    }
    return os.getenv("GITHUB_INTEGRATION_TOKEN") if slug.casefold() in allowed else None


def github(
    slug: str,
    route: str,
    *,
    use_configured_token: bool = False,
    auth_token: str | None = None,
    deadline: float | None = None,
    **params,
):
    # The destination and route are generated here, and redirects are disabled.
    # Bound decoded bytes too, since upstream error pages can be unexpectedly large.
    headers = {"Accept": "application/vnd.github+json"}
    if use_configured_token:
        token = configured_github_token(slug)
        if not token:
            raise HTTPException(
                403, "Repository is no longer authorized for configured reads"
            )
        headers["Authorization"] = "Bearer " + token
    elif auth_token:
        headers["Authorization"] = "Bearer " + auth_token
    deadline = (
        deadline if deadline is not None else time.monotonic() + GITHUB_READ_BUDGET
    )
    for attempt in range(2):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise HTTPException(503, "GitHub read time budget exceeded")
        try:
            with httpx.stream(
                "GET",
                f"https://api.github.com/repos/{slug}{route}",
                params=params,
                timeout=min(8, remaining),
                headers=headers,
                follow_redirects=False,
            ) as resp:
                if resp.status_code == 404:
                    raise HTTPException(
                        404, "Public repository or resource unavailable"
                    )
                if resp.status_code in {403, 429} or (
                    resp.status_code == 503 and "Retry-After" in resp.headers
                ):
                    raise HTTPException(
                        503,
                        "GitHub access limited. Retry later.",
                        headers={"Retry-After": str(github_retry_delay(resp.headers))},
                    )
                resp.raise_for_status()
                data = bytearray()
                for chunk in resp.iter_bytes(32768):
                    if time.monotonic() >= deadline:
                        raise HTTPException(503, "GitHub read time budget exceeded")
                    data.extend(chunk)
                    if len(data) > MAX_RESPONSE:
                        raise HTTPException(
                            502, "GitHub response exceeds browsing limit"
                        )
                return json.loads(data)
        except (httpx.HTTPError, ValueError) as exc:
            transient = isinstance(
                exc, (httpx.TimeoutException, httpx.NetworkError)
            ) or (
                isinstance(exc, httpx.HTTPStatusError)
                and exc.response.status_code in GITHUB_TRANSIENT_STATUSES
            )
            if attempt or not transient or deadline - time.monotonic() <= 0.25:
                raise HTTPException(502, "GitHub request failed") from exc
            time.sleep(0.25)
    raise RuntimeError("GitHub read attempts exhausted")


def github_retry_delay(headers: httpx.Headers) -> int:
    retry_after = headers.get("Retry-After", "")
    if re.fullmatch(r"[0-9]{1,10}", retry_after):
        return max(1, min(3600, int(retry_after)))
    reset = headers.get("X-RateLimit-Reset", "")
    if headers.get("X-RateLimit-Remaining") == "0" and re.fullmatch(
        r"[0-9]{1,10}", reset
    ):
        return max(1, min(3600, math.ceil(int(reset) - time.time())))
    return 60


def github_pages(
    slug: str,
    route: str,
    *,
    per_page: int,
    configured: bool,
    deadline: float,
    auth_token: str | None = None,
    **params,
) -> tuple[list[dict], bool]:
    items: list[dict] = []
    for page in range(1, GITHUB_PAGE_LIMIT + 1):
        batch = github(
            slug,
            route,
            per_page=per_page,
            page=page,
            deadline=deadline,
            use_configured_token=configured,
            auth_token=auth_token,
            **params,
        )
        if not isinstance(batch, list) or len(batch) > per_page:
            raise HTTPException(502, "Unexpected GitHub response format")
        items.extend(batch)
        if len(batch) < per_page:
            return items, False
    return items, True


def load_snapshot(mode: str, slug: str, *, auth_token: str | None = None) -> dict:
    if mode == "fixture":
        if slug != EXAMPLE:
            raise HTTPException(422, f"The synthetic repository is {EXAMPLE}")
        return {
            "branch": "main",
            "description": "Synthetic project navigation library",
            "visibility": "synthetic",
            "language": "Python",
            "branches": ["main", "docs"],
            "commits": [{"sha": "a" * 40, "title": "Document route matching"}],
            "pulls": [{"number": 1, "title": "Add normalized routes", "state": "open"}],
        }
    configured = mode == "configured"
    if mode == "credential" and not auth_token:
        raise HTTPException(503, "Repository credential is unavailable")
    if configured and not configured_github_token(slug):
        raise HTTPException(
            503, "Configure an app token and explicit repository allowlist"
        )
    deadline = time.monotonic() + GITHUB_READ_BUDGET
    try:
        meta = github(
            slug, "", deadline=deadline,
            use_configured_token=configured, auth_token=auth_token,
        )
        if meta["private"] and mode not in {"configured", "credential"}:
            raise HTTPException(403, "Public repository required")
        branches, branch_limit = github_pages(
            slug,
            "/branches",
            per_page=25,
            configured=configured,
            auth_token=auth_token,
            deadline=deadline,
        )
        commits, commit_limit = (
            github_pages(
                slug,
                "/commits",
                per_page=20,
                configured=configured,
                auth_token=auth_token,
                deadline=deadline,
            )
            if branches
            else ([], False)
        )
        pulls, pull_limit = github_pages(
            slug,
            "/pulls",
            per_page=20,
            configured=configured,
            auth_token=auth_token,
            deadline=deadline,
            state="all",
        )
        return {
            "branch": meta["default_branch"],
            "description": (meta.get("description") or "")[:512],
            "visibility": "private" if meta["private"] else "public",
            "language": str(meta.get("language") or "")[:60],
            "branches": [b["name"] for b in branches],
            "commits": [
                {"sha": c["sha"], "title": c["commit"]["message"].split("\n")[0][:200]}
                for c in commits
            ],
            "pulls": [{k: pr[k] for k in ("number", "title", "state")} for pr in pulls],
            "snapshot_limits": [
                label
                for label, reached in (
                    ("branches", branch_limit),
                    ("commits", commit_limit),
                    ("pull requests", pull_limit),
                )
                if reached
            ],
        }
    except (KeyError, TypeError, AttributeError) as exc:
        raise HTTPException(502, "Unexpected GitHub response format") from exc


def present(row: Connection):
    synced_at = row.synced_at
    if synced_at.tzinfo is None:
        synced_at = synced_at.replace(tzinfo=UTC)
    result = {
        "id": row.id,
        "slug": row.slug,
        "mode": row.mode,
        "synced_at": synced_at,
        **row.snapshot,
    }
    if row.mode == "credential":
        credential = row.credential
        result["credential_expires_at"] = credential.expires_at if credential else None
        if not credential:
            result["credential_status"] = "missing"
        elif credential.revoked:
            result["credential_status"] = "revoked"
        elif credential.expires_at <= int(time.time()):
            result["credential_status"] = "expired"
        else:
            try:
                available_keys = {key_id for key_id, _ in keyring()}
            except HTTPException:
                available_keys = set()
            result["credential_status"] = (
                "active" if credential.key_id in available_keys else "key_unavailable"
            )
    return result


def credential_token(row: Connection) -> str | None:
    if row.mode != "credential":
        return None
    if not row.credential:
        raise HTTPException(403, "Repository credential is unavailable")
    return decrypt_token(row.credential)


@router.post("/discover")
def discover(
    workspace_id: str,
    body: DiscoverInput,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(current_user)],
):
    require_manager(workspace_id, db, user)
    token = body.access_token.get_secret_value()
    try:
        with httpx.stream(
            "GET",
            "https://api.github.com/user/repos",
            params={"per_page": 25, "page": body.page, "sort": "updated"},
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": "Bearer " + token,
            },
            timeout=8,
            follow_redirects=False,
        ) as response:
            if response.status_code == 401:
                raise HTTPException(403, "GitHub credential is invalid or revoked")
            if response.status_code in {403, 429}:
                raise HTTPException(
                    503, "GitHub access limited. Retry later.",
                    headers={"Retry-After": str(github_retry_delay(response.headers))},
                )
            if response.status_code != 200:
                raise HTTPException(502, "GitHub repository discovery failed")
            data = bytearray()
            for chunk in response.iter_bytes(32768):
                data.extend(chunk)
                if len(data) > MAX_RESPONSE:
                    raise HTTPException(502, "GitHub discovery exceeds browsing limit")
            repositories = json.loads(data)
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(502, "GitHub repository discovery failed") from exc
    if not isinstance(repositories, list) or len(repositories) > 25:
        raise HTTPException(502, "Unexpected GitHub discovery response")
    query = body.query.strip().casefold()
    items = []
    for repo in repositories:
        if not isinstance(repo, dict):
            raise HTTPException(502, "Unexpected GitHub discovery response")
        slug = repo.get("full_name")
        if (
            not isinstance(slug, str)
            or not SLUG.fullmatch(slug)
            or slug.split("/", 1)[1] in {".", ".."}
        ):
            raise HTTPException(502, "Unexpected GitHub discovery response")
        permissions = repo.get("permissions")
        if isinstance(permissions, dict) and permissions.get("pull") is False:
            continue
        if query and query not in slug.casefold():
            continue
        owner, name = slug.split("/", 1)
        items.append(
            {
                "slug": slug.lower(),
                "owner": owner,
                "name": name,
                "description": str(repo.get("description") or "")[:512],
                "default_branch": str(repo.get("default_branch") or "")[:200],
                "private": repo.get("private") is True,
                "language": str(repo.get("language") or "")[:60],
            }
        )
    return {"items": items, "page": body.page, "has_more": len(repositories) == 25}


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
    if body.mode in {"configured", "credential"}:
        require_manager(workspace_id, db, user)
    token = None
    encrypted = None
    key_id = None
    if body.mode == "credential":
        token = body.access_token.get_secret_value() if body.access_token else None
        if token is None:
            raise HTTPException(422, "Repository credential is required")
        encrypted, key_id = encrypt_token(token)
    row = Connection(
        workspace_id=workspace_id,
        slug=body.slug,
        mode=body.mode,
        snapshot=load_snapshot(body.mode, body.slug, auth_token=token)
        if body.mode == "credential" else load_snapshot(body.mode, body.slug),
        synced_at=datetime.now(UTC),
    )
    db.add(row)
    if encrypted and key_id and body.expires_at:
        db.flush()
        db.add(
            GitHubCredential(
                connection_id=row.id,
                ciphertext=encrypted,
                key_id=key_id,
                expires_at=body.expires_at,
            )
        )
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
        **(
            load_snapshot(row.mode, row.slug, auth_token=credential_token(row))
            if row.mode == "credential" else load_snapshot(row.mode, row.slug)
        ),
    }
    row.synced_at = datetime.now(UTC)
    if previous != row.snapshot:
        notify_repository_managers(
            db, row, user.id, "synced", str(int(row.synced_at.timestamp() * 1_000_000))
        )
    db.commit()
    return present(row)


@router.put("/{cid}/credential")
def replace_credential(
    workspace_id: str,
    cid: str,
    body: CredentialReplacement,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(current_user)],
):
    require_manager(workspace_id, db, user)
    row = connection(db, workspace_id, cid, lock=True)
    if row.mode != "credential" or not row.credential:
        raise HTTPException(404, "Repository credential unavailable")
    token = body.access_token.get_secret_value()
    ciphertext, key_id = encrypt_token(token)
    snapshot = load_snapshot(row.mode, row.slug, auth_token=token)
    row.credential.ciphertext = ciphertext
    row.credential.key_id = key_id
    row.credential.expires_at = body.expires_at
    row.credential.revoked = False
    row.snapshot = {
        **{k: v for k, v in row.snapshot.items() if k.startswith("indexed_")},
        **snapshot,
    }
    row.synced_at = datetime.now(UTC)
    db.commit()
    return present(row)


@router.post("/{cid}/credential/revoke")
def revoke_credential(
    workspace_id: str,
    cid: str,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(current_user)],
):
    require_manager(workspace_id, db, user)
    row = connection(db, workspace_id, cid, lock=True)
    if row.mode != "credential" or not row.credential:
        raise HTTPException(404, "Repository credential unavailable")
    row.credential.revoked = True
    row.credential.ciphertext = ""
    row.credential.key_id = ""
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
    files, page_limit = github_pages(
        row.slug,
        f"/pulls/{number}/files",
        per_page=10,
        configured=row.mode == "configured",
        auth_token=credential_token(row),
        deadline=time.monotonic() + GITHUB_READ_BUDGET,
    )
    try:
        return {
            "title": f"Pull request #{number}",
            "page_limit": page_limit,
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


class SourceFiles(dict[str, str]):
    """Downloaded changes plus a bounded tree manifest for atomic publication."""

    def __init__(
        self,
        files: dict[str, str],
        manifest: dict[str, str],
        renames: dict[str, str],
        rebuild: bool = False,
    ):
        super().__init__(files)
        self.manifest = manifest
        self.renames = renames
        self.rebuild = rebuild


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
    deadline = time.monotonic() + GITHUB_READ_BUDGET
    configured = row.mode == "configured"
    token = credential_token(row)
    try:
        commit = github(
            row.slug,
            "/commits/" + quote(branch, safe=""),
            use_configured_token=configured,
            auth_token=token,
            deadline=deadline,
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
            auth_token=token,
            deadline=deadline,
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
        for entry in entries:
            if not re.fullmatch(r"[a-f0-9]{40,64}", entry["sha"]):
                raise ValueError("Invalid blob metadata")
        previous_snapshot = row.snapshot or {}
        prior = previous_snapshot.get("indexed_manifest")
        rebuild = (
            previous_snapshot.get("indexed_format") != 3
            or previous_snapshot.get("indexed_branch") != branch
            or not isinstance(prior, dict)
            or len(prior) > 25
            or any(
                not isinstance(path, str)
                or not eligible_path(path)
                or not isinstance(blob_sha, str)
                or not re.fullmatch(r"[a-f0-9]{40,64}", blob_sha)
                for path, blob_sha in prior.items()
            )
        )
        prior_manifest: dict[str, str] = (
            prior if not rebuild and isinstance(prior, dict) else {}
        )
        current = {entry["path"]: entry["sha"] for entry in entries}
        if len(current) != len(entries):
            raise ValueError("Duplicate repository paths")
        removed = {
            path: blob_sha
            for path, blob_sha in prior_manifest.items()
            if path not in current
        }
        renames: dict[str, str] = {}
        files: dict[str, str] = {}
        manifest: dict[str, str] = {}
        if progress:
            progress(0, len(entries))
        for index, entry in enumerate(entries, 1):
            if time.monotonic() > deadline:
                raise HTTPException(
                    503, "Indexing time budget exceeded; previous snapshot preserved"
                )
            path, blob_sha = entry["path"], entry["sha"]
            if prior_manifest.get(path) == blob_sha:
                manifest[path] = blob_sha
                if progress:
                    progress(index, len(entries))
                continue
            candidates = [
                old for old, old_sha in removed.items() if old_sha == blob_sha
            ]
            if len(candidates) == 1:
                renames[path] = candidates[0]
                del removed[candidates[0]]
                manifest[path] = blob_sha
                if progress:
                    progress(index, len(entries))
                continue
            blob = github(
                row.slug,
                "/git/blobs/" + blob_sha,
                use_configured_token=configured,
                auth_token=token,
                deadline=deadline,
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
                    files[path] = data.decode("utf-8")
                    manifest[path] = blob_sha
            except (UnicodeDecodeError, binascii.Error):
                continue
        return sha, SourceFiles(files, manifest, renames, rebuild)
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(502, "Unexpected repository source metadata") from exc


def require_index_eligibility(row: Connection) -> None:
    if row.mode == "configured" and not configured_github_token(row.slug):
        raise HTTPException(
            403, "Repository is no longer authorized for configured indexing"
        )
    credential_token(row)


def publish_index(
    db: Session, row: Connection, branch: str, commit: str, files: dict[str, str]
) -> None:
    if (
        row.snapshot.get("indexed_format") in {2, 3}
        and row.snapshot.get("indexed_commit") == commit
        and row.snapshot.get("indexed_branch") == branch
    ):
        return
    source_files = files if isinstance(files, SourceFiles) else None
    prior = row.snapshot.get("indexed_manifest")
    reuse_prior = (
        source_files is not None
        and not source_files.rebuild
        and row.snapshot.get("indexed_format") == 3
        and row.snapshot.get("indexed_branch") == branch
        and isinstance(prior, dict)
    )
    if reuse_prior and source_files is not None and isinstance(prior, dict):
        count = index_incremental(
            db,
            row.workspace_id,
            row.id,
            branch,
            commit,
            prior,
            source_files.manifest,
            source_files.renames,
            source_files,
        )
    else:
        count = index_snapshot(db, row.workspace_id, row.id, branch, commit, files)
    content_changed = not reuse_prior or bool(files) or (
        isinstance(prior, dict)
        and source_files is not None
        and bool(
            set(prior) - set(source_files.manifest) - set(source_files.renames.values())
        )
    )
    row.snapshot = {
        **{
            key: value
            for key, value in row.snapshot.items()
            if not content_changed or not key.startswith("embedded_")
        },
        "indexed_commit": commit,
        "indexed_branch": branch,
        "indexed_chunks": count,
        "indexed_mode": "keyword",
        "indexed_format": 3 if source_files is not None else 2,
        **({"indexed_manifest": source_files.manifest} if source_files is not None else {}),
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
    try:
        keyring()
        credential_available = True
    except HTTPException:
        credential_available = False
    from .github_oauth import configuration

    try:
        configuration()
        oauth_supported = True
    except HTTPException:
        oauth_supported = False
    return {
        "configured_available": bool(
            os.getenv("GITHUB_INTEGRATION_TOKEN")
            and os.getenv("GITHUB_ALLOWED_REPOSITORIES")
        ),
        "can_connect_configured": member.role in {"owner", "admin"},
        "credential_available": credential_available,
        "can_connect_credential": member.role in {"owner", "admin"},
        "webhooks_configured": len(os.getenv("GITHUB_WEBHOOK_SECRET", "")) >= 32,
        "oauth_supported": oauth_supported,
    }


@router.post("/webhooks/{cid}", status_code=202)
async def webhook(
    workspace_id: str,
    cid: str,
    request: Request,
    tasks: BackgroundTasks,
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
    result = await run_in_threadpool(
        apply_webhook, workspace_id, cid, db, bytes(body), secret, dict(request.headers)
    )
    if "delivery_job" in result:
        from .webhook_jobs import schedule

        tasks.add_task(schedule, result.pop("delivery_job"))
    return result


@router.get("/webhooks/deliveries")
def webhook_deliveries(
    workspace_id: str,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(current_user)],
):
    require_manager(workspace_id, db, user)
    rows = db.execute(
        select(WebhookDelivery, Connection.slug)
        .join(Connection, Connection.id == WebhookDelivery.connection_id)
        .where(Connection.workspace_id == workspace_id)
        .order_by(WebhookDelivery.created_at.desc(), WebhookDelivery.id.desc())
        .limit(50)
    )
    return [
        {
            "id": delivery.id,
            "repository": slug,
            "event": delivery.event,
            "action": delivery.action,
            "status": delivery.status,
            "attempt": delivery.attempt,
            "error": delivery.error,
            "received_at": delivery.created_at,
        }
        for delivery, slug in rows
    ]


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
    event = headers.get("x-github-event", "")
    if event not in {"push", "pull_request", "repository", "ping"}:
        return {"ignored": True}
    action = payload.get("action", "")
    if (
        not isinstance(slug, str)
        or not SLUG.fullmatch(slug)
        or (event == "push" and (
            not isinstance(payload.get("ref"), str)
            or not payload["ref"].startswith("refs/heads/")
            or len(payload["ref"]) <= len("refs/heads/")
        ))
        or (event == "pull_request" and (
            action not in {"opened", "reopened", "synchronize", "closed"}
            or not isinstance(payload.get("pull_request"), dict)
            or not isinstance(payload["pull_request"].get("number"), int)
        ))
        or (event == "repository" and action not in {"renamed", "deleted"})
    ):
        raise HTTPException(422, "Unsupported webhook event metadata")
    row = connection(db, workspace_id, cid, lock=True)
    expected_slug = slug
    if event == "repository" and action == "renamed":
        changes = payload.get("changes")
        if not isinstance(changes, dict):
            raise HTTPException(422, "Invalid repository rename metadata")
        repository_change = changes.get("repository")
        name_change = repository_change.get("name") if isinstance(repository_change, dict) else None
        old_name = name_change.get("from") if isinstance(name_change, dict) else None
        if not isinstance(old_name, str):
            raise HTTPException(422, "Invalid repository rename metadata")
        expected_slug = slug.split("/", 1)[0] + "/" + old_name.lower()
    if row.mode == "fixture" or expected_slug != row.slug:
        raise HTTPException(403, "Webhook repository does not match connection")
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
            connection_id=row.id, delivery_id=delivery, payload_hash=digest,
            event=event, action=action, status="queued", dispatch_after=int(time.time()) + 60,
        )
    )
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
    accepted = {"accepted": True, "sync_required": event != "ping"}
    accepted["delivery_job"] = db.scalar(
        select(WebhookDelivery.id).where(
            WebhookDelivery.connection_id == row.id,
            WebhookDelivery.delivery_id == delivery,
        )
    )
    return accepted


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
    if row.mode == "credential":
        require_manager(workspace_id, db, user)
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
