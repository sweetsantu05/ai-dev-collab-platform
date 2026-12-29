"""Account sessions and workspace permissions."""

import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path
from typing import Literal, cast
from uuid import uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    String,
    delete,
    select,
    update,
)
from sqlalchemy.engine import CursorResult
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, Session, mapped_column

from .db import Base, get_db, jwt_key, settings
from .mail_models import MailOutbox  # noqa: F401 - register migration metadata

router = APIRouter()
hasher = PasswordHasher()
dummy_hash = hasher.hash(secrets.token_urlsafe(32))
bearer = HTTPBearer(auto_error=False)
Role = Literal["admin", "developer", "qa", "viewer"]
COOKIE = "devcollab_refresh"


def uid() -> str:
    return str(uuid4())


def now() -> int:
    return int(time.time())


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str]
    verified: Mapped[bool] = mapped_column(default=False)


class LoginSession(Base):
    __tablename__ = "login_sessions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    expires: Mapped[int]
    revoked: Mapped[bool] = mapped_column(default=False)


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("login_sessions.id"), index=True)
    used: Mapped[bool] = mapped_column(default=False)


class Challenge(Base):
    __tablename__ = "account_challenges"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    purpose: Mapped[str]
    expires: Mapped[int]


class Workspace(Base):
    __tablename__ = "workspaces"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(100))
    archived: Mapped[bool] = mapped_column(Boolean, default=False)


class Membership(Base):
    __tablename__ = "memberships"
    __table_args__ = (
        CheckConstraint("role in ('owner','admin','developer','qa','viewer')"),
    )
    workspace_id: Mapped[str] = mapped_column(
        ForeignKey("workspaces.id"), primary_key=True
    )
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    role: Mapped[str] = mapped_column(String(16))


class Invitation(Base):
    __tablename__ = "invitations"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), index=True)
    email: Mapped[str] = mapped_column(String(254), index=True)
    role: Mapped[str]
    expires: Mapped[int]


class RateBucket(Base):
    __tablename__ = "auth_rate_buckets"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    window: Mapped[int] = mapped_column(primary_key=True)
    attempts: Mapped[int]


def throttle(request: Request, db: Session, action: str, limit: int) -> None:
    """An atomic fixed-window counter shared by all API workers. Ignore forwarded IP headers."""
    from sqlalchemy.dialects.postgresql import insert as pg_insert
    from sqlalchemy.dialects.sqlite import insert as sqlite_insert

    bucket = now() // 300
    peer = request.client.host if request.client else "unknown"
    key = hmac.digest(jwt_key.encode(), (action + ":" + peer).encode(), "sha256").hex()
    insert = pg_insert if db.get_bind().dialect.name == "postgresql" else sqlite_insert
    db.execute(delete(RateBucket).where(RateBucket.window < bucket - 1))
    count = db.scalar(
        insert(RateBucket)
        .values(key=key, window=bucket, attempts=1)
        .on_conflict_do_update(
            index_elements=["key", "window"], set_={"attempts": RateBucket.attempts + 1}
        )
        .returning(RateBucket.attempts)
    )
    db.commit()
    if count is None:
        raise HTTPException(503, "Rate limiting temporarily unavailable")
    if count > limit:
        raise HTTPException(
            429, "Too many requests", headers={"Retry-After": str(300 - now() % 300)}
        )


class Login(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)


class Register(Login):
    password: str = Field(min_length=12, max_length=256)
    name: str = Field(min_length=1, max_length=100, pattern=r"\S")


class Name(BaseModel):
    name: str = Field(min_length=1, max_length=100, pattern=r"\S")


def profile(u):
    return {"id": u.id, "name": u.name, "email": u.email, "verified": u.verified}


def issue(db, user, session, response):
    raw = secrets.token_urlsafe(48)
    db.add(RefreshToken(token_hash=digest(raw), session_id=session.id))
    access = jwt.encode(
        {
            "sub": user.id,
            "sid": session.id,
            "iss": "devcollab",
            "aud": "devcollab-api",
            "iat": now(),
            "exp": now() + 900,
        },
        jwt_key,
        algorithm="HS256",
    )
    db.commit()
    response.set_cookie(
        COOKIE,
        raw,
        max_age=session.expires - now(),
        httponly=True,
        secure=settings().app_env in {"production", "portfolio"},
        samesite="strict",
        path="/api/v1/auth",
    )
    response.headers["Cache-Control"] = "no-store"
    return {"access_token": access, "token_type": "bearer", "user": profile(user)}


