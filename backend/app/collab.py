"""Workspace discussion and inbox API. Domain writes and notices share one transaction."""

from collections.abc import Callable, Iterable
from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import Select, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .auth import Membership, User, current_user, require_member
from .channel_access import channel_for, visible_channel, visible_event
from .collab_models import (
    Channel,
    ChannelAccess,
    ChannelRead,
    Message,
    Notice,
    Preference,
    TimelineEvent,
)
from .collab_socket import router as live_router
from .db import get_db
from .work_models import Issue, Project, Sprint

router = APIRouter(prefix="/workspaces/{workspace_id}", tags=["collaboration"])
DB = Annotated[Session, Depends(get_db)]
Viewer = Annotated[User, Depends(current_user)]


class Input(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class ChannelInput(Input):
    name: str = Field(min_length=1, max_length=60)
    project_id: str | None = Field(None, max_length=36)
    private: bool = False


class ReadMessages(Input):
    message_id: int = Field(ge=0, le=9223372036854775807)


class EditMessage(Input):
    body: str = Field(min_length=1, max_length=4000)


class NewMessage(EditMessage):
    client_id: UUID
    mention_ids: list[str] = Field(default_factory=list, max_length=10)


class Preferences(Input):
    enabled: bool


def eligible_channel_managers():
    return (
        select(ChannelAccess.user_id)
        .join(
            Membership,
            (Membership.user_id == ChannelAccess.user_id)
            & (Membership.workspace_id == ChannelAccess.workspace_id),
        )
        .where(
            ChannelAccess.channel_id == Channel.id,
            ChannelAccess.workspace_id == Channel.workspace_id,
            Membership.role != "viewer",
            ChannelAccess.manager | Membership.role.in_(["owner", "admin"]),
        )
        .correlate(Channel)
    )


def record_activity(
    db: Session,
    workspace_id: str,
    actor_id: str | None,
    kind: str,
    summary: str,
    recipient_ids: Iterable[str] = (),
    event_key: str | None = None,
    channel_id: str | None = None,
) -> None:
    event = TimelineEvent(
        workspace_id=workspace_id,
        actor_id=actor_id,
        kind=kind,
        channel_id=channel_id,
        summary=summary[:256],
        event_key=event_key,
    )
    if event_key:
        try:
            with db.begin_nested():
                db.add(event)
                db.flush()
        except IntegrityError:
            if db.scalar(
                select(TimelineEvent.id).where(
                    TimelineEvent.workspace_id == workspace_id,
                    TimelineEvent.event_key == event_key,
                )
            ):
                return
            raise
    else:
        db.add(event)
        db.flush()
    targets = set(recipient_ids) - {actor_id}
    if targets:
        muted = select(Preference.user_id).where(
            Preference.workspace_id == workspace_id, Preference.enabled.is_(False)
        )
        authorized = select(Membership.user_id).where(
            Membership.workspace_id == workspace_id,
            Membership.user_id.in_(targets),
            Membership.user_id.not_in(muted),
        )
        if channel_id:
            channel = db.get(Channel, channel_id)
            if channel and channel.private:
                authorized = authorized.where(
                    Membership.user_id.in_(
                        select(ChannelAccess.user_id).where(
                            ChannelAccess.channel_id == channel_id
                        )
                    )
                )
        db.add_all(
            Notice(event_id=event.id, user_id=target)
            for target in db.scalars(authorized)
        )


def message_view(msg: Message, author: str, user: User, role: str) -> dict:
    return {
        "id": msg.id,
        "author": author,
        "body": msg.body,
        "created_at": msg.created_at.replace(tzinfo=UTC),
        "edited": msg.edited,
        "can_edit": msg.author_id == user.id and role != "viewer",
        "can_delete": role != "viewer"
        and (msg.author_id == user.id or role in {"owner", "admin"}),
    }


@router.get("/channels")
def channels(workspace_id: str, db: DB, user: Viewer):
    member = require_member(workspace_id, db, user)
    cursor = (
        select(ChannelRead.message_id)
        .where(ChannelRead.channel_id == Channel.id, ChannelRead.user_id == user.id)
        .correlate(Channel)
        .scalar_subquery()
    )
    unread = (
        select(func.count(Message.id))
        .where(
            Message.channel_id == Channel.id,
            Message.author_id != user.id,
            Message.id > func.coalesce(cursor, 0),
        )
        .correlate(Channel)
        .scalar_subquery()
    )
    return [
        {
            "unread": count,
            "id": c.id,
            "name": c.name,
            "project_id": c.project_id,
            "private": c.private,
            "can_manage": c.private and can_manage,
            "can_recover": c.private and member.role != "viewer" and not has_manager,
        }
        for c, count, can_manage, has_manager in db.execute(
            select(
                Channel,
                unread,
                eligible_channel_managers()
                .where(ChannelAccess.user_id == user.id)
                .exists(),
                eligible_channel_managers().exists(),
            )
            .where(Channel.workspace_id == workspace_id, visible_channel(user.id))
            .order_by(Channel.name)
        )
    ]


@router.post("/channels", status_code=201)
def create_channel(workspace_id: str, data: ChannelInput, db: DB, user: Viewer):
    require_member(workspace_id, db, user, write=True)
    if data.project_id and not db.scalar(
        select(Project.id).where(
            Project.id == data.project_id, Project.workspace_id == workspace_id
        )
    ):
        raise HTTPException(404, "Project not found")
    channel = Channel(
        name=data.name,
        workspace_id=workspace_id,
        project_id=data.project_id,
        private=data.private,
        creator_id=user.id,
    )
    db.add(channel)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Channel name is already in use") from None
    if channel.private:
        db.add(
            ChannelAccess(
                channel_id=channel.id,
                workspace_id=workspace_id,
                user_id=user.id,
                manager=True,
            )
        )
        db.flush()
    record_activity(
        db,
        workspace_id,
        user.id,
        "channel.created",
        f"Created #{channel.name}",
        channel_id=channel.id,
    )
    db.commit()
    return {
        "id": channel.id,
        "name": channel.name,
        "project_id": channel.project_id,
        "private": channel.private,
    }


@router.get("/channels/{channel_id}/messages")
def history(
    workspace_id: str,
    channel_id: str,
    db: DB,
    user: Viewer,
    before: int | None = None,
    limit: int = Query(50, ge=1, le=100),
):
    member = require_member(workspace_id, db, user)
    channel_for(db, workspace_id, channel_id, user.id)
    query = (
        select(Message, User.name)
        .join(User, User.id == Message.author_id)
        .where(Message.channel_id == channel_id)
    )
    if before is not None:
        query = query.where(Message.id < before)
    return [
        message_view(msg, name, user, member.role)
        for msg, name in reversed(
            db.execute(query.order_by(Message.id.desc()).limit(limit)).all()
        )
    ]


@router.post("/channels/{channel_id}/messages", status_code=201)
def send(workspace_id: str, channel_id: str, data: NewMessage, db: DB, user: Viewer):
    member = require_member(workspace_id, db, user, write=True)
    channel = channel_for(db, workspace_id, channel_id, user.id, lock=True, write=True)
    prior = select(Message).where(
        Message.channel_id == channel_id,
        Message.author_id == user.id,
        Message.client_id == str(data.client_id),
    )
    existing = db.scalar(prior)
    if existing:
        return message_view(existing, user.name, user, member.role)
    since = datetime.now(UTC) - timedelta(minutes=1)
    count = db.scalar(
        select(func.count(Message.id)).where(
            Message.author_id == user.id, Message.created_at >= since
        )
    )
    if count is None:
        raise HTTPException(503, "Message limiting temporarily unavailable")
    if count >= 30:
        raise HTTPException(429, "Message limit reached. Try again in one minute.")
    msg = Message(
        channel_id=channel_id,
        author_id=user.id,
        body=data.body,
        client_id=str(data.client_id),
    )
    db.add(msg)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(prior)
        if existing:
            return message_view(existing, user.name, user, member.role)
        raise
    record_activity(
        db,
        workspace_id,
        user.id,
        "message.created",
        f"Posted in #{channel.name}",
        data.mention_ids,
        channel_id=channel_id,
    )
    db.commit()
    return message_view(msg, user.name, user, member.role)


def editable(workspace_id, channel_id, message_id, db, user, delete=False):
    member = require_member(workspace_id, db, user, write=True)
    channel_for(db, workspace_id, channel_id, user.id, lock=True, write=True)
    msg = db.get(Message, message_id)
    if not msg or msg.channel_id != channel_id:
        raise HTTPException(404, "Message not found")
    if msg.author_id != user.id and not (delete and member.role in {"owner", "admin"}):
        raise HTTPException(403, "You cannot change this message")
    return msg


@router.patch("/channels/{channel_id}/messages/{message_id}")
def edit(
    workspace_id: str,
    channel_id: str,
    message_id: int,
    data: EditMessage,
    db: DB,
    user: Viewer,
):
    msg = editable(workspace_id, channel_id, message_id, db, user)
    msg.body, msg.edited = data.body, True
    record_activity(
        db,
        workspace_id,
        user.id,
        "message.updated",
        "Edited a discussion message",
        channel_id=channel_id,
    )
    db.commit()
    return {"id": msg.id}


@router.delete("/channels/{channel_id}/messages/{message_id}", status_code=204)
def remove(workspace_id: str, channel_id: str, message_id: int, db: DB, user: Viewer):
    db.delete(editable(workspace_id, channel_id, message_id, db, user, delete=True))
    record_activity(
        db,
        workspace_id,
        user.id,
        "message.deleted",
        "Removed a discussion message",
        channel_id=channel_id,
    )
    db.commit()


@router.get("/activity")
def activity(workspace_id: str, db: DB, user: Viewer, before: int | None = None):
    require_member(workspace_id, db, user)
    query = select(TimelineEvent).where(
        TimelineEvent.workspace_id == workspace_id,
        visible_event(user.id),
        ~TimelineEvent.kind.startswith("membership.", autoescape=True),
        ~TimelineEvent.kind.startswith("invitation.", autoescape=True),
    )
    if before is not None:
        query = query.where(TimelineEvent.id < before)
    return [
        {
            "id": e.id,
            "kind": e.kind,
            "summary": e.summary,
            "created_at": e.created_at.replace(tzinfo=UTC),
        }
        for e in db.scalars(query.order_by(TimelineEvent.id.desc()).limit(50))
    ]


def inbox(workspace_id, user):
    return (
        select(Notice.id)
        .join(TimelineEvent)
        .where(
            TimelineEvent.workspace_id == workspace_id,
            Notice.user_id == user.id,
            visible_event(user.id),
        )
    )


def work_notice_destinations(
    db: Session, workspace_id: str, events: list[TimelineEvent]
) -> dict[int, str]:
    targets: dict[str, dict[int, str]] = {"issue": {}, "sprint": {}, "repository": {}}
    for event in events:
        family, _, action = event.kind.partition(".")
        parts = (event.event_key or "").split(":")
        if (
            family in targets
            and len(parts) == 4
            and parts[0] == family
            and parts[2] == action
        ):
            targets[family][event.id] = parts[1]
    urls: dict[int, str] = {}
    for family, model in (("issue", Issue), ("sprint", Sprint)):
        ids = targets[family]
        if not ids:
            continue
        query = (
            select(model.id, Project.id)
            .join(Project)
            .where(
                Project.workspace_id == workspace_id, model.id.in_(set(ids.values()))
            )
        )
        if model is Issue:
            query = query.where(~Issue.archived)
        projects = dict(db.execute(query).tuples().all())
        for event_id, resource_id in ids.items():
            if project_id := projects.get(resource_id):
                tab = (
                    f"Issues&issue={resource_id}"
                    if family == "issue"
                    else f"Sprints&sprint={resource_id}"
                )
                urls[event_id] = f"/projects/{project_id}?tab={tab}"
    ids = targets["repository"]
    if ids:
        from .github_routes import Connection

        authorized = set(
            db.scalars(
                select(Connection.id).where(
                    Connection.workspace_id == workspace_id,
                    Connection.id.in_(set(ids.values())),
                )
            )
        )
        urls.update(
            (event_id, f"/repositories?repository={resource_id}")
            for event_id, resource_id in ids.items()
            if resource_id in authorized
        )
    return urls


@router.get("/notifications")
def notices(workspace_id: str, db: DB, user: Viewer, before: int | None = None):
    require_member(workspace_id, db, user)
    scoped = inbox(workspace_id, user)
    query = (
        select(Notice, TimelineEvent).join(TimelineEvent).where(Notice.id.in_(scoped))
    )
    if before is not None:
        query = query.where(Notice.id < before)
    page = db.execute(query.order_by(Notice.id.desc()).limit(51)).all()
    rows = page[:50]
    destinations = work_notice_destinations(
        db, workspace_id, [event for _, event in rows]
    )
    review_by_event: dict[int, str] = {}
    for _, event in rows:
        if event.kind not in {"review.completed", "review.failed"}:
            continue
        parts = (event.event_key or "").split(":")
        if (
            len(parts) == 3
            and parts[0] == "review"
            and event.kind == f"review.{parts[2]}"
        ):
            review_by_event[event.id] = parts[1]
    visible_reviews: set[str] = set()
    if review_by_event:
        from .intel_models import Review

        visible_reviews = set(
            db.scalars(
                select(Review.id).where(
                    Review.id.in_(set(review_by_event.values())),
                    Review.workspace_id == workspace_id,
                    Review.user_id == user.id,
                )
            )
        )
    pref = db.get(Preference, (workspace_id, user.id))
    return {
        "enabled": pref.enabled if pref else True,
        "next_before": rows[-1][0].id if len(page) > 50 else None,
        "unread": db.scalar(
            select(func.count()).select_from(
                scoped.where(Notice.seen.is_(False)).subquery()
            )
        ),
        "items": [
            {
                "id": n.id,
                "seen": n.seen,
                "kind": e.kind,
                "summary": e.summary,
                "destination": destinations.get(e.id),
                "channel_id": e.channel_id if e.kind.startswith("message.") else None,
                "review_id": review_by_event[e.id]
                if review_by_event.get(e.id) in visible_reviews
                else None,
            }
            for n, e in rows
        ],
    }


@router.post("/notifications/read")
def mark_seen(workspace_id: str, db: DB, user: Viewer, notice_id: int | None = None):
    require_member(workspace_id, db, user)
    query = inbox(workspace_id, user)
    if notice_id is not None:
        query = query.where(Notice.id == notice_id)
    db.execute(update(Notice).where(Notice.id.in_(query)).values(seen=True))
    db.commit()
    return {"ok": True}


@router.put("/notifications/preferences")
def preferences(workspace_id: str, data: Preferences, db: DB, user: Viewer):
    require_member(workspace_id, db, user)
    db.merge(
        Preference(workspace_id=workspace_id, user_id=user.id, enabled=data.enabled)
    )
    db.commit()
    return data


@router.get("/search")
def search(
    workspace_id: str,
    db: DB,
    user: Viewer,
    q: str = Query(min_length=2, max_length=100),
):
    require_member(workspace_id, db, user)
    from .github_routes import Connection
    from .intel_models import Conversation, Knowledge, Review

    queries: dict[str, tuple[Select, Callable[[str, str], str]]] = {
        "projects": (
            select(Project.id, Project.name, Project.id).where(
                Project.workspace_id == workspace_id,
                Project.name.icontains(q, autoescape=True),
            ),
            lambda id_, parent: f"/projects/{id_}",
        ),
        "issues": (
            select(Issue.id, Issue.title, Issue.project_id)
            .join(Project)
            .where(
                Project.workspace_id == workspace_id,
                Issue.archived.is_(False),
                Issue.title.icontains(q, autoescape=True)
                | Issue.identifier.icontains(q, autoescape=True),
            ),
            lambda id_, parent: f"/projects/{parent}?issue={id_}",
        ),
        "members": (
            select(User.id, User.name, User.id)
            .join(Membership)
            .where(
                Membership.workspace_id == workspace_id,
                User.name.icontains(q, autoescape=True),
            ),
            lambda id_, parent: "/team",
        ),
        "messages": (
            select(Message.id, Message.body, Message.channel_id)
            .join(Channel)
            .where(
                Channel.workspace_id == workspace_id,
                visible_channel(user.id),
                Message.body.icontains(q, autoescape=True),
            ),
            lambda id_, parent: f"/collaboration?channel={parent}",
        ),
        "knowledge": (
            select(Knowledge.id, Knowledge.title, Knowledge.id).where(
                Knowledge.workspace_id == workspace_id,
                Knowledge.archived.is_(False),
                Knowledge.title.icontains(q, autoescape=True)
                | Knowledge.body.icontains(q, autoescape=True),
            ),
            lambda id_, parent: f"/intelligence?view=knowledge&document={id_}",
        ),
        "conversations": (
            select(Conversation.id, Conversation.title, Conversation.id).where(
                Conversation.workspace_id == workspace_id,
                Conversation.user_id == user.id,
                Conversation.title.icontains(q, autoescape=True),
            ),
            lambda id_, parent: f"/intelligence?conversation={id_}",
        ),
        "reviews": (
            select(Review.id, Review.language, Review.id).where(
                Review.workspace_id == workspace_id,
                Review.language.icontains(q, autoescape=True)
                | Review.status.icontains(q, autoescape=True),
            ),
            lambda id_, parent: f"/intelligence?review={id_}",
        ),
        "repositories": (
            select(Connection.id, Connection.slug, Connection.id).where(
                Connection.workspace_id == workspace_id,
                Connection.slug.icontains(q, autoescape=True),
            ),
            lambda id_, parent: f"/repositories?repository={id_}",
        ),
    }
    return {
        kind: [
            {"id": str(id_), "label": label[:180], "href": href(str(id_), str(parent))}
            for id_, label, parent in db.execute(
                query.order_by(query.selected_columns[0]).limit(10)
            )
        ]
        for kind, (query, href) in queries.items()
    }


router.include_router(live_router)


def locked_private_channel(workspace_id, channel_id, db, user):
    require_member(workspace_id, db, user, write=True)
    channel = channel_for(db, workspace_id, channel_id, user.id, lock=True, write=True)
    if not channel.private:
        raise HTTPException(422, "Public channels inherit workspace membership")
    return channel


def manage_channel(workspace_id, channel_id, db, user):
    channel = locked_private_channel(workspace_id, channel_id, db, user)
    if not db.scalar(
        select(Channel.id).where(
            Channel.id == channel_id,
            eligible_channel_managers()
            .where(ChannelAccess.user_id == user.id)
            .exists(),
        )
    ):
        raise HTTPException(403, "Private channel management permission required")
    return channel


@router.post("/channels/{channel_id}/manager/recover", status_code=204)
def recover_channel_manager(workspace_id: str, channel_id: str, db: DB, user: Viewer):
    channel = locked_private_channel(workspace_id, channel_id, db, user)
    if db.scalar(
        select(Channel.id).where(
            Channel.id == channel_id, eligible_channel_managers().exists()
        )
    ):
        raise HTTPException(409, "This channel already has an eligible manager")
    grant = db.get(ChannelAccess, (channel_id, user.id))
    if grant is None or grant.workspace_id != workspace_id:
        raise HTTPException(404, "Channel not found")
    assign_channel_manager(db, channel, user, grant, "recovered")


@router.put("/channels/{channel_id}/manager/{member_id}", status_code=204)
def transfer_channel_manager(
    workspace_id: str, channel_id: str, member_id: UUID, db: DB, user: Viewer
):
    channel = manage_channel(workspace_id, channel_id, db, user)
    target = db.get(ChannelAccess, (channel_id, str(member_id)))
    member = db.get(Membership, (workspace_id, str(member_id)))
    if target is None or target.workspace_id != workspace_id or member is None:
        raise HTTPException(404, "Channel member not found")
    if member.role == "viewer":
        raise HTTPException(422, "A viewer cannot manage channel access")
    assign_channel_manager(db, channel, user, target, "transferred")


def assign_channel_manager(
    db: Session, channel: Channel, user: User, target: ChannelAccess, action: str
) -> None:
    if not target.manager:
        db.execute(
            update(ChannelAccess)
            .where(ChannelAccess.channel_id == channel.id, ChannelAccess.manager)
            .values(manager=False)
        )
        target.manager = True
        record_activity(
            db,
            channel.workspace_id,
            user.id,
            f"channel.manager_{action}",
            f"Private channel management {action}",
            channel_id=channel.id,
        )
    db.commit()


@router.get("/channels/{channel_id}/members")
def channel_members(workspace_id: str, channel_id: str, db: DB, user: Viewer):
    require_member(workspace_id, db, user)
    channel_for(db, workspace_id, channel_id, user.id)
    return [
        {
            "id": id_,
            "name": name,
            "manager": manager,
            "can_receive_management": role != "viewer",
        }
        for id_, name, manager, role in db.execute(
            select(User.id, User.name, ChannelAccess.manager, Membership.role)
            .join(ChannelAccess, ChannelAccess.user_id == User.id)
            .join(
                Membership,
                (Membership.workspace_id == ChannelAccess.workspace_id)
                & (Membership.user_id == ChannelAccess.user_id),
            )
            .where(
                ChannelAccess.channel_id == channel_id,
                ChannelAccess.workspace_id == workspace_id,
            )
            .order_by(User.name)
            .limit(1000)
        )
    ]


@router.put("/channels/{channel_id}/members/{member_id}", status_code=204)
def grant_channel(
    workspace_id: str, channel_id: str, member_id: UUID, db: DB, user: Viewer
):
    manage_channel(workspace_id, channel_id, db, user)
    target = str(member_id)
    if db.get(Membership, (workspace_id, target)) is None:
        raise HTTPException(404, "Workspace member not found")
    # The locked channel serializes grant/revoke/message writes on PostgreSQL.
    # Composite membership FK removes this grant when workspace access is removed.
    if db.get(ChannelAccess, (channel_id, target)) is None:
        db.add(
            ChannelAccess(
                channel_id=channel_id, workspace_id=workspace_id, user_id=target
            )
        )
        record_activity(
            db,
            workspace_id,
            user.id,
            "channel.access_granted",
            "Granted private channel access",
            channel_id=channel_id,
        )
    db.commit()


@router.delete("/channels/{channel_id}/members/{member_id}", status_code=204)
def revoke_channel(
    workspace_id: str, channel_id: str, member_id: UUID, db: DB, user: Viewer
):
    manage_channel(workspace_id, channel_id, db, user)
    target = str(member_id)
    grant = db.get(ChannelAccess, (channel_id, target))
    if grant:
        if grant.manager:
            raise HTTPException(
                409, "Transfer channel management before removing this grant"
            )
        db.delete(grant)
        record_activity(
            db,
            workspace_id,
            user.id,
            "channel.access_revoked",
            "Revoked private channel access",
            channel_id=channel_id,
        )
    db.commit()


@router.post("/channels/{channel_id}/read")
def read_messages(
    workspace_id: str, channel_id: str, body: ReadMessages, db: DB, user: Viewer
):
    from sqlalchemy.dialects.postgresql import insert as pg_insert
    from sqlalchemy.dialects.sqlite import insert as sqlite_insert

    require_member(workspace_id, db, user)
    channel_for(db, workspace_id, channel_id, user.id, lock=True)
    if body.message_id:
        message = db.get(Message, body.message_id)
        if message is None or message.channel_id != channel_id:
            raise HTTPException(404, "Displayed message is no longer available")
    insert = pg_insert if db.get_bind().dialect.name == "postgresql" else sqlite_insert
    # Never replace a newer acknowledgement with a delayed request from another
    # tab/device. Uniqueness plus this SQL predicate covers simultaneous first use.
    statement = insert(ChannelRead).values(
        channel_id=channel_id,
        user_id=user.id,
        workspace_id=workspace_id,
        message_id=body.message_id,
    )
    db.execute(
        statement.on_conflict_do_update(
            index_elements=[ChannelRead.channel_id, ChannelRead.user_id],
            set_={"message_id": body.message_id},
            where=ChannelRead.message_id < body.message_id,
        )
    )
    db.commit()
    cursor = db.get(ChannelRead, (channel_id, user.id))
    if cursor is None:
        raise HTTPException(409, "Read state changed; reload the channel")
    return {"message_id": cursor.message_id}
