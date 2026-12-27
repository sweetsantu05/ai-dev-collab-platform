"""GitHub identity linking without retaining a user access token."""

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import time
from typing import Annotated
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import RedirectResponse
from sqlalchemy import BigInteger, ForeignKey, String, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, Session, mapped_column

from .auth import LoginSession, User, authenticated, current_user
from .db import Base, get_db, settings

router = APIRouter(prefix="/github/oauth", tags=["GitHub identity"])
DB = Annotated[Session, Depends(get_db)]
Actor = Annotated[User, Depends(current_user)]
COOKIE = "devcollab_github_oauth"
CALLBACK = "/api/v1/github/oauth/callback"
STATE_LIFETIME = 300
CLIENT_ID = re.compile(r"[A-Za-z0-9_.-]{1,100}")


class OAuthState(Base):
    __tablename__ = "github_oauth_states"
    state_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    cookie_hash: Mapped[str] = mapped_column(String(64))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    session_id: Mapped[str] = mapped_column(
        ForeignKey("login_sessions.id", ondelete="CASCADE")
    )
    verifier: Mapped[str] = mapped_column(String(128))
    expires: Mapped[int] = mapped_column(BigInteger)


class GitHubIdentity(Base):
    __tablename__ = "github_identities"
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    github_user_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    login: Mapped[str] = mapped_column(String(100))
    linked_at: Mapped[int] = mapped_column(BigInteger)


def configuration() -> tuple[str, str, str]:
    client_id = os.getenv("GITHUB_OAUTH_CLIENT_ID", "")
    client_secret = os.getenv("GITHUB_OAUTH_CLIENT_SECRET", "")
    redirect_uri = os.getenv("GITHUB_OAUTH_REDIRECT_URI", "")
    expected = settings().frontend_origin.rstrip("/") + CALLBACK
    if (
        not CLIENT_ID.fullmatch(client_id)
        or len(client_secret) < 16
        or redirect_uri != expected
    ):
        raise HTTPException(503, "GitHub identity linking is not configured")
    return client_id, client_secret, redirect_uri


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def read_json(response: httpx.Response, limit: int = 16_384) -> dict:
    if response.status_code != 200:
        raise HTTPException(502, "GitHub authorization failed")
    data = bytearray()
    for chunk in response.iter_bytes(4096):
        data.extend(chunk)
        if len(data) > limit:
            raise HTTPException(502, "GitHub authorization response exceeds limit")
    try:
        parsed = json.loads(data)
    except (ValueError, UnicodeDecodeError) as exc:
        raise HTTPException(502, "Invalid GitHub authorization response") from exc
    if not isinstance(parsed, dict):
        raise HTTPException(502, "Invalid GitHub authorization response")
    return parsed


def exchange_identity(code: str, verifier: str) -> tuple[int, str]:
    client_id, client_secret, redirect_uri = configuration()
    try:
        with httpx.stream(
            "POST",
            "https://github.com/login/oauth/access_token",
            data={
                "client_id": client_id,
                "client_secret": client_secret,
                "code": code,
                "redirect_uri": redirect_uri,
                "code_verifier": verifier,
            },
            headers={"Accept": "application/json"},
            timeout=8,
            follow_redirects=False,
        ) as response:
            token_data = read_json(response)
        token = token_data.get("access_token")
        # OAuth Apps can return previously granted scopes if an account authorized
        # them earlier. This identity-only flow never retains or accepts them.
        if (
            not isinstance(token, str)
            or not 1 <= len(token) <= 512
            or token_data.get("scope") != ""
            or token_data.get("token_type", "").lower() != "bearer"
        ):
            raise HTTPException(502, "GitHub identity authorization was not limited")
        with httpx.stream(
            "GET",
            "https://api.github.com/user",
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": "Bearer " + token,
            },
            timeout=8,
            follow_redirects=False,
        ) as response:
            identity = read_json(response)
    except httpx.HTTPError as exc:
        raise HTTPException(502, "GitHub identity authorization failed") from exc
    user_id = identity.get("id")
    login = identity.get("login")
    if (
        isinstance(user_id, bool)
        or not isinstance(user_id, int)
        or user_id <= 0
        or not isinstance(login, str)
        or not re.fullmatch(r"[A-Za-z0-9-]{1,100}", login)
    ):
        raise HTTPException(502, "Invalid GitHub identity response")
    return user_id, login


