"""Tenant-scoped project planning and delivery endpoints."""

from collections import defaultdict
from datetime import date
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import JSON, case, func, insert, literal, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from . import work_schemas as s
from .auth import Membership, User, current_user, require_member
from .db import get_db
from .engineering_history import EngineeringEvent, record_issue_status
from .work_models import (
    Activity,
    Comment,
    Dependency,
    Issue,
    IssueSubscription,
    Project,
    Sprint,
    now,
)

router = APIRouter(prefix="/workspaces/{workspace_id}", tags=["Work management"])
DB = Annotated[Session, Depends(get_db)]
Actor = Annotated[User, Depends(current_user)]
Limit = Annotated[int, Query(ge=1, le=200)]
Offset = Annotated[int, Query(ge=0)]
P = "/projects/{project_id}"
I = P + "/issues/{issue_id}"


def project_access(
    db: Session, workspace_id: str, project_id: str, user: User, write: bool = False
) -> Project:
    require_member(workspace_id, db, user, write=write)
    query = select(Project).where(
        Project.id == project_id, Project.workspace_id == workspace_id
    )
    # Serialize structural graph edits, sprint transitions and archive checks in PostgreSQL.
    project = db.scalar(query.with_for_update() if write else query)
    if not project:
        raise HTTPException(404, "Project not found")
    if write and project.status == "archived":
        raise HTTPException(409, "Archived projects are read-only")
    return project


def issue_for(db: Session, project_id: str, issue_id: str) -> Issue:
    issue = db.scalar(
        select(Issue).where(
            Issue.project_id == project_id, Issue.id == issue_id, ~Issue.archived
        )
    )
    if not issue:
        raise HTTPException(404, "Issue not found")
    return issue


def event(
    db: Session,
    project: Project,
    user: User,
    kind: str,
    summary: str,
    issue: Issue | None = None,
    *,
    recipients: set[str] | None = None,
    event_key: str | None = None,
) -> None:
    from .collab import record_activity

    db.add(
        Activity(
            project_id=project.id,
            issue_id=issue.id if issue else None,
            actor_id=user.id,
            event=kind,
            summary=summary,
        )
    )
    if recipients is None:
        recipients = {issue.assignee_id} if issue and issue.assignee_id else set()
    record_activity(
        db,
        project.workspace_id,
        user.id,
        kind,
        summary,
        recipient_ids=recipients,
        event_key=event_key,
    )


def issue_subscribers(db: Session, project: Project, issue: Issue) -> set[str]:
    return set(
        db.scalars(
            select(IssueSubscription.user_id).where(
                IssueSubscription.issue_id == issue.id,
                IssueSubscription.workspace_id == project.workspace_id,
            )
        )
    )


def assignment_notice(
    db: Session, project: Project, user: User, issue: Issue, previous: str | None
):
    if previous == issue.assignee_id or issue.archived:
        return
    if issue.assignee_id:
        event(
            db,
            project,
            user,
            "issue.assigned",
            f"Assigned {issue.identifier} to you",
            issue,
            recipients={issue.assignee_id},
            event_key=f"issue:{issue.id}:assigned:{issue.version}",
        )
    if previous:
        event(
            db,
            project,
            user,
            "issue.unassigned",
            f"Removed your assignment to {issue.identifier}",
            issue,
            recipients={previous},
            event_key=f"issue:{issue.id}:unassigned:{issue.version}",
        )


def status_notice(
    db: Session, project: Project, user: User, issue: Issue, previous: str
):
    if previous != issue.status and not issue.archived:
        event(
            db,
            project,
            user,
            "issue.status",
            f"{issue.identifier} moved to {issue.status.replace('_', ' ')}",
            issue,
            recipients=issue_subscribers(db, project, issue),
            event_key=f"issue:{issue.id}:status:{issue.version}",
        )


def check_dates(start: date | None, end: date | None) -> None:
    if start and end and end < start:
        raise HTTPException(422, "Target date precedes start date")


def require_assignee(db: Session, workspace_id: str, user_id: str) -> None:
    if not db.scalar(
        select(Membership).where(
            Membership.workspace_id == workspace_id, Membership.user_id == user_id
        )
    ):
        raise HTTPException(422, "Select a current workspace member")


def reject_nulls(fields: dict[str, Any], nullable: set[str]) -> None:
    if any(v is None and k not in nullable for k, v in fields.items()):
        raise HTTPException(422, "Required fields cannot be null")


