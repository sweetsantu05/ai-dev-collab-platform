"""Read-only GitHub browsing. Requests never accept a URL or a credential."""

import re
from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import uuid4

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import JSON, DateTime, ForeignKey, String, UniqueConstraint, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, Session, mapped_column

from .auth import User, current_user, require_member
from .db import Base, get_db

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


class Connect(BaseModel):
    mode: Literal["fixture", "public"]
    slug: str = Field(max_length=140)

    @field_validator("slug")
    @classmethod
    def normalize(cls, value: str) -> str:
        if not SLUG.fullmatch(value) or value.split("/")[1] in {".", ".."}:
            raise ValueError("Enter owner/repository")
        return value.lower()


def github(slug: str, route: str, **params):
    # The destination and route are generated here, and redirects are disabled.
    # Bound decoded bytes too, since upstream error pages can be unexpectedly large.
    import json

    try:
        with httpx.stream(
            "GET",
            f"https://api.github.com/repos/{slug}{route}",
            params=params,
            timeout=8,
            headers={"Accept": "application/vnd.github+json"},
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
    try:
        meta = github(slug, "")
        if meta["private"]:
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


def connection(db: Session, workspace_id: str, cid: str):
    row = db.scalar(
        select(Connection).where(
            Connection.id == cid, Connection.workspace_id == workspace_id
        )
    )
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


@router.post("/{cid}/sync")
def sync(
    workspace_id: str,
    cid: str,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(current_user)],
):
    require_member(workspace_id, db, user, write=True)
    row = connection(db, workspace_id, cid)
    row.snapshot = load_snapshot(row.mode, row.slug)
    row.synced_at = datetime.now(UTC)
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


@router.delete("/{cid}", status_code=204)
def disconnect(
    workspace_id: str,
    cid: str,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(current_user)],
):
    require_member(workspace_id, db, user, write=True)
    db.delete(connection(db, workspace_id, cid))
    db.commit()
    return Response(status_code=204)
