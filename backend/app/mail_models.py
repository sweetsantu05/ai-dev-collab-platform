"""Durable, encrypted transactional mail awaiting worker delivery."""

from uuid import uuid4

from sqlalchemy import CheckConstraint, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class MailOutbox(Base):
    __tablename__ = "mail_outbox"
    __table_args__ = (
        CheckConstraint("status in ('queued','running','sent','failed')"),
        Index("ix_mail_outbox_due", "status", "dispatch_after"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    event_key: Mapped[str] = mapped_column(String(160), unique=True)
    recipient: Mapped[str] = mapped_column(String(254))
    purpose: Mapped[str] = mapped_column(String(32))
    encrypted_payload: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16), default="queued")
    attempt: Mapped[int] = mapped_column(default=0)
    dispatch_after: Mapped[int] = mapped_column(default=0)
    lease_until: Mapped[int | None]
    error: Mapped[str | None] = mapped_column(String(120))