@router.get("/projects", response_model=list[s.ProjectOut])
def list_projects(
    workspace_id: str,
    db: DB,
    user: Actor,
    q: str = "",
    status: s.ProjectStatus | None = None,
    limit: Limit = 100,
    offset: Offset = 0,
):
    require_member(workspace_id, db, user)
    query = select(Project).where(Project.workspace_id == workspace_id)
    if q:
        query = query.where(
            Project.name.icontains(q, autoescape=True)
            | Project.key.icontains(q, autoescape=True)
        )
    if status:
        query = query.where(Project.status == status)
    return db.scalars(
        query.order_by(Project.created_at.desc(), Project.id)
        .limit(limit)
        .offset(offset)
    ).all()


@router.post("/projects", response_model=s.ProjectOut, status_code=201)
def create_project(workspace_id: str, data: s.ProjectInput, db: DB, user: Actor):
    require_member(workspace_id, db, user, write=True)
    check_dates(data.start_date, data.target_date)
    project = Project(**data.model_dump(), workspace_id=workspace_id, owner_id=user.id)
    db.add(project)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            409, "Project key already exists in this workspace"
        ) from None
    event(db, project, user, "project.created", f"Created project {project.name}")
    db.commit()
    return project


@router.get(P, response_model=s.ProjectOut)
def get_project(workspace_id: str, project_id: str, db: DB, user: Actor):
    return project_access(db, workspace_id, project_id, user)


@router.patch(P, response_model=s.ProjectOut)
def edit_project(
    workspace_id: str, project_id: str, data: s.ProjectPatch, db: DB, user: Actor
):
    project = project_access(db, workspace_id, project_id, user, True)
    fields = data.model_dump(exclude_unset=True)
    reject_nulls(fields, {"start_date", "target_date"})
    member = require_member(workspace_id, db, user)
    if (
        ("owner_id" in fields or fields.get("status") == "archived")
        and user.id != project.owner_id
        and member.role not in {"owner", "admin"}
    ):
        raise HTTPException(
            403,
            "Only the project owner or workspace administrator can perform this action",
        )
    check_dates(
        fields.get("start_date", project.start_date),
        fields.get("target_date", project.target_date),
    )
    if "owner_id" in fields:
        require_assignee(db, workspace_id, fields["owner_id"])
    for key, value in fields.items():
        setattr(project, key, value)
    event(db, project, user, "project.updated", f"Updated project {project.name}")
    db.commit()
    return project


def validate_links(
    db: Session, project: Project, fields: dict[str, Any], issue_id: str | None = None
) -> None:
    if fields.get("assignee_id"):
        require_assignee(db, project.workspace_id, fields["assignee_id"])
    if fields.get("sprint_id"):
        sprint = db.scalar(
            select(Sprint).where(
                Sprint.project_id == project.id, Sprint.id == fields["sprint_id"]
            )
        )
        if not sprint or sprint.status == "completed":
            raise HTTPException(
                422, "Choose a planned or active sprint in this project"
            )
    parent = fields.get("parent_id")
    seen = {issue_id}
    for _ in range(32):
        if parent is None:
            return
        if parent in seen:
            raise HTTPException(422, "Parent relationship would form a cycle")
        seen.add(parent)
        parent = issue_for(db, project.id, parent).parent_id
    if parent is not None:
        raise HTTPException(422, "Issue ancestry exceeds the supported depth")


@router.post(P + "/issues", response_model=s.IssueOut, status_code=201)
def create_issue(
    workspace_id: str, project_id: str, data: s.IssueInput, db: DB, user: Actor
):
    project = project_access(db, workspace_id, project_id, user, True)
    issue = persist_issue(db, project, data, user)
    db.commit()
    return issue


def persist_issue(
    db: Session, project: Project, data: s.IssueInput, user: User
) -> Issue:
    """Stage domain writes and activity; the caller owns the surrounding transaction."""
    fields = data.model_dump()
    validate_links(db, project, fields)
    number = db.scalar(
        update(Project)
        .where(Project.id == project.id)
        .values(next_number=Project.next_number + 1)
        .returning(Project.next_number)
    )
    if number is None:
        raise HTTPException(409, "Project changed; reload before creating an issue")
    created_at = now()
    issue = Issue(
        **fields,
        project_id=project.id,
        reporter_id=user.id,
        identifier=f"{project.key}-{number}",
        position=number * 1024,
        created_at=created_at,
        completed_at=created_at if data.status == "done" else None,
    )
    db.add(issue)
    db.flush()
    event(
        db,
        project,
        user,
        "issue.created",
        f"Created {issue.identifier}: {issue.title}",
        issue,
        recipients=set(),
    )
    record_issue_status(db, project, issue, None, created_at)
    assignment_notice(db, project, user, issue, None)
    return issue


