"""One private-channel predicate for REST, sockets, search and durable event feeds."""

from fastapi import HTTPException
from sqlalchemy import select

from .auth import Membership, Workspace, require_member
from .collab_models import Channel, ChannelAccess, TimelineEvent


def visible_channel(user_id):
    return Channel.private.is_(False) | (
        select(ChannelAccess.channel_id)
        .where(ChannelAccess.channel_id == Channel.id, ChannelAccess.user_id == user_id)
        .correlate(Channel)
        .exists()
    )


def visible_event(user_id):
    return TimelineEvent.channel_id.is_(None) | TimelineEvent.channel_id.in_(
        select(Channel.id).where(visible_channel(user_id))
    )


def channel_for(db, workspace_id, channel_id, user_id, lock=False, write=False):
    query = select(Channel).where(
        Channel.id == channel_id, Channel.workspace_id == workspace_id
    )
    if lock:
        query = query.with_for_update()
    channel = db.scalar(query)
    if lock:
        # Hold shared permission rows until this mutation commits. Revocation or
        # archival either precedes this check or waits for the authorized write.
        db.scalar(
            select(Workspace)
            .where(Workspace.id == workspace_id)
            .with_for_update(read=True)
            .execution_options(populate_existing=True)
        )
        current_membership = db.scalar(
            select(Membership)
            .where(
                Membership.workspace_id == workspace_id, Membership.user_id == user_id
            )
            .with_for_update(read=True)
            .execution_options(populate_existing=True)
        )
        if current_membership is None:
            # populate_existing refreshes present rows, but a missing SELECT does
            # not evict the identity map's earlier Membership object.
            raise HTTPException(403, "Workspace membership was removed")
        from .auth import User

        require_member(workspace_id, db, db.get(User, user_id), write=write)
    if channel is None or (
        channel.private and db.get(ChannelAccess, (channel_id, user_id)) is None
    ):
        raise HTTPException(404, "Channel not found")
    return channel
