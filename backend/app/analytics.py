"""Bounded engineering metrics and workspace manager exports."""

import csv
from datetime import UTC, date, datetime, time, timedelta
from io import StringIO
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy import Select, and_, case, extract, func, select
from sqlalchemy.orm import Session

from .assistant import AssistantRequest
from .auth import (
    Membership,
    User,
    current_user,
    require_manager,
    require_member,
    throttle,
)
from .db import get_db
from .engineering_history import EngineeringEvent
from .github_routes import Connection, WebhookDelivery
from .intel_models import Review
from .work_models import Issue, Project, Sprint

router = APIRouter(prefix="/workspaces/{workspace_id}", tags=["Analytics"])
DB = Annotated[Session, Depends(get_db)]
Actor = Annotated[User, Depends(current_user)]
Dataset = Literal["issues", "projects", "sprints", "analytics"]


def date_range(start: date | None, end: date | None) -> tuple[date, date]:
    end = end or datetime.now(UTC).date()
    if end == date.max:
        raise HTTPException(422, "Choose an earlier end date")
    start = start or max(end, date.min + timedelta(days=29)) - timedelta(days=29)
    if not 0 <= (end - start).days < 93:
        raise HTTPException(422, "Select up to 93 days in chronological order")
    return start, end


def project_filters(
    db: Session,
    workspace_id: str,
    project_id: str | None,
) -> list[Any]:
    filters = [Project.workspace_id == workspace_id, Project.status != "archived"]
    if project_id:
        filters.append(Project.id == project_id)
        if not db.scalar(select(Project.id).where(*filters)):
            raise HTTPException(404, "Active project not found")
    return filters


def sprint_metrics(db: Session, scope: list[Any], start: date, end: date, limit: int):
    count_done = func.count(case((Issue.status == "done", Issue.id)))
    estimate_done = func.coalesce(
        func.sum(case((Issue.status == "done", Issue.estimate), else_=0)), 0
    )
    return (
        db.execute(
            select(
                Sprint.id,
                Sprint.name,
                Project.name.label("project"),
                Sprint.status,
                Sprint.start_date,
                Sprint.end_date,
                func.count(Issue.id).label("issues"),
                count_done.label("done"),
                func.coalesce(func.sum(Issue.estimate), 0).label("estimate"),
                estimate_done.label("done_estimate"),
            )
            .join(Project, Project.id == Sprint.project_id)
            .outerjoin(Issue, and_(Issue.sprint_id == Sprint.id, ~Issue.archived))
            .where(*scope, Sprint.start_date <= end, Sprint.end_date >= start)
            .group_by(Sprint.id, Project.name)
            .order_by(Sprint.start_date.desc(), Sprint.id)
            .limit(limit)
        )
        .mappings()
        .all()
    )


def intelligence_metrics(
    db: Session, workspace_id: str, start: datetime, end: datetime
) -> dict:
    review_scope = (
        Review.workspace_id == workspace_id,
        Review.created_at >= start,
        Review.created_at < end,
    )
    review_states = dict(
        db.execute(
            select(Review.status, func.count())
            .where(*review_scope)
            .group_by(Review.status)
        )
        .tuples()
        .all()
    )
    rows = db.scalars(
        select(Review.findings)
        .where(*review_scope, Review.status == "completed")
        .order_by(Review.created_at.desc(), Review.id)
        .limit(501)
    ).all()
    severity: dict[str, int] = {}
    resolutions: dict[str, int] = {}
    for findings in rows[:500]:
        for finding in findings:
            level = finding.get("severity", "unknown")
            state = finding.get("status", "open")
            severity[level] = severity.get(level, 0) + 1
            resolutions[state] = resolutions.get(state, 0) + 1
    generations = dict(
        db.execute(
            select(AssistantRequest.status, func.count())
            .where(
                AssistantRequest.workspace_id == workspace_id,
                AssistantRequest.updated >= int(start.timestamp()),
                AssistantRequest.updated < int(end.timestamp()),
            )
            .group_by(AssistantRequest.status)
        )
        .tuples()
        .all()
    )
    deliveries = dict(
        db.execute(
            select(WebhookDelivery.event, func.count())
            .join(Connection)
            .where(
                Connection.workspace_id == workspace_id,
                WebhookDelivery.created_at >= start,
                WebhookDelivery.created_at < end,
                WebhookDelivery.event != "ping",
            )
            .group_by(WebhookDelivery.event)
        )
        .tuples()
        .all()
    )
    return {
        "review_states": review_states,
        "finding_severity": severity,
        "finding_resolution": resolutions,
        "finding_sample_limit_reached": len(rows) > 500,
        "assistant_states": generations,
        "repository_deliveries": deliveries,
        "connected_repositories": db.scalar(
            select(func.count())
            .select_from(Connection)
            .where(Connection.workspace_id == workspace_id)
        ),
    }