def filtered_issue_query(
    db: Session,
    project_id: str,
    q: str = "",
    status: s.Status | None = None,
    type: s.Kind | None = None,
    priority: s.Priority | None = None,
    assignee_id: str | None = None,
    sprint_id: str | None = None,
    label: str | None = None,
):
    query = select(Issue).where(Issue.project_id == project_id, ~Issue.archived)
    for col, val in [
        (Issue.status, status),
        (Issue.type, type),
        (Issue.priority, priority),
        (Issue.assignee_id, assignee_id),
        (Issue.sprint_id, sprint_id),
    ]:
        if val is not None:
            query = query.where(col == val)
    if q:
        query = query.where(
            Issue.title.icontains(q, autoescape=True)
            | Issue.identifier.icontains(q, autoescape=True)
        )
    if label:
        if db.get_bind().dialect.name == "postgresql":
            query = query.where(func.jsonb_exists(func.to_jsonb(Issue.labels), label))
        else:
            items = func.json_each(Issue.labels).table_valued("value")
            query = query.where(
                select(1).select_from(items).where(items.c.value == label).exists()
            )
    return query


@router.get(P + "/issues", response_model=list[s.IssueOut])
def list_issues(
    workspace_id: str,
    project_id: str,
    db: DB,
    user: Actor,
    q: str = "",
    status: s.Status | None = None,
    type: s.Kind | None = None,
    priority: s.Priority | None = None,
    assignee_id: str | None = None,
    sprint_id: str | None = None,
    label: str | None = None,
    sort: Literal["position", "updated", "due"] = "position",
    limit: Limit = 100,
    offset: Offset = 0,
):
    project_access(db, workspace_id, project_id, user)
    query = filtered_issue_query(
        db, project_id, q, status, type, priority, assignee_id, sprint_id, label
    )
    ordering: dict[str, ColumnElement] = {
        "position": Issue.position.asc(),
        "updated": Issue.updated_at.desc(),
        "due": Issue.due_date.asc().nulls_last(),
    }
    return db.scalars(
        query.order_by(ordering[sort], Issue.id).limit(limit).offset(offset)
    ).all()


@router.get(P + "/issues/counts", response_model=dict[str, int])
def issue_counts(
    workspace_id: str,
    project_id: str,
    db: DB,
    user: Actor,
    q: str = "",
    status: s.Status | None = None,
    type: s.Kind | None = None,
    priority: s.Priority | None = None,
    assignee_id: str | None = None,
    sprint_id: str | None = None,
    label: str | None = None,
):
    project_access(db, workspace_id, project_id, user)
    filtered = filtered_issue_query(
        db, project_id, q, status, type, priority, assignee_id, sprint_id, label
    ).subquery()
    return {
        status: count
        for status, count in db.execute(
            select(filtered.c.status, func.count())
            .select_from(filtered)
            .group_by(filtered.c.status)
        )
    }


@router.get(I, response_model=s.IssueOut)
def get_issue(workspace_id: str, project_id: str, issue_id: str, db: DB, user: Actor):
    project_access(db, workspace_id, project_id, user)
    return issue_for(db, project_id, issue_id)


@router.patch(I, response_model=s.IssueOut)
def edit_issue(
    workspace_id: str,
    project_id: str,
    issue_id: str,
    data: s.IssuePatch,
    db: DB,
    user: Actor,
):
    project = project_access(db, workspace_id, project_id, user, True)
    issue = issue_for(db, project_id, issue_id)
    fields = data.model_dump(exclude_unset=True, exclude={"version"})
    reject_nulls(fields, {"assignee_id", "sprint_id", "due_date", "parent_id"})
    validate_links(db, project, fields, issue_id)
    previous_assignee = issue.assignee_id
    old, new = issue.status, fields.get("status", issue.status)
    if old in {"done", "cancelled"} and new not in {old, "backlog", "todo"}:
        raise HTTPException(
            409, "Reopen a closed issue into the backlog or todo column first"
        )
    changed_at = now()
    if old != new:
        fields["completed_at"] = changed_at if new == "done" else None
    if not db.scalar(
        update(Issue)
        .where(Issue.id == issue_id, Issue.version == data.version)
        .values(**fields, version=Issue.version + 1)
        .returning(Issue.id)
    ):
        raise HTTPException(409, "Issue changed; refresh before editing")
    summary = (
        f"Moved {issue.identifier} from {old} to {new}"
        if old != new
        else f"Updated {issue.identifier}"
    )
    db.refresh(issue)
    record_issue_status(db, project, issue, old, changed_at)
    event(db, project, user, "issue.updated", summary, issue, recipients=set())
    assignment_notice(db, project, user, issue, previous_assignee)
    status_notice(db, project, user, issue, old)
    db.commit()
    return issue


