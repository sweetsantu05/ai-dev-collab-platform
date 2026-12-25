"""An allowlisted, one-call tool boundary. Writes require a separate confirmed preview."""

from typing import Annotated, Literal, cast
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import JSON, ForeignKey, String, delete, select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.orm import Mapped, Session, mapped_column

from . import work, work_schemas
from .auth import User, current_user, now, require_member, throttle
from .collab import record_activity
from .db import Base, get_db
from .intel_models import uid
from .observability import ai_tool_confirmations
from .retrieval import retrieve

router = APIRouter(
    prefix="/workspaces/{workspace_id}/intel/tools", tags=["Controlled tools"]
)
DB = Annotated[Session, Depends(get_db)]
Actor = Annotated[User, Depends(current_user)]


class ToolPreview(Base):
    __tablename__ = "tool_previews"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"))
    payload: Mapped[dict] = mapped_column(JSON)
    expires: Mapped[int]
    version: Mapped[int] = mapped_column(default=1)
    issue_id: Mapped[str | None] = mapped_column(ForeignKey("issues.id"))


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SourceSearch(Input):
    name: Literal["search_sources"]
    query: str = Field(min_length=2, max_length=300)
    project_id: UUID | None = None


class ProjectLookup(Input):
    name: Literal["project_details"]
    project_id: UUID


class IssueLookup(Input):
    name: Literal["issue_details"]
    project_id: UUID
    issue_id: UUID


class IssueDraft(Input):
    name: Literal["draft_issue"]
    project_id: UUID
    issue: work_schemas.IssueInput


Call = Annotated[
    SourceSearch | ProjectLookup | IssueLookup | IssueDraft, Field(discriminator="name")
]


@router.get("")
def registry(workspace_id: str, db: DB, user: Actor):
    member = require_member(workspace_id, db, user)
    return {
        "can_draft": member.role != "viewer",
        "max_calls_per_request": 1,
        "recursive_calls": False,
        "tools": [
            tool.model_json_schema()
            for tool in (SourceSearch, ProjectLookup, IssueLookup, IssueDraft)
        ],
    }


@router.post("/invoke")
def invoke(workspace_id: str, body: Call, request: Request, db: DB, user: Actor):
    require_member(workspace_id, db, user, write=isinstance(body, IssueDraft))
    throttle(request, db, "tool:" + user.id, 60)
    db.execute(
        delete(ToolPreview).where(
            ToolPreview.user_id == user.id,
            ToolPreview.issue_id.is_(None),
            ToolPreview.expires <= now(),
        )
    )
    result: dict
    if isinstance(body, SourceSearch):
        if body.project_id:
            work.project_access(db, workspace_id, str(body.project_id), user)
        result = {
            "mode": "keyword",
            "sources": retrieve(
                db,
                workspace_id,
                body.query,
                project_id=str(body.project_id) if body.project_id else None,
            ),
        }
    elif isinstance(body, ProjectLookup):
        project = work.project_access(db, workspace_id, str(body.project_id), user)
        result = work_schemas.ProjectOut.model_validate(project).model_dump(mode="json")
    elif isinstance(body, IssueLookup):
        work.project_access(db, workspace_id, str(body.project_id), user)
        issue = work.issue_for(db, str(body.project_id), str(body.issue_id))
        result = work_schemas.IssueOut.model_validate(issue).model_dump(mode="json")
    else:
        project = work.project_access(
            db, workspace_id, str(body.project_id), user, True
        )
        work.validate_links(db, project, body.issue.model_dump())
        preview = ToolPreview(
            workspace_id=workspace_id,
            user_id=user.id,
            project_id=project.id,
            payload=body.issue.model_dump(mode="json"),
            expires=now() + 600,
        )
        db.add(preview)
        db.flush()
        result = {
            "preview_id": preview.id,
            "expires": preview.expires,
            "requires_confirmation": True,
            "project": project.name,
            "issue": preview.payload,
        }
    record_activity(
        db,
        workspace_id,
        user.id,
        "tool." + body.name,
        "Used controlled tool " + body.name,
    )
    db.commit()
    return result


class Confirmation(Input):
    confirmed: Literal[True]


@router.post("/previews/{preview_id}/confirm", response_model=work_schemas.IssueOut)
def confirm(
    workspace_id: str, preview_id: UUID, body: Confirmation, db: DB, user: Actor
):
    require_member(workspace_id, db, user, write=True)
    preview = db.scalar(
        select(ToolPreview)
        .where(
            ToolPreview.id == str(preview_id),
            ToolPreview.workspace_id == workspace_id,
            ToolPreview.user_id == user.id,
        )
        .with_for_update()
    )
    if preview is None:
        ai_tool_confirmations.labels("unavailable").inc()
        raise HTTPException(404, "Preview unavailable")
    project = work.project_access(db, workspace_id, preview.project_id, user, True)
    if preview.issue_id:
        ai_tool_confirmations.labels("replay").inc()
        return work.issue_for(db, project.id, preview.issue_id)
    if preview.expires <= now():
        ai_tool_confirmations.labels("expired").inc()
        raise HTTPException(410, "Preview expired. Generate a fresh preview.")
    claim = db.execute(
        update(ToolPreview)
        .where(ToolPreview.id == preview.id, ToolPreview.version == 1)
        .values(version=2)
    )
    if not cast(CursorResult, claim).rowcount:
        db.refresh(preview)
        if preview.issue_id:
            ai_tool_confirmations.labels("replay").inc()
            return work.issue_for(db, project.id, preview.issue_id)
        ai_tool_confirmations.labels("conflict").inc()
        raise HTTPException(409, "Preview changed; reload before confirming")
    issue = work.persist_issue(
        db, project, work_schemas.IssueInput.model_validate(preview.payload), user
    )
    preview.issue_id = issue.id
    record_activity(
        db,
        workspace_id,
        user.id,
        "tool.confirmed",
        "Confirmed issue draft " + issue.identifier,
    )
    db.commit()
    ai_tool_confirmations.labels("created").inc()
    return issue