def new_session(db, user, response, lifetime=30 * 86400):
    session = LoginSession(user_id=user.id, expires=now() + lifetime)
    db.add(session)
    db.flush()
    return issue(db, user, session, response)


def authenticated(db, token):
    try:
        claims = jwt.decode(
            token,
            jwt_key,
            algorithms=["HS256"],
            issuer="devcollab",
            audience="devcollab-api",
            options={"require": ["sub", "sid", "iat", "exp"]},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid session") from None
    session = db.get(LoginSession, claims["sid"])
    if (
        not session
        or session.revoked
        or session.expires <= now()
        or session.user_id != claims["sub"]
    ):
        raise HTTPException(401, "Invalid session")
    return session


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if not credentials:
        raise HTTPException(401, "Sign in required")
    user = db.get(User, authenticated(db, credentials.credentials).user_id)
    if user is None:
        raise HTTPException(401, "Invalid session")
    return user


def require_member(
    workspace_id: str, db: Session, user: User, write: bool = False
) -> Membership:
    ws = db.get(Workspace, workspace_id)
    member = db.get(Membership, (workspace_id, user.id))
    if not ws or ws.archived or not member:
        raise HTTPException(404, "Workspace not found")
    if write and member.role == "viewer":
        raise HTTPException(403, "Write permission required")
    return member


def require_manager(workspace_id, db, user):
    member = require_member(workspace_id, db, user)
    if member.role not in {"owner", "admin"}:
        raise HTTPException(403, "Administrator permission required")
    return member


def csrf(request):
    if request.headers.get("x-requested-with") != "DevCollab":
        raise HTTPException(403, "Missing request header")
    origin = request.headers.get("origin")
    if origin is not None and origin != settings().frontend_origin:
        raise HTTPException(403, "Untrusted request origin")
    # Browser cookie mutations require an explicit trusted Origin in production.
    # Development HTTP clients remain usable without weakening cross-origin checks.
    if settings().app_env in {"production", "portfolio"} and origin is None:
        raise HTTPException(403, "Request origin required")


def send_challenge(db, user, purpose):
    directory = settings().mail_capture_dir
    if not directory and not settings().smtp_host:
        return
    token = secrets.token_urlsafe(32)
    db.execute(
        delete(Challenge).where(
            Challenge.user_id == user.id, Challenge.purpose == purpose
        )
    )
    db.add(
        Challenge(
            user_id=user.id,
            token_hash=digest(token),
            purpose=purpose,
            expires=now() + 1800,
        )
    )
    if not directory:
        from .mail_outbox import queue

        queue(db, user.email, purpose, token, f"challenge:{purpose}:{digest(token)}")
        return
    folder = Path(directory)
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    with os.fdopen(
        os.open(
            folder / (uid() + ".json"), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600
        ),
        "w",
    ) as stream:
        json.dump({"to": user.email, "purpose": purpose, "token": token}, stream)


@router.post("/auth/register", status_code=201)
def register(
    request: Request, data: Register, response: Response, db: Session = Depends(get_db)
):
    if settings().app_env == "portfolio":
        raise HTTPException(403, "Public registration is disabled for this portfolio demo")
    throttle(request, db, "register", 15)
    user = User(
        email=str(data.email).casefold(),
        name=data.name.strip(),
        password_hash=hasher.hash(data.password),
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Account could not be created") from None
    send_challenge(db, user, "verify")
    return new_session(db, user, response)


@router.post("/auth/login")
def login(
    request: Request, data: Login, response: Response, db: Session = Depends(get_db)
):
    if settings().app_env == "portfolio":
        raise HTTPException(403, "Use the read-only portfolio demo")
    throttle(request, db, "login", 20)
    user = db.scalar(select(User).where(User.email == str(data.email).casefold()))
    try:
        hasher.verify(user.password_hash if user else dummy_hash, data.password)
    except VerifyMismatchError:
        raise HTTPException(401, "Invalid email or password") from None
    if not user:
        raise HTTPException(401, "Invalid email or password")
    return new_session(db, user, response)


@router.post("/auth/portfolio-demo")
def portfolio_demo(request: Request, response: Response, db: Session = Depends(get_db)):
    if settings().app_env != "portfolio":
        raise HTTPException(404, "Not found")
    csrf(request)
    throttle(request, db, "portfolio-demo", 20)
    user = db.scalar(select(User).where(User.email == settings().portfolio_guest_email))
    if user is None or not user.verified:
        raise HTTPException(503, "Portfolio demo is not initialized")
    return new_session(db, user, response, lifetime=3600)


@router.post("/auth/refresh")
def refresh(request: Request, response: Response, db: Session = Depends(get_db)):
    csrf(request)
    key = digest(request.cookies.get(COOKIE, ""))
    token = db.get(RefreshToken, key)
    if not token:
        raise HTTPException(401, "Invalid session")
    session = db.scalar(
        select(LoginSession)
        .where(LoginSession.id == token.session_id)
        .with_for_update()
    )
    if session is None or session.revoked or session.expires <= now():
        raise HTTPException(401, "Invalid session")
    changed = db.execute(
        update(RefreshToken)
        .where(RefreshToken.token_hash == key, RefreshToken.used.is_(False))
        .values(used=True)
    )
    if cast(CursorResult, changed).rowcount != 1:
        session.revoked = True
        db.commit()
        raise HTTPException(401, "Invalid session")
    return issue(db, db.get(User, session.user_id), session, response)


@router.post("/auth/logout", status_code=204)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    csrf(request)
    token = db.get(RefreshToken, digest(request.cookies.get(COOKIE, "")))
    if token:
        db.execute(
            update(LoginSession)
            .where(LoginSession.id == token.session_id)
            .values(revoked=True)
        )
        db.commit()
    response.delete_cookie(COOKIE, path="/api/v1/auth")


@router.get("/auth/me")
def me(user: User = Depends(current_user)):
    return profile(user)


@router.patch("/auth/me")
def edit_me(
    data: Name, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    user.name = data.name.strip()
    db.commit()
    return profile(user)


class PasswordChange(BaseModel):
    old_password: str = Field(max_length=256)
    new_password: str = Field(min_length=12, max_length=256)


def replace_password(db, user, password):
    user.password_hash = hasher.hash(password)
    db.execute(
        update(LoginSession).where(LoginSession.user_id == user.id).values(revoked=True)
    )
    db.execute(
        delete(Challenge).where(
            Challenge.user_id == user.id, Challenge.purpose == "reset"
        )
    )


@router.post("/auth/password/change", status_code=204)
def change_password(
    data: PasswordChange,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    try:
        hasher.verify(user.password_hash, data.old_password)
    except VerifyMismatchError:
        raise HTTPException(400, "Current password incorrect") from None
    replace_password(db, user, data.new_password)
    db.commit()


class Email(BaseModel):
    email: EmailStr


class Token(BaseModel):
    token: str = Field(min_length=16, max_length=128)


class Reset(Token):
    password: str = Field(min_length=12, max_length=256)


@router.post("/auth/password/forgot", status_code=202)
def forgot(request: Request, data: Email, db: Session = Depends(get_db)):
    if settings().app_env == "portfolio":
        return {"message": "Email delivery is unavailable in this portfolio demo."}
    throttle(request, db, "forgot", 10)
    user = db.scalar(select(User).where(User.email == str(data.email).casefold()))
    if user:
        send_challenge(db, user, "reset")
        db.commit()
    return {"message": "If eligible, instructions will be delivered."}


def consume(db, token, purpose):
    user_id = db.scalar(
        delete(Challenge)
        .where(
            Challenge.token_hash == digest(token),
            Challenge.expires > now(),
            Challenge.purpose == purpose,
        )
        .returning(Challenge.user_id)
    )
    if not user_id:
        raise HTTPException(400, "Invalid or expired token")
    return db.get(User, user_id)


@router.post("/auth/password/reset", status_code=204)
def reset_password(data: Reset, db: Session = Depends(get_db)):
    if settings().app_env == "portfolio":
        raise HTTPException(403, "Email recovery is unavailable in this portfolio demo")
    replace_password(db, consume(db, data.token, "reset"), data.password)
    db.commit()


@router.post("/auth/verify", status_code=204)
def verify(data: Token, db: Session = Depends(get_db)):
    if settings().app_env == "portfolio":
        raise HTTPException(403, "Email verification is unavailable in this portfolio demo")
    consume(db, data.token, "verify").verified = True
    db.commit()


@router.get("/auth/sessions")
def sessions(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
):
    current = authenticated(db, credentials.credentials)
    return [
        {"id": s.id, "expires": s.expires, "current": s.id == current.id}
        for s in db.scalars(
            select(LoginSession).where(
                LoginSession.user_id == user.id,
                LoginSession.revoked.is_(False),
                LoginSession.expires > now(),
            )
        )
    ]


@router.delete("/auth/sessions/{session_id}", status_code=204)
def revoke(
    session_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    db.execute(
        update(LoginSession)
        .where(LoginSession.user_id == user.id, LoginSession.id == session_id)
        .values(revoked=True)
    )
    db.commit()


@router.get("/workspaces")
def list_spaces(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.execute(
        select(Workspace, Membership.role)
        .join(Membership)
        .where(Membership.user_id == user.id, Workspace.archived.is_(False))
        .order_by(Workspace.name, Workspace.id)
    )
    return [{"id": ws.id, "name": ws.name, "role": role} for ws, role in rows]


@router.post("/workspaces", status_code=201)
def create_space(
    data: Name, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    ws = Workspace(name=data.name.strip())
    db.add(ws)
    db.flush()
    db.add(Membership(workspace_id=ws.id, user_id=user.id, role="owner"))
    db.commit()
    return {"id": ws.id, "name": ws.name, "role": "owner"}


@router.patch("/workspaces/{workspace_id}")
def edit_space(
    workspace_id: str,
    data: Name,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    member = require_manager(workspace_id, db, user)
    ws = db.get(Workspace, workspace_id)
    if ws is None:
        raise HTTPException(404, "Workspace not found")
    ws.name = data.name.strip()
    db.commit()
    return {"id": ws.id, "name": ws.name, "role": member.role}


@router.delete("/workspaces/{workspace_id}", status_code=204)
def archive_space(
    workspace_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    if require_member(workspace_id, db, user).role != "owner":
        raise HTTPException(403, "Owner permission required")
    ws = db.get(Workspace, workspace_id)
    if ws is None:
        raise HTTPException(404, "Workspace not found")
    ws.archived = True
    db.commit()


@router.get("/workspaces/{workspace_id}/members")
def members(
    workspace_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    require_member(workspace_id, db, user)
    rows = db.execute(
        select(User, Membership.role)
        .join(Membership)
        .where(Membership.workspace_id == workspace_id)
        .order_by(User.name, User.id)
    )
    return [{**profile(person), "role": role} for person, role in rows]


class RoleChange(BaseModel):
    role: Role


class Invite(RoleChange):
    email: EmailStr


def record_admin_event(
    db: Session, workspace_id: str, actor: User, kind: str, summary: str
) -> None:
    from .collab import record_activity

    record_activity(db, workspace_id, actor.id, kind, summary)


@router.post("/workspaces/{workspace_id}/invitations", status_code=201)
def invite(
    workspace_id: str,
    data: Invite,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if settings().app_env == "portfolio":
        raise HTTPException(503, "Invitations are unavailable in this portfolio demo")
    db.scalar(
        select(Workspace.id).where(Workspace.id == workspace_id).with_for_update()
    )
    actor = require_manager(workspace_id, db, user)
    if data.role == "admin" and actor.role != "owner":
        raise HTTPException(403, "Owner permission required")
    email = str(data.email).casefold()
    existing = db.scalar(
        select(Invitation)
        .where(
            Invitation.workspace_id == workspace_id,
            Invitation.email == email,
            Invitation.expires > now(),
        )
        .order_by(Invitation.expires.desc(), Invitation.id)
    )
    if existing:
        if existing.role != data.role:
            raise HTTPException(
                409, "Cancel the pending invitation before changing its role"
            )
        return {"id": existing.id, "email": existing.email, "role": existing.role}
    inv = Invitation(
        workspace_id=workspace_id,
        email=email,
        role=data.role,
        expires=now() + 7 * 86400,
    )
    db.add(inv)
    if settings().smtp_host:
        db.flush()
        from .mail_outbox import queue

        queue(db, email, "invitation", inv.id, f"invitation:{inv.id}")
    record_admin_event(
        db, workspace_id, user, "invitation.created", "Created a workspace invitation"
    )
    db.commit()
    return {"id": inv.id, "email": inv.email, "role": inv.role}


@router.delete("/workspaces/{workspace_id}/invitations/{invite_id}", status_code=204)
def cancel_invite(
    workspace_id: str,
    invite_id: str,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_manager(workspace_id, db, user)
    cancelled = db.scalar(
        delete(Invitation)
        .where(Invitation.workspace_id == workspace_id, Invitation.id == invite_id)
        .returning(Invitation.id)
    )
    if cancelled:
        record_admin_event(
            db,
            workspace_id,
            user,
            "invitation.cancelled",
            "Cancelled a workspace invitation",
        )
    db.commit()


@router.get("/invitations")
def invitations(user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not user.verified:
        return []
    rows = db.execute(
        select(Invitation, Workspace.name)
        .join(Workspace)
        .where(
            Invitation.email == user.email,
            Invitation.expires > now(),
            Workspace.archived.is_(False),
        )
    )
    return [
        {"id": inv.id, "workspace_id": inv.workspace_id, "name": name, "role": inv.role}
        for inv, name in rows
    ]


@router.post("/invitations/{invite_id}/accept")
def accept(
    invite_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    # Never let a self-asserted email claim an invitation belonging to its mailbox owner.
    if not user.verified:
        raise HTTPException(403, "Verify your email before accepting an invitation")
    inv = db.scalar(
        select(Invitation)
        .where(
            Invitation.id == invite_id,
            Invitation.email == user.email,
            Invitation.expires > now(),
        )
        .with_for_update()
    )
    workspace = db.get(Workspace, inv.workspace_id) if inv else None
    if not inv or workspace is None or workspace.archived:
        raise HTTPException(404, "Invitation not found")
    member = db.get(Membership, (inv.workspace_id, user.id))
    if not member:
        db.add(
            Membership(workspace_id=inv.workspace_id, user_id=user.id, role=inv.role)
        )
    db.delete(inv)
    record_admin_event(
        db,
        inv.workspace_id,
        user,
        "invitation.accepted",
        "Accepted a workspace invitation",
    )
    db.commit()
    return {"workspace_id": inv.workspace_id}


def editable_member(workspace_id, target_id, db, user):
    # Serialize ownership changes on the workspace before reading roles.
    db.scalar(select(Workspace).where(Workspace.id == workspace_id).with_for_update())
    actor = require_manager(workspace_id, db, user)
    target = db.get(Membership, (workspace_id, target_id))
    if not target:
        raise HTTPException(404, "Member not found")
    if target.role == "owner" or (actor.role != "owner" and target.role == "admin"):
        raise HTTPException(403, "Protected role")
    return actor, target


@router.patch("/workspaces/{workspace_id}/members/{target_id}", status_code=204)
def assign_role(
    workspace_id: str,
    target_id: str,
    data: RoleChange,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    actor, target = editable_member(workspace_id, target_id, db, user)
    if data.role == "admin" and actor.role != "owner":
        raise HTTPException(403, "Owner permission required")
    if target.role != data.role:
        target.role = data.role
        if data.role == "viewer":
            from .collab_models import ChannelAccess

            db.execute(
                update(ChannelAccess)
                .where(
                    ChannelAccess.workspace_id == workspace_id,
                    ChannelAccess.user_id == target_id,
                    ChannelAccess.manager,
                )
                .values(manager=False)
            )
        record_admin_event(
            db,
            workspace_id,
            user,
            "membership.role_changed",
            f"Changed a workspace role to {data.role}",
        )
    db.commit()


@router.delete("/workspaces/{workspace_id}/members/{target_id}", status_code=204)
def remove_member(
    workspace_id: str,
    target_id: str,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    _, target = editable_member(workspace_id, target_id, db, user)
    db.delete(target)
    record_admin_event(
        db, workspace_id, user, "membership.removed", "Removed a workspace member"
    )
    db.commit()


@router.post("/workspaces/{workspace_id}/ownership/{target_id}", status_code=204)
def transfer_owner(
    workspace_id: str,
    target_id: str,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    actor, target = editable_member(workspace_id, target_id, db, user)
    if actor.role != "owner":
        raise HTTPException(403, "Owner permission required")
    actor.role = "admin"
    target.role = "owner"
    record_admin_event(
        db,
        workspace_id,
        user,
        "membership.ownership_transferred",
        "Transferred workspace ownership",
    )
    db.commit()