@router.post(I + "/move", response_model=s.IssueOut)
def move_issue(
    workspace_id: str,
    project_id: str,
    issue_id: str,
    data: s.IssueMove,
    db: DB,
    user: Actor,
):
    project = project_access(db, workspace_id, project_id, user, True)
    issue = issue_for(db, project_id, issue_id)
    if issue.archived or issue.version != data.version:
        raise HTTPException(409, "Issue changed; refresh before moving")
    if issue.status in {"done", "cancelled"} and data.status not in {
        issue.status,
        "backlog",
        "todo",
    }:
        raise HTTPException(
            409, "Reopen a closed issue into the backlog or todo column first"
        )
    if issue_id in {data.before_id, data.after_id}:
        raise HTTPException(422, "An issue cannot anchor itself")
    # All structural writes lock the same project. Read the actual lane, not a
    # paginated/filtered client snapshot, to preserve ordering under concurrent edits.
    lane = list(
        db.scalars(
            select(Issue)
            .where(
                Issue.project_id == project_id,
                Issue.status == data.status,
                ~Issue.archived,
                Issue.id != issue_id,
            )
            .order_by(Issue.position, Issue.id)
        )
    )
    anchor = data.before_id or data.after_id
    index = len(lane)
    if anchor is not None:
        index = next((n for n, row in enumerate(lane) if row.id == anchor), -1)
        if index < 0:
            raise HTTPException(409, "Ordering target changed; refresh before moving")
        if data.after_id is not None:
            index += 1
    left = lane[index - 1].position if index else None
    right = lane[index].position if index < len(lane) else None
    position = (
        (left + right) / 2
        if left is not None and right is not None
        else right - 1024
        if right is not None
        else (left or 0) + 1024
    )
    # Repeated midpoint insertion eventually exhausts float precision. Renumber
    # the lane atomically and increment affected versions so stale edits conflict.
    if (
        left is not None
        and position <= left
        or right is not None
        and position >= right
        or abs(position) >= 1e14
        or left is not None
        and right is not None
        and right - left < 1e-6
    ):
        lane.insert(index, issue)
        for number, row in enumerate(lane, 1):
            row.position = number * 1024.0
            if row.id != issue_id:
                row.version += 1
        position = issue.position
    previous = issue.status
    issue.status, issue.position = data.status, position
    changed_at = now()
    if previous != data.status:
        issue.completed_at = changed_at if data.status == "done" else None
    issue.version += 1
    record_issue_status(db, project, issue, previous, changed_at)
    event(
        db,
        project,
        user,
        "issue.updated",
        f"Moved {issue.identifier} to {data.status}",
        issue,
        recipients=set(),
    )
    status_notice(db, project, user, issue, previous)
    db.commit()
    return issue


@router.get(I + "/hierarchy")
def issue_hierarchy(
    workspace_id: str,
    project_id: str,
    issue_id: str,
    db: DB,
    user: Actor,
    offset: Offset = 0,
):
    issue = get_issue(workspace_id, project_id, issue_id, db, user)
    columns = (Issue.id, Issue.identifier, Issue.title, Issue.status)
    scope = (Issue.project_id == project_id, ~Issue.archived)
    parent = (
        db.execute(select(*columns).where(*scope, Issue.id == issue.parent_id))
        .mappings()
        .one_or_none()
        if issue.parent_id
        else None
    )
    children = (
        db.execute(
            select(*columns)
            .where(*scope, Issue.parent_id == issue_id)
            .order_by(Issue.identifier, Issue.id)
            .offset(offset)
            .limit(26)
        )
        .mappings()
        .all()
    )
    return {
        "parent": dict(parent) if parent else None,
        "parent_unavailable": bool(issue.parent_id and parent is None),
        "children": [dict(item) for item in children[:25]],
        "has_more": len(children) > 25,
    }