def historical_metrics(
    db: Session,
    workspace_id: str,
    project_id: str | None,
    project_scope: list[Any],
    start: datetime,
    stop: datetime,
) -> dict:
    evt = EngineeringEvent
    period = (
        evt.workspace_id == workspace_id,
        evt.occurred_at >= start,
        evt.occurred_at < stop,
    )
    utc_time = (
        func.timezone("UTC", evt.occurred_at)
        if db.get_bind().dialect.name == "postgresql"
        else evt.occurred_at
    )
    day = func.date(utc_time)
    project_permission = (
        select(Project.id).where(*project_scope, Project.id == evt.project_id).exists()
    )
    completions = db.execute(
        select(
            day,
            func.count(),
            func.sum(evt.duration_seconds),
            func.count(evt.duration_seconds),
        )
        .where(
            *period, project_permission, evt.kind == "issue_status", evt.state == "done"
        )
        .group_by(day)
        .order_by(day)
    ).all()
    hours = sum(float(seconds or 0) for _, _, seconds, _ in completions) / 3600
    samples = sum(count for _, _, _, count in completions)
    sprints = db.execute(
        select(evt.id, Sprint.name, evt.occurred_at, evt.measures)
        .join(Sprint, Sprint.id == evt.entity_id)
        .where(*period, project_permission, evt.kind == "sprint_completed")
        .order_by(evt.occurred_at.desc(), evt.id.desc())
        .limit(51)
    ).all()
    finding_changes = None
    if not project_id:
        finding_changes = dict(
            db.execute(
                select(evt.state, func.count())
                .where(*period, evt.kind == "finding_status")
                .group_by(evt.state)
            )
            .tuples()
            .all()
        )
    return {
        "completions": [
            {"day": str(value), "count": count} for value, count, _, _ in completions
        ],
        "cycle_time_hours": round(hours / samples, 1) if samples else None,
        "cycle_time_samples": samples,
        "sprint_snapshots": [
            {
                "id": event_id,
                "name": name,
                "completed_at": completed.replace(tzinfo=UTC),
                **values,
            }
            for event_id, name, completed, values in sprints[:50]
        ],
        "sprint_snapshots_limited": len(sprints) > 50,
        "finding_changes": finding_changes,
    }


def report(
    db: Session,
    workspace_id: str,
    project_id: str | None,
    start: date,
    end: date,
) -> dict:
    scope = project_filters(db, workspace_id, project_id)
    issues = [*scope, ~Issue.archived]
    open_scope = [*issues, Issue.status.not_in(["done", "cancelled"])]
    today = datetime.now(UTC).date()
    first = datetime.combine(start, time.min, UTC)
    stop = datetime.combine(end + timedelta(days=1), time.min, UTC)
    status = dict(
        db.execute(
            select(Issue.status, func.count())
            .join(Project)
            .where(*issues)
            .group_by(Issue.status)
        )
        .tuples()
        .all()
    )
    overdue = db.scalar(
        select(func.count())
        .select_from(Issue)
        .join(Project)
        .where(*open_scope, Issue.due_date < today)
    )
    day = func.date(Issue.completed_at)
    duration = (
        extract("epoch", Issue.completed_at - Issue.created_at) / 3600
        if db.get_bind().dialect.name == "postgresql"
        else (func.julianday(Issue.completed_at) - func.julianday(Issue.created_at))
        * 24
    )
    valid_duration = case((Issue.completed_at >= Issue.created_at, duration))
    completion = db.execute(
        select(day, func.count(), func.sum(valid_duration), func.count(valid_duration))
        .join(Project)
        .where(
            *issues,
            Issue.status == "done",
            Issue.completed_at >= first,
            Issue.completed_at < stop,
        )
        .group_by(day)
    ).all()
    trend = {str(value): count for value, count, _, _ in completion}
    work = (
        db.execute(
            select(User.id, User.name, func.count().label("count"))
            .select_from(Issue)
            .join(Project)
            .join(
                Membership,
                and_(
                    Membership.user_id == Issue.assignee_id,
                    Membership.workspace_id == workspace_id,
                ),
            )
            .join(User, User.id == Membership.user_id)
            .where(*open_scope)
            .group_by(User.id, User.name)
            .order_by(func.count().desc(), User.id)
            .limit(51)
        )
        .mappings()
        .all()
    )
    sprint_rows = sprint_metrics(db, scope, start, end, 51)
    total = sum(trend.values())
    lead_time_samples = sum(count for _, _, _, count in completion)
    return {
        "start": start,
        "end": end,
        "project_id": project_id,
        "issue_states": status,
        "overdue": overdue,
        "completed": total,
        "lead_time_hours": round(
            sum(float(hours or 0) for _, _, hours, _ in completion) / lead_time_samples,
            1,
        )
        if lead_time_samples
        else None,
        "lead_time_samples": lead_time_samples,
        "completion": [
            {
                "day": start + timedelta(days=offset),
                "count": trend.get((start + timedelta(days=offset)).isoformat(), 0),
            }
            for offset in range((end - start).days + 1)
        ],
        "workload": [dict(row) for row in work[:50]],
        "workload_limited": len(work) > 50,
        "sprints": [dict(row) for row in sprint_rows[:50]],
        "sprints_limited": len(sprint_rows) > 50,
        "history": historical_metrics(db, workspace_id, project_id, scope, first, stop),
        "intelligence": None
        if project_id
        else intelligence_metrics(db, workspace_id, first, stop),
    }


