"""Transactional measurements recorded at the time of a business transition."""

from datetime import UTC, datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, Session, mapped_column

from .db import Base
from .work_models import Issue, Project


class EngineeringEvent(Base):
    __tablename__ = "engineering_events"
    __table_args__ = (
        Index("ix_engineering_events_period", "workspace_id", "kind", "occurred_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"))
    project_id: Mapped[str | None] = mapped_column(ForeignKey("projects.id"))
    entity_id: Mapped[str] = mapped_column(String(36))
    kind: Mapped[str] = mapped_column(String(32))
    previous: Mapped[str | None] = mapped_column(String(24))
    state: Mapped[str] = mapped_column(String(24))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    duration_seconds: Mapped[float | None]
    measures: Mapped[dict[str, int]] = mapped_column(JSON, default=dict)


def record_issue_status(
    db: Session, project: Project, issue: Issue, previous: str | None, at: datetime
) -> None:
    if previous == issue.status:
        return
    if previous in {"done", "cancelled"}:
        issue.cycle_started_at = None
    if issue.status == "in_progress" and issue.cycle_started_at is None:
        issue.cycle_started_at = at
    duration = None
    if issue.status in {"done", "cancelled"}:
        if issue.status == "done" and issue.cycle_started_at:
            seconds = (
                at.replace(tzinfo=UTC) - issue.cycle_started_at.replace(tzinfo=UTC)
            ).total_seconds()
            if seconds >= 0:
                duration = seconds
        issue.cycle_started_at = None
    db.add(
        EngineeringEvent(
            workspace_id=project.workspace_id,
            project_id=project.id,
            entity_id=issue.id,
            kind="issue_status",
            previous=previous,
            state=issue.status,
            occurred_at=at,
            duration_seconds=duration,
        )
    )