@router.get("/status")
def status(user: Actor, db: DB):
    row = db.get(GitHubIdentity, user.id)
    try:
        configuration()
        configured = True
    except HTTPException:
        configured = False
    return {
        "configured": configured,
        "linked": row is not None,
        "login": row.login if row else None,
        "github_user_id": row.github_user_id if row else None,
        "repository_access": False,
    }


@router.post("/start")
def start(request: Request, response: Response, user: Actor, db: DB):
    client_id, _, redirect_uri = configuration()
    authorization = request.headers.get("authorization", "")
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "Sign in required")
    session = authenticated(db, authorization.removeprefix("Bearer "))
    if session.user_id != user.id:
        raise HTTPException(401, "Invalid session")
    state = secrets.token_urlsafe(32)
    browser = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode()).digest()
    ).rstrip(b"=").decode()
    db.execute(delete(OAuthState).where(OAuthState.expires <= int(time.time())))
    db.add(
        OAuthState(
            state_hash=digest(state),
            cookie_hash=digest(browser),
            user_id=user.id,
            session_id=session.id,
            verifier=verifier,
            expires=int(time.time()) + STATE_LIFETIME,
        )
    )
    db.commit()
    response.set_cookie(
        COOKIE,
        browser,
        max_age=STATE_LIFETIME,
        httponly=True,
        secure=settings().frontend_origin.startswith("https://"),
        samesite="lax",
        path=CALLBACK,
    )
    return {
        "authorization_url": "https://github.com/login/oauth/authorize?"
        + urlencode(
            {
                "client_id": client_id,
                "redirect_uri": redirect_uri,
                "scope": "",
                "state": state,
                "code_challenge": challenge,
                "code_challenge_method": "S256",
            }
        )
    }


@router.get("/callback")
def callback(
    request: Request,
    db: DB,
    state: Annotated[str, Query(min_length=20, max_length=200)],
    code: Annotated[str | None, Query(max_length=512)] = None,
    error: Annotated[str | None, Query(max_length=100)] = None,
):
    browser = request.cookies.get(COOKIE, "")
    row = db.get(OAuthState, digest(state))
    if (
        not row
        or not browser
        or not hmac.compare_digest(row.cookie_hash, digest(browser))
        or row.expires <= int(time.time())
    ):
        raise HTTPException(400, "Invalid or expired GitHub authorization state")
    session = db.get(LoginSession, row.session_id)
    if not session or session.revoked or session.expires <= int(time.time()):
        raise HTTPException(401, "Original session is no longer active")
    owner = row.user_id
    verifier = row.verifier
    consumed = db.execute(
        delete(OAuthState)
        .where(OAuthState.state_hash == row.state_hash)
        .returning(OAuthState.state_hash)
    ).scalar_one_or_none()
    db.commit()
    if not consumed:
        raise HTTPException(400, "GitHub authorization state was already used")
    if error or not code:
        raise HTTPException(400, "GitHub authorization was declined or incomplete")
    github_user_id, login = exchange_identity(code, verifier)
    with db.begin():
        conflict = db.scalar(
            select(GitHubIdentity).where(
                GitHubIdentity.github_user_id == github_user_id,
                GitHubIdentity.user_id != owner,
            )
        )
        if conflict:
            raise HTTPException(409, "GitHub identity is already linked")
        linked = db.get(GitHubIdentity, owner)
        if linked:
            linked.github_user_id = github_user_id
            linked.login = login
            linked.linked_at = int(time.time())
        else:
            db.add(
                GitHubIdentity(
                    user_id=owner,
                    github_user_id=github_user_id,
                    login=login,
                    linked_at=int(time.time()),
                )
            )
        try:
            db.flush()
        except IntegrityError as exc:
            raise HTTPException(409, "GitHub identity is already linked") from exc
    result = RedirectResponse(
        settings().frontend_origin.rstrip("/") + "/repositories?github=connected",
        status_code=303,
    )
    result.delete_cookie(COOKIE, path=CALLBACK)
    return result


@router.delete("/status", status_code=204)
def unlink(user: Actor, db: DB):
    db.execute(delete(GitHubIdentity).where(GitHubIdentity.user_id == user.id))
    db.commit()