@router.get("/analytics")
def analytics(
    workspace_id: str,
    db: DB,
    user: Actor,
    project_id: str | None = None,
    start: date | None = None,
    end: date | None = None,
):
    require_member(workspace_id, db, user)
    return report(db, workspace_id, project_id, *date_range(start, end))


def export_rows(
    db: Session,
    workspace_id: str,
    project_id: str | None,
    dataset: Dataset,
    start: date,
    end: date,
):
    scope = project_filters(db, workspace_id, project_id)
    if dataset == "analytics":
        values = report(db, workspace_id, project_id, start, end)
        rows = [
            {"metric": "completion", "label": str(day["day"]), "value": day["count"]}
            for day in values["completion"]
        ]
        rows += [
            {"metric": "issue status", "label": state, "value": count}
            for state, count in sorted(values["issue_states"].items())
        ]
        rows += [
            {"metric": "overdue", "label": "current", "value": values["overdue"]},
            {
                "metric": "mean lead time hours",
                "label": "selected period",
                "value": values["lead_time_hours"],
            },
        ]
        rows += [
            {
                "metric": "recorded completion transitions",
                "label": item["day"],
                "value": item["count"],
            }
            for item in values["history"]["completions"]
        ]
        rows += [
            {
                "metric": "mean cycle time hours",
                "label": "recorded cycles",
                "value": values["history"]["cycle_time_hours"],
            },
            {
                "metric": "cycle time samples",
                "label": "recorded cycles",
                "value": values["history"]["cycle_time_samples"],
            },
        ]
        return ["metric", "label", "value"], rows
    if dataset == "sprints":
        values = sprint_metrics(db, scope, start, end, 501)
        columns = [
            "id",
            "name",
            "project",
            "status",
            "start_date",
            "end_date",
            "issues",
            "done",
            "estimate",
            "done_estimate",
        ]
        return columns, [dict(row) for row in values]
    query: Select[Any]
    if dataset == "projects":
        query = (
            select(Project.id, Project.key, Project.name, Project.status)
            .where(*scope)
            .order_by(Project.key, Project.id)
        )
    else:
        query = (
            select(
                Issue.identifier,
                Project.name.label("project"),
                Issue.title,
                Issue.status,
                Issue.priority,
                Issue.due_date,
            )
            .join(Project)
            .where(*scope, ~Issue.archived)
            .order_by(Project.key, Issue.identifier, Issue.id)
        )
    return list(query.selected_columns.keys()), [
        dict(row) for row in db.execute(query.limit(501)).mappings()
    ]


def csv_cell(value: Any) -> Any:
    if isinstance(value, str) and (
        value.lstrip().startswith(("=", "+", "-", "@"))
        or value.startswith(("\t", "\r", "\n"))
    ):
        return "'" + value
    return value


@router.get("/reports/export")
def export(
    workspace_id: str,
    request: Request,
    db: DB,
    user: Actor,
    dataset: Dataset = "analytics",
    format: Literal["csv", "json"] = "csv",
    project_id: str | None = None,
    start: date | None = None,
    end: date | None = None,
):
    require_manager(workspace_id, db, user)
    throttle(request, db, "engineering-export", 15)
    require_manager(workspace_id, db, user)
    columns, rows = export_rows(
        db, workspace_id, project_id, dataset, *date_range(start, end)
    )
    if len(rows) > 500:
        raise HTTPException(
            422,
            "Export exceeds 500 rows. Select a project or a narrower sprint period.",
        )
    if format == "json":
        return JSONResponse(
            jsonable_encoder({"dataset": dataset, "items": rows}),
            headers={"Cache-Control": "no-store"},
        )
    buffer = StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(columns)
    writer.writerows([csv_cell(row[key]) for key in columns] for row in rows)
    return Response(
        buffer.getvalue(),
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="{dataset}.csv"',
            "Cache-Control": "no-store",
        },
    )
