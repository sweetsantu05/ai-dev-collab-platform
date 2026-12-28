"""Authenticated live change feed; SQL leases support multiple API workers."""

import asyncio
import json
import time

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy import delete, func, select
from starlette.concurrency import run_in_threadpool

from .auth import User, authenticated, require_member
from .channel_access import channel_for, visible_event
from .collab_models import Lease, Notice, TimelineEvent, uid
from .db import SessionLocal

router = APIRouter()


def snapshot(workspace_id, channel_id, token, lease_id, renew, typing):
    with SessionLocal() as db:
        session = authenticated(db, token)
        user = db.get(User, session.user_id)
        member = require_member(workspace_id, db, user)
        channel_for(db, workspace_id, channel_id, user.id)
        now = int(time.time())
        if renew or typing:
            lease = db.get(Lease, lease_id)
            if not lease:
                lease = Lease(
                    id=lease_id, user_id=user.id, channel_id=channel_id, typing_until=0
                )
                db.add(lease)
            lease.until = now + 45
            if typing and member.role != "viewer":
                lease.typing_until = now + 4
            db.execute(delete(Lease).where(Lease.until < now))
            db.commit()
        online = db.execute(
            select(User.name, User.id, func.max(Lease.typing_until))
            .join(Lease, User.id == Lease.user_id)
            .where(Lease.channel_id == channel_id, Lease.until >= now)
            .group_by(User.id, User.name)
            .order_by(User.id)
            .limit(100)
        ).all()
        return {
            "type": "state",
            "revision": db.scalar(
                select(func.max(TimelineEvent.id)).where(
                    TimelineEvent.workspace_id == workspace_id, visible_event(user.id)
                )
            )
            or 0,
            "online": [name for name, _, _ in online],
            "typing": [
                name for name, id_, until in online if until > now and id_ != user.id
            ],
        }


def release(lease_id):
    with SessionLocal.begin() as db:
        db.execute(delete(Lease).where(Lease.id == lease_id))


def notice_snapshot(workspace_id: str, token: str) -> dict:
    """Only reveal a recipient's currently visible notice revision and count."""
    with SessionLocal() as db:
        session = authenticated(db, token)
        user = db.get(User, session.user_id)
        if user is None:
            raise HTTPException(403, "Session unavailable")
        require_member(workspace_id, db, user)
        revision, total, unread = db.execute(
            select(
                func.max(Notice.id),
                func.count(Notice.id),
                func.count(Notice.id).filter(Notice.seen.is_(False)),
            )
            .join(TimelineEvent, Notice.event_id == TimelineEvent.id)
            .where(
                TimelineEvent.workspace_id == workspace_id,
                Notice.user_id == user.id,
                visible_event(user.id),
            )
        ).one()
        return {"type": "notices", "revision": revision or 0,
                "total": total, "unread": unread}


async def frame(ws: WebSocket, limit: int) -> dict:
    text = await ws.receive_text()
    if len(text.encode()) > limit:
        raise ValueError("Frame too large")
    data = json.loads(text)
    if not isinstance(data, dict):
        raise TypeError("Invalid object")
    return data


@router.websocket("/notifications/live")
async def live_notices(ws: WebSocket, workspace_id: str):
    await ws.accept()
    try:
        auth = await asyncio.wait_for(frame(ws, 6000), 5)
        if set(auth) != {"token"} or not isinstance(auth["token"], str):
            raise ValueError("Missing bearer")
        previous = None
        last_heartbeat = time.monotonic()
        window_start, frames = last_heartbeat, 0
        kind = "heartbeat"
        while time.monotonic() - last_heartbeat < 45:
            state = await run_in_threadpool(notice_snapshot, workspace_id, auth["token"])
            if previous != state or kind == "heartbeat":
                await ws.send_json(state)
                previous = state
            try:
                incoming = await asyncio.wait_for(frame(ws, 80), 5)
            except TimeoutError:
                kind = "poll"
                continue
            now = time.monotonic()
            if now - window_start >= 10:
                frames, window_start = 0, now
            frames += 1
            if frames > 12 or incoming != {"type": "heartbeat"}:
                raise ValueError("Unexpected control frame")
            kind = "heartbeat"
            last_heartbeat = now
        await ws.close(code=1001)
    except (HTTPException, ValueError, TypeError, TimeoutError, KeyError):
        await ws.close(code=1008)
    except WebSocketDisconnect:
        pass


@router.websocket("/channels/{channel_id}/live")
async def live(ws: WebSocket, workspace_id: str, channel_id: str):
    await ws.accept()
    lease_id = uid()
    connected = False
    try:
        auth = await asyncio.wait_for(frame(ws, 6000), 5)
        if set(auth) != {"token"} or not isinstance(auth["token"], str):
            raise ValueError("Missing bearer")
        previous = None
        last_heartbeat = time.monotonic()
        window_start, frames = last_heartbeat, 0
        kind = "heartbeat"
        while time.monotonic() - last_heartbeat < 45:
            state = await run_in_threadpool(
                snapshot,
                workspace_id,
                channel_id,
                auth["token"],
                lease_id,
                kind == "heartbeat",
                kind == "typing",
            )
            connected = True
            if previous != state or kind == "heartbeat":
                await ws.send_json(state)
                previous = state
            try:
                incoming = await asyncio.wait_for(frame(ws, 80), 2)
            except TimeoutError:
                kind = "poll"
                continue
            now = time.monotonic()
            if now - window_start >= 10:
                frames, window_start = 0, now
            frames += 1
            incoming_kind = incoming.get("type")
            if (
                frames > 12
                or set(incoming) != {"type"}
                or not isinstance(incoming_kind, str)
                or incoming_kind not in ("heartbeat", "typing")
            ):
                raise ValueError("Unexpected control frame")
            kind = incoming_kind
            if kind == "heartbeat":
                last_heartbeat = now
        await ws.close(code=1001)
    except (HTTPException, ValueError, TypeError, TimeoutError, KeyError):
        await ws.close(code=1008)
    except WebSocketDisconnect:
        pass
    finally:
        if connected:
            await run_in_threadpool(release, lease_id)