@router.get(I + "/subscription")
def issue_subscription(
    workspace_id: str, project_id: str, issue_id: str, db: DB, user: Actor
):
    get_issue(workspace_id, project_id, issue_id, db, user)
    return {"subscribed": db.get(IssueSubscription, (issue_id, user.id)) is not None}


@router.put(I + "/subscription")
@router.delete(I + "/subscription")
def set_issue_subscription(
    workspace_id: str,
    project_id: str,
    issue_id: str,
    db: DB,
    user: Actor,
    request: Request,
):
    # Serialize with issue writes without requiring a role that can edit issues.
    project_access(db, workspace_id, project_id, user)
    db.execute(select(Project.id).where(Project.id == project_id).with_for_update())
    require_member(workspace_id, db, user)
    issue_for(db, project_id, issue_id)
    row = db.get(IssueSubscription, (issue_id, user.id))
    subscribed = request.method == "PUT"
    if subscribed and row is None:
        db.add(
            IssueSubscription(
                issue_id=issue_id, user_id=user.id, workspace_id=workspace_id
            )
        )
    elif not subscribed and row is not None:
        db.delete(row)
    db.commit()
    return {"subscribed": subscribed}


@router.get(I + "/comments", response_model=list[s.CommentOut])
def comments(
    workspace_id: str,
    project_id: str,
    issue_id: str,
    db: DB,
    user: Actor,
    limit: Limit = 100,
    offset: Offset = 0,
):
    get_issue(workspace_id, project_id, issue_id, db, user)
    return db.scalars(
        select(Comment)
        .where(Comment.issue_id == issue_id)
        .order_by(Comment.created_at, Comment.id)
        .offset(offset)
        .limit(limit)
    ).all()


@router.post(I + "/comments", response_model=s.CommentOut, status_code=201)
def add_comment(
    workspace_id: str,
    project_id: str,
    issue_id: str,
    data: s.CommentCreate,
    db: DB,
    user: Actor,
):
    project = project_access(db, workspace_id, project_id, user, True)
    issue = issue_for(db, project_id, issue_id)
    mentions = set(data.mention_ids)
    for mentioned_id in mentions:
        require_assignee(db, workspace_id, mentioned_id)
    comment = Comment(issue_id=issue_id, author_id=user.id, body=data.body)
    db.add(comment)
    db.flush()
    recipients = issue_subscribers(db, project, issue) | {issue.reporter_id}
    if issue.assignee_id:
        recipients.add(issue.assignee_id)
    event(
        db,
        project,
        user,
        "issue.commented",
        f"Commented on {issue.identifier}",
        issue,
        recipients=recipients - mentions,
        event_key=f"issue:{issue.id}:commented:{comment.id}",
    )
    if mentions:
        event(
            db,
            project,
            user,
            "issue.mentioned",
            f"Mentioned you on {issue.identifier}",
            issue,
            recipients=mentions,
            event_key=f"issue:{issue.id}:mentioned:{comment.id}",
        )
    db.commit()
    return comment


@router.get(I + "/dependencies", response_model=list[str])
def dependencies(
    workspace_id: str,
    project_id: str,
    issue_id: str,
    db: DB,
    user: Actor,
    limit: Limit = 100,
    offset: Offset = 0,
):
    get_issue(workspace_id, project_id, issue_id, db, user)
    return db.scalars(
        select(Dependency.depends_on_id)
        .where(Dependency.issue_id == issue_id)
        .order_by(Dependency.depends_on_id)
        .limit(limit)
        .offset(offset)
    ).all()


@router.post(I + "/dependencies", status_code=201)
def add_dependency(
    workspace_id: str,
    project_id: str,
    issue_id: str,
    data: s.DependencyInput,
    db: DB,
    user: Actor,
):
    project = project_access(db, workspace_id, project_id, user, True)
    issue = issue_for(db, project_id, issue_id)
    target = issue_for(db, project_id, data.depends_on_id)
    if db.get(Dependency, (issue_id, target.id)):
        raise HTTPException(409, "Dependency already exists")
    # The project lock prevents concurrent requests inserting opposite edges.
    edges = db.execute(
        select(Dependency.issue_id, Dependency.depends_on_id)
        .join(Issue, Issue.id == Dependency.issue_id)
        .where(Issue.project_id == project_id)
    )
    graph: dict[str, list[str]] = defaultdict(list)
    for source, dest in edges:
        graph[source].append(dest)
    todo, seen = [target.id], set()
    while todo:
        node = todo.pop()
        if node == issue_id:
            raise HTTPException(422, "Dependency would form a cycle")
        if node not in seen:
            seen.add(node)
            todo.extend(graph[node])
    db.add(Dependency(issue_id=issue_id, depends_on_id=target.id))
    event(
        db,
        project,
        user,
        "issue.linked",
        f"{issue.identifier} depends on {target.identifier}",
        issue,
    )
    db.commit()
    return {"depends_on_id": target.id}


