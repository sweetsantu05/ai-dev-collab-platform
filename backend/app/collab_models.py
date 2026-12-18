"""Durable workspace discussions, notification delivery and ephemeral socket leases."""

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


def uid() -> str:
    return str(uuid4())


class Channel(Base):
    __tablename__ = "discussion_channels"
    __table_args__ = (UniqueConstraint("workspace_id", "name"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), index=True)
    project_id: Mapped[str | None] = mapped_column(ForeignKey("projects.id"))
    name: Mapped[str] = mapped_column(String(60))
    private: Mapped[bool] = mapped_column(default=False)
    creator_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"))


class ChannelAccess(Base):
    __tablename__ = "discussion_channel_access"
    __table_args__ = (
        Index(
            "uq_discussion_channel_manager",
            "channel_id",
            unique=True,
            postgresql_where=text("manager"),
            sqlite_where=text("manager"),
        ),
        ForeignKeyConstraint(
            ["workspace_id", "user_id"],
            ["memberships.workspace_id", "memberships.user_id"],
            ondelete="CASCADE",
        ),
    )
    channel_id: Mapped[str] = mapped_column(
        ForeignKey("discussion_channels.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(String(36))
    manager: Mapped[bool] = mapped_column(default=False, server_default=text("false"))


class Message(Base):
    __tablename__ = "discussion_messages"
    __table_args__ = (
        Index("ix_chat_channel_page", "channel_id", "id"),
        UniqueConstraint("channel_id", "author_id", "client_id"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    channel_id: Mapped[str] = mapped_column(ForeignKey("discussion_channels.id"))
    author_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    client_id: Mapped[str] = mapped_column(String(36))
    body: Mapped[str] = mapped_column(String(4000))
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    edited: Mapped[bool] = mapped_column(default=False)


class TimelineEvent(Base):
    __tablename__ = "workspace_events"
    __table_args__ = (
        Index("ix_workspace_events_page", "workspace_id", "id"),
        UniqueConstraint("workspace_id", "event_key"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"))
    actor_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    channel_id: Mapped[str | None] = mapped_column(ForeignKey("discussion_channels.id"))
    kind: Mapped[str] = mapped_column(String(80))
    summary: Mapped[str] = mapped_column(String(256))
    event_key: Mapped[str | None] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class Notice(Base):
    __tablename__ = "workspace_notices"
    __table_args__ = (UniqueConstraint("event_id", "user_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("workspace_events.id"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    seen: Mapped[bool] = mapped_column(default=False)


class Preference(Base):
    __tablename__ = "notice_preferences"
    workspace_id: Mapped[str] = mapped_column(
        ForeignKey("workspaces.id"), primary_key=True
    )
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    enabled: Mapped[bool] = mapped_column(default=True)


class Lease(Base):
    __tablename__ = "discussion_presence"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    channel_id: Mapped[str] = mapped_column(
        ForeignKey("discussion_channels.id"), index=True
    )
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    until: Mapped[int] = mapped_column(index=True)
    typing_until: Mapped[int] = mapped_column(default=0)


class ChannelRead(Base):
    __tablename__ = "discussion_read_cursors"
    __table_args__ = (
        ForeignKeyConstraint(
            ["workspace_id", "user_id"],
            ["memberships.workspace_id", "memberships.user_id"],
            ondelete="CASCADE",
        ),
        CheckConstraint("message_id >= 0", name="ck_read_cursor_nonnegative"),
    )
    channel_id: Mapped[str] = mapped_column(
        ForeignKey("discussion_channels.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(String(36))
    message_id: Mapped[int] = mapped_column(default=0)
