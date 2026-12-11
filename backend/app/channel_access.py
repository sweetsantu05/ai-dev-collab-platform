"""One private-channel predicate for REST, sockets, search and durable event feeds."""

from fastapi import HTTPException
from sqlalchemy import select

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


def channel_for(db, workspace_id, channel_id, user_id, lock=False):
    query = select(Channel).where(
        Channel.id == channel_id, Channel.workspace_id == workspace_id
    )
    if lock:
        query = query.with_for_update()
    channel = db.scalar(query)
    if channel is None or (
        channel.private and db.get(ChannelAccess, (channel_id, user_id)) is None
    ):
        raise HTTPException(404, "Channel not found")
    return channel