@router.delete(I + "/dependencies/{depends_on_id}", status_code=204)
def unlink(
    workspace_id: str,
    project_id: str,
    issue_id: str,
    depends_on_id: str,
    db: DB,
    user: Actor,
):
    project = project_access(db, workspace_id, project_id, user, True)
    issue = issue_for(db, project_id, issue_id)
    link = db.get(Dependency, (issue.id, depends_on_id))
    if not link:
        raise HTTPException(404, "Dependency not found")
    db.delete(link)
    event(
        db,
        project,
        user,
        "issue.unlinked",
        f"Removed dependency from {issue.identifier}",
        issue,
    )
    db.commit()


@router.get(P + "/sprints", response_model=list[s.SprintOut])
def sprints(
    workspace_id: str,
    project_id: str,
    db: DB,
    user: Actor,
    limit: Limit = 100,
    offset: Offset = 0,
):
    project_access(db, workspace_id, project_id, user)
    return db.scalars(
        select(Sprint)
        .where(Sprint.project_id == project_id)
        .order_by(Sprint.start_date.desc(), Sprint.id)
        .limit(limit)
        .offset(offset)
    ).all()


@router.post(P + "/sprints", response_model=s.SprintOut, status_code=201)
def add_sprint(
    workspace_id: str, project_id: str, data: s.SprintInput, db: DB, user: Actor
):
    project = project_access(db, workspace_id, project_id, user, True)
    sprint = Sprint(project_id=project_id, **data.model_dump())
    db.add(sprint)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Sprint name is already in use") from None
    event(
        db,
        project,
        user,
        "sprint.created",
        f"Planned {sprint.name}",
        recipients={project.owner_id},
        event_key=f"sprint:{sprint.id}:created:planned",
    )
    db.commit()
    return sprint


@router.patch(P + "/sprints/{sprint_id}", response_model=s.SprintOut)
def transition_sprint(
    workspace_id: str,
    project_id: str,
    sprint_id: str,
    data: s.SprintPatch,
    db: DB,
    user: Actor,
):
    project = project_access(db, workspace_id, project_id, user, True)
    sprint = db.scalar(
        select(Sprint).where(Sprint.id == sprint_id, Sprint.project_id == project_id)
    )
    if not sprint:
        raise HTTPException(404, "Sprint not found")
    if (sprint.status, data.status) not in {
        ("planned", "active"),
        ("active", "completed"),
    }:
        raise HTTPException(409, "Invalid sprint transition")
    participants = {project.owner_id}
    for assignee, reporter in db.execute(
        select(Issue.assignee_id, Issue.reporter_id)
        .where(
            Issue.project_id == project_id,
            Issue.sprint_id == sprint_id,
            ~Issue.archived,
        )
        .distinct()
    ):
        participants.add(reporter)
        if assignee:
            participants.add(assignee)
    if data.status == "active":
        if db.scalar(
            select(Sprint.id).where(
                Sprint.project_id == project_id, Sprint.status == "active"
            )
        ):
            raise HTTPException(409, "Complete the active sprint first")
    else:
        record_sprint_completion(db, project, sprint)
    sprint.status = data.status
    event(
        db,
        project,
        user,
        "sprint.updated",
        f"{sprint.name} is {sprint.status}",
        recipients=participants,
        event_key=f"sprint:{sprint.id}:updated:{sprint.status}",
    )
    db.commit()
    return sprint


