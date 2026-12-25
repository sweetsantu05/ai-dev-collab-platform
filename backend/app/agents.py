"""One bounded provider proposal, followed by a server-authorized tool call."""

import time
from typing import Annotated, Any, cast
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import (
    BaseModel,
    ConfigDict,
    StringConstraints,
    TypeAdapter,
    ValidationError,
)
from sqlalchemy.orm import Session

from . import tools as controlled_tools
from . import work
from .ai_provider import ProviderError
from .auth import User, current_user, require_member, throttle
from .collab import record_activity
from .db import get_db
from .intel import checked_provider
from .observability import ai_agent_invocations, ai_agent_planner_seconds

router = APIRouter(
    prefix="/workspaces/{workspace_id}/intel/agents", tags=["Controlled agents"]
)
DB = Annotated[Session, Depends(get_db)]
Actor = Annotated[User, Depends(current_user)]
Task = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=2, max_length=300)
]


class Plan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    task: Task
    project_id: UUID | None = None
    allow_external: bool = False


@router.post("/invoke")
def invoke(workspace_id: str, body: Plan, request: Request, db: DB, user: Actor):
    require_member(workspace_id, db, user)
    throttle(request, db, "agent:" + user.id, 60)
    if body.project_id:
        work.project_access(db, workspace_id, str(body.project_id), user)
    service = checked_provider(body.allow_external, body.task)
    started = time.monotonic()
    try:
        proposal = service.propose_tool(
            body.task, str(body.project_id) if body.project_id else None
        )
    except ProviderError as exc:
        ai_agent_invocations.labels(service.name, "provider_error").inc()
        raise HTTPException(503, str(exc)) from exc
    finally:
        ai_agent_planner_seconds.labels(service.name).observe(
            time.monotonic() - started
        )
    try:
        if "name" in proposal.arguments:
            ai_agent_invocations.labels(service.name, "rejected").inc()
            raise HTTPException(422, "Provider proposed invalid tool arguments")
        call: (
            controlled_tools.SourceSearch
            | controlled_tools.ProjectLookup
            | controlled_tools.IssueLookup
            | controlled_tools.IssueDraft
        ) = TypeAdapter(cast(Any, controlled_tools.Call)).validate_python(
            {**proposal.arguments, "name": proposal.name}
        )
    except (ValidationError, TypeError):
        ai_agent_invocations.labels(service.name, "rejected").inc()
        raise HTTPException(422, "Provider proposed invalid tool arguments") from None
    if body.project_id:
        if getattr(call, "project_id", None) != body.project_id:
            ai_agent_invocations.labels(service.name, "rejected").inc()
            raise HTTPException(422, "Tool proposal changed the selected project")
    elif isinstance(
        call,
        (
            controlled_tools.ProjectLookup,
            controlled_tools.IssueLookup,
            controlled_tools.IssueDraft,
        ),
    ) or (isinstance(call, controlled_tools.SourceSearch) and call.project_id):
        ai_agent_invocations.labels(service.name, "rejected").inc()
        raise HTTPException(422, "Select a project before using this tool")
    try:
        result = controlled_tools.invoke(workspace_id, call, request, db, user)
    except HTTPException:
        ai_agent_invocations.labels(service.name, "rejected").inc()
        raise
    ai_agent_invocations.labels(service.name, "success").inc()
    record_activity(
        db, workspace_id, user.id, "agent.invoked", "Used one controlled agent tool"
    )
    db.commit()
    return {
        "provider": service.name,
        "tool": call.name,
        "max_calls": 1,
        "result": result,
    }
