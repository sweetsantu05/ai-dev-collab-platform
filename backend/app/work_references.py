"""Validated links from work issues to known connected repository references."""

import re
from typing import Annotated, Literal
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import ForeignKey, Index, String, UniqueConstraint, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, Session, mapped_column

from .auth import User, current_user
from .db import Base, get_db
from .github_routes import Connection, connection
from .work import event, issue_for, project_access
from .work_models import Issue, uid

router = APIRouter(
    prefix="/workspaces/{workspace_id}/projects/{project_id}",
    tags=["Repository references"],
)
DB = Annotated[Session, Depends(get_db)]
Actor = Annotated[User, Depends(current_user)]


class ProjectRepository(Base):
    __tablename__ = "project_repositories"
    __table_args__ = (Index("ix_project_repositories_repository_id", "repository_id"),)

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True
    )
    repository_id: Mapped[str] = mapped_column(
        ForeignKey("github_connections.id", ondelete="CASCADE"), primary_key=True
    )


class WorkReference(Base):
    __tablename__ = "issue_repository_references"
    __table_args__ = (
        UniqueConstraint("issue_id", "repository_id", "kind", "reference"),
        Index("ix_issue_repository_reference_repo", "repository_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    issue_id: Mapped[str] = mapped_column(ForeignKey("issues.id", ondelete="CASCADE"))
    repository_id: Mapped[str] = mapped_column(
        ForeignKey("github_connections.id", ondelete="CASCADE")
    )
    kind: Mapped[str] = mapped_column(String(8))
    reference: Mapped[str] = mapped_column(String(64))


class ReferenceInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    repository_id: UUID
    kind: Literal["commit", "pull"]
    reference: str = Field(min_length=1, max_length=64)


def describe(row: WorkReference, repo: Connection) -> dict[str, str | bool]:
    internal = f"/repositories?repository={repo.id}"
    label = (
        f"Commit {row.reference[:12]}"
        if row.kind == "commit"
        else f"Pull request #{row.reference}"
    )
    external = repo.mode != "fixture"
    ref_type = "commit" if row.kind == "commit" else "pull"
    destination = (
        f"https://github.com/{quote(repo.slug, safe='/')}/{ref_type}/{quote(row.reference, safe='')}"
        if external
        else internal
    )
    return {
        "id": row.id,
        "repository": repo.slug,
        "kind": row.kind,
        "reference": row.reference,
        "label": label,
        "external": external,
        "destination": destination,
    }


@router.get("/issues/{issue_id}/repository-references")
def references(workspace_id: str, project_id: str, issue_id: str, db: DB, user: Actor):
    project_access(db, workspace_id, project_id, user)
    issue_for(db, project_id, issue_id)
    rows = db.execute(
        select(WorkReference, Connection)
        .join(Connection)
        .where(
            WorkReference.issue_id == issue_id,
            Connection.workspace_id == workspace_id,
        )
        .order_by(
            Connection.slug,
            WorkReference.kind,
            WorkReference.reference,
            WorkReference.id,
        )
        .limit(50)
    )
    return [describe(row, repo) for row, repo in rows]


@router.post("/issues/{issue_id}/repository-references", status_code=201)
def attach(
    workspace_id: str,
    project_id: str,
    issue_id: str,
    body: ReferenceInput,
    db: DB,
    user: Actor,
):
    project = project_access(db, workspace_id, project_id, user, True)
    issue = issue_for(db, project_id, issue_id)
    repo = connection(db, workspace_id, str(body.repository_id), lock=True)
    numeric = body.kind == "pull"
    pattern = r"[1-9][0-9]{0,18}" if numeric else r"[a-f0-9]{40}|[a-f0-9]{64}"
    known = repo.snapshot.get("pulls" if numeric else "commits", [])
    field = "number" if numeric else "sha"
    if not re.fullmatch(pattern, body.reference) or not any(
        str(item.get(field)) == body.reference for item in known
    ):
        raise HTTPException(
            422, "Choose a commit or pull request from the connected snapshot"
        )
    existing = db.scalar(
        select(WorkReference).where(
            WorkReference.issue_id == issue.id,
            WorkReference.repository_id == repo.id,
            WorkReference.kind == body.kind,
            WorkReference.reference == body.reference,
        )
    )
    if existing:
        return describe(existing, repo)
    if (
        len(
            db.scalars(
                select(WorkReference.id)
                .where(WorkReference.issue_id == issue.id)
                .limit(50)
            ).all()
        )
        >= 50
    ):
        raise HTTPException(422, "The issue already has 50 repository links")
    row = WorkReference(
        issue_id=issue.id,
        repository_id=repo.id,
        kind=body.kind,
        reference=body.reference,
    )
    db.add(row)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            409, "Repository reference changed; reload the issue"
        ) from exc
    event(
        db,
        project,
        user,
        "issue.repository_linked",
        f"Linked repository reference to {issue.identifier}",
        issue,
        recipients=set(),
    )
    db.commit()
    return describe(row, repo)


@router.delete(
    "/issues/{issue_id}/repository-references/{reference_id}", status_code=204
)
def detach(
    workspace_id: str,
    project_id: str,
    issue_id: str,
    reference_id: str,
    db: DB,
    user: Actor,
):
    project = project_access(db, workspace_id, project_id, user, True)
    issue = issue_for(db, project_id, issue_id)
    row = db.scalar(
        select(WorkReference)
        .join(Connection)
        .where(
            WorkReference.id == reference_id,
            WorkReference.issue_id == issue.id,
            Connection.workspace_id == workspace_id,
        )
    )
    if row is None:
        raise HTTPException(404, "Repository reference not found")
    db.delete(row)
    event(
        db,
        project,
        user,
        "issue.repository_unlinked",
        f"Removed repository reference from {issue.identifier}",
        issue,
        recipients=set(),
    )
    db.commit()
    return Response(status_code=204)


@router.get("/repository-references")
def project_repositories(workspace_id: str, project_id: str, db: DB, user: Actor):
    project_access(db, workspace_id, project_id, user)
    rows = db.execute(
        select(Connection.id, Connection.slug, Connection.mode)
        .join(WorkReference, WorkReference.repository_id == Connection.id)
        .join(Issue, WorkReference.issue_id == Issue.id)
        .where(
            Issue.project_id == project_id,
            ~Issue.archived,
            Connection.workspace_id == workspace_id,
        )
        .distinct()
        .order_by(Connection.slug, Connection.id)
        .limit(50)
    )
    return [dict(row) for row in rows.mappings()]


@router.get("/repositories")
def directly_associated_repositories(
    workspace_id: str, project_id: str, db: DB, user: Actor
):
    project_access(db, workspace_id, project_id, user)
    rows = db.execute(
        select(Connection.id, Connection.slug, Connection.mode)
        .join(ProjectRepository)
        .where(
            ProjectRepository.project_id == project_id,
            Connection.workspace_id == workspace_id,
        )
        .order_by(Connection.slug, Connection.id)
    )
    return [dict(row) for row in rows.mappings()]


@router.put("/repositories/{repository_id}", status_code=204)
def associate_repository(
    workspace_id: str, project_id: str, repository_id: UUID, db: DB, user: Actor
):
    project = project_access(db, workspace_id, project_id, user, True)
    repo = connection(db, workspace_id, str(repository_id), lock=True)
    if db.get(ProjectRepository, (project.id, repo.id)) is None:
        existing = db.scalars(
            select(ProjectRepository.repository_id)
            .where(ProjectRepository.project_id == project.id)
            .limit(50)
        ).all()
        if len(existing) == 50:
            raise HTTPException(
                422, "A project can have at most 50 connected repositories"
            )
        db.add(ProjectRepository(project_id=project.id, repository_id=repo.id))
        event(
            db,
            project,
            user,
            "repository.project_connected",
            "Connected a repository to the project",
        )
    db.commit()
    return Response(status_code=204)


@router.delete("/repositories/{repository_id}", status_code=204)
def dissociate_repository(
    workspace_id: str, project_id: str, repository_id: UUID, db: DB, user: Actor
):
    project = project_access(db, workspace_id, project_id, user, True)
    repo = connection(db, workspace_id, str(repository_id), lock=True)
    association = db.get(ProjectRepository, (project.id, repo.id))
    if association is not None:
        db.delete(association)
        event(
            db,
            project,
            user,
            "repository.project_disconnected",
            "Removed a repository from the project",
        )
    db.commit()
    return Response(status_code=204)