def record_sprint_completion(db: Session, project: Project, sprint: Sprint) -> None:
    at = now()
    scope = (
        Issue.sprint_id == sprint.id,
        Issue.project_id == project.id,
        ~Issue.archived,
    )
    total, done, estimate, done_estimate = db.execute(
        select(
            func.count(),
            func.count(case((Issue.status == "done", 1))),
            func.coalesce(func.sum(Issue.estimate), 0),
            func.coalesce(
                func.sum(case((Issue.status == "done", Issue.estimate), else_=0)), 0
            ),
        ).where(*scope)
    ).one()
    db.add(
        EngineeringEvent(
            workspace_id=project.workspace_id,
            project_id=project.id,
            entity_id=sprint.id,
            kind="sprint_completed",
            previous="active",
            state="completed",
            occurred_at=at,
            measures={
                "issues": total,
                "done": done,
                "estimate": estimate,
                "done_estimate": done_estimate,
            },
        )
    )
    unfinished = Issue.status.not_in(["done", "cancelled"])
    db.execute(
        insert(EngineeringEvent).from_select(
            [
                "workspace_id",
                "project_id",
                "entity_id",
                "kind",
                "previous",
                "state",
                "occurred_at",
                "measures",
            ],
            select(
                literal(project.workspace_id),
                literal(project.id),
                Issue.id,
                literal("issue_status"),
                Issue.status,
                literal("backlog"),
                literal(at),
                literal({}, type_=JSON),
            ).where(*scope, unfinished, Issue.status != "backlog"),
        )
    )
    db.execute(
        update(Issue)
        .where(*scope, unfinished)
        .values(sprint_id=None, status="backlog", version=Issue.version + 1)
    )


@router.get(P + "/sprints/{sprint_id}/progress")
def sprint_progress(
    workspace_id: str, project_id: str, sprint_id: str, db: DB, user: Actor
):
    project_access(db, workspace_id, project_id, user)
    sprint = db.scalar(
        select(Sprint).where(Sprint.id == sprint_id, Sprint.project_id == project_id)
    )
    if not sprint:
        raise HTTPException(404, "Sprint not found")
    rows = db.execute(
        select(Issue.status, func.count(), func.sum(Issue.estimate))
        .where(Issue.sprint_id == sprint_id, ~Issue.archived)
        .group_by(Issue.status)
    )
    counts = {status: (count, points) for status, count, points in rows}
    return {
        "issues": sum(c for c, _ in counts.values()),
        "completed": counts.get("done", (0, 0))[0],
        "estimate": sum(p for _, p in counts.values()),
        "completed_estimate": counts.get("done", (0, 0))[1],
    }


@router.get(P + "/activity", response_model=list[s.ActivityOut])
def project_activity(
    workspace_id: str,
    project_id: str,
    db: DB,
    user: Actor,
    limit: Limit = 50,
    offset: Offset = 0,
    issue_id: str | None = None,
):
    project_access(db, workspace_id, project_id, user)
    query = select(Activity).where(Activity.project_id == project_id)
    if issue_id:
        query = query.where(Activity.issue_id == issue_id)
    return db.scalars(
        query.order_by(Activity.created_at.desc(), Activity.id)
        .offset(offset)
        .limit(limit)
    ).all()


@router.get("/my-work", response_model=list[s.AssignedIssue])
def my_work(
    workspace_id: str,
    db: DB,
    user: Actor,
    status: s.Status | None = None,
    limit: Limit = 25,
    offset: Offset = 0,
):
    require_member(workspace_id, db, user)
    query = (
        select(
            Issue.id,
            Issue.project_id,
            Project.name.label("project_name"),
            Issue.identifier,
            Issue.title,
            Issue.status,
            Issue.priority,
            Issue.due_date,
        )
        .join(Project)
        .where(
            Project.workspace_id == workspace_id,
            Project.status != "archived",
            ~Issue.archived,
            Issue.assignee_id == user.id,
            Issue.status == status
            if status
            else Issue.status.not_in(["done", "cancelled"]),
        )
        .order_by(Issue.due_date.asc().nulls_last(), Issue.updated_at.desc(), Issue.id)
        .limit(limit)
        .offset(offset)
    )
    return [s.AssignedIssue.model_validate(row) for row in db.execute(query).mappings()]


@router.get("/dashboard")
def dashboard(
    workspace_id: str,
    db: DB,
    user: Actor,
    project_id: str | None = None,
    start: date | None = None,
    end: date | None = None,
):
    from datetime import timedelta

    require_member(workspace_id, db, user)
    check_dates(start, end)
    scope = [Project.workspace_id == workspace_id, Project.status != "archived"]
    if project_id:
        project_access(db, workspace_id, project_id, user)
        scope.append(Project.id == project_id)
    from fastapi.encoders import jsonable_encoder

    from . import cache
    from .collab_models import TimelineEvent

    # Every work write appends its activity in the same transaction. The committed
    # revision changes the key, so stale entries cannot survive an acknowledged edit.
    revision = (
        db.scalar(
            select(func.max(TimelineEvent.id)).where(
                TimelineEvent.workspace_id == workspace_id
            )
        )
        or 0
    )
    cache_key = cache.dashboard_key(
        workspace_id,
        user.id,
        revision,
        {
            "project": project_id,
            "start": str(start),
            "end": str(end),
        },
    )
    cached = cache.get_json(cache_key)
    if cached is not None:
        return cached
    filters = [*scope, ~Issue.archived]
    if start:
        filters.append(Issue.created_at >= start)
    if end:
        if end == date.max:
            raise HTTPException(422, "End date out of range")
        filters.append(Issue.created_at < end + timedelta(days=1))
    is_open = Issue.status.not_in(["done", "cancelled"])
    today = now().date()
    query = (
        select(
            Issue.status,
            func.count(),
            func.sum(case((Issue.assignee_id == user.id, 1), else_=0)),
            func.sum(case((Issue.due_date < today, 1), else_=0)),
        )
        .join(Project)
        .where(*filters)
        .group_by(Issue.status)
    )
    counts: dict[str, int] = {}
    assigned, overdue, opened = 0, 0, 0
    for status, count, mine, late in db.execute(query):
        counts[status] = count
        if status not in {"done", "cancelled"}:
            assigned += mine
            overdue += late
            opened += count
    activity = db.scalars(
        select(Activity)
        .join(Project)
        .where(*scope)
        .order_by(Activity.created_at.desc(), Activity.id)
        .limit(12)
    )
    deadlines = db.scalars(
        select(Issue)
        .join(Project)
        .where(*filters, is_open, Issue.due_date >= today)
        .order_by(Issue.due_date, Issue.id)
        .limit(10)
    )
    assigned_issues = db.scalars(
        select(Issue)
        .join(Project)
        .where(
            *scope,
            ~Issue.archived,
            Issue.assignee_id == user.id,
            is_open,
        )
        .order_by(
            Issue.due_date.asc().nulls_last(),
            Issue.updated_at.desc(),
            Issue.id,
        )
        .limit(8)
    )
    project_progress = db.execute(
        select(
            Project.id,
            Project.name,
            Project.key,
            func.count(Issue.id),
            func.coalesce(func.sum(case((Issue.status == "done", 1), else_=0)), 0),
        )
        .select_from(Project)
        .outerjoin(Issue, (Issue.project_id == Project.id) & ~Issue.archived)
        .where(*scope, Project.status == "active")
        .group_by(Project.id)
        .order_by(Project.updated_at.desc(), Project.id)
        .limit(6)
    )
    active_sprints = db.execute(
        select(
            Sprint.id,
            Sprint.project_id,
            Project.name,
            Project.key,
            Sprint.name,
            Sprint.goal,
            Sprint.start_date,
            Sprint.end_date,
        )
        .join(Project, Project.id == Sprint.project_id)
        .where(*scope, Sprint.status == "active")
        .order_by(Sprint.end_date, Sprint.id)
        .limit(4)
    )
    active = db.scalar(
        select(func.count(Project.id)).where(*scope, Project.status == "active")
    )
    result = {
        "active_projects": active,
        "open_issues": opened,
        "completed_issues": counts.get("done", 0),
        "overdue_issues": overdue,
        "assigned_to_me": assigned,
        "status_counts": counts,
        "recent_activity": [s.ActivityOut.model_validate(a) for a in activity],
        "upcoming_deadlines": [s.IssueOut.model_validate(i) for i in deadlines],
        "assigned_issues": [s.IssueOut.model_validate(i) for i in assigned_issues],
        "project_progress": [
            {
                "id": project_id,
                "name": name,
                "key": key,
                "issue_count": issue_count,
                "completed_count": completed_count,
            }
            for project_id, name, key, issue_count, completed_count in project_progress
        ],
        "active_sprints": [
            {
                "id": sprint_id,
                "project_id": project_id,
                "project_name": project_name,
                "project_key": project_key,
                "name": name,
                "goal": goal,
                "start_date": sprint_start,
                "end_date": sprint_end,
            }
            for (
                sprint_id,
                project_id,
                project_name,
                project_key,
                name,
                goal,
                sprint_start,
                sprint_end,
            ) in active_sprints
        ],
    }
    cache.put_json(cache_key, jsonable_encoder(result))
    return result
