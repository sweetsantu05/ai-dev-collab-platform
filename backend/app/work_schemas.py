"""Types for the work API. Patch inputs distinguish explicit null from an omitted field."""

from datetime import date, datetime
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=180)
]
Description = Annotated[str, StringConstraints(max_length=20000)]
Labels = Annotated[
    list[
        Annotated[
            str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)
        ]
    ],
    Field(max_length=20),
]
Status = Literal[
    "backlog", "todo", "in_progress", "in_review", "testing", "done", "cancelled"
]
Priority = Literal["low", "medium", "high", "urgent"]
Kind = Literal["task", "bug", "feature", "improvement", "technical_debt"]
ProjectStatus = Literal["active", "planned", "on_hold", "completed", "archived"]


class Schema(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")


class ProjectInput(Schema):
    name: Name
    key: Annotated[str, StringConstraints(pattern=r"^[A-Z][A-Z0-9]{1,9}$")]
    description: Description = ""
    start_date: date | None = None
    target_date: date | None = None
    labels: Labels = Field(default_factory=list)


class ProjectOut(ProjectInput):
    id: str
    owner_id: str
    workspace_id: str
    status: ProjectStatus
    created_at: datetime
    updated_at: datetime


class ProjectPatch(Schema):
    name: Name | None = None
    description: Description | None = None
    start_date: date | None = None
    target_date: date | None = None
    owner_id: str | None = None
    status: ProjectStatus | None = None
    labels: Labels | None = None


class IssueInput(Schema):
    title: Title
    description: Description = ""
    type: Kind = "task"
    priority: Priority = "medium"
    status: Status = "backlog"
    assignee_id: str | None = None
    sprint_id: str | None = None
    parent_id: str | None = None
    labels: Labels = Field(default_factory=list)
    estimate: int = Field(0, ge=0, le=10000)
    due_date: date | None = None


class IssueOut(IssueInput):
    id: str
    project_id: str
    identifier: str
    reporter_id: str
    position: float
    version: int
    archived: bool
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class AssignedIssue(Schema):
    id: str
    project_id: str
    project_name: str
    identifier: str
    title: str
    status: Status
    priority: Priority
    due_date: date | None


class IssuePatch(Schema):
    version: int = Field(ge=1)
    title: Title | None = None
    description: Description | None = None
    priority: Priority | None = None
    type: Kind | None = None
    status: Status | None = None
    assignee_id: str | None = None
    sprint_id: str | None = None
    parent_id: str | None = None
    due_date: date | None = None
    estimate: int | None = Field(None, ge=0, le=10000)
    labels: Labels | None = None
    position: float | None = Field(None, ge=-1e14, le=1e14, allow_inf_nan=False)
    archived: bool | None = None


class IssueMove(Schema):
    version: int = Field(ge=1)
    status: Status
    before_id: str | None = None
    after_id: str | None = None

    @model_validator(mode="after")
    def one_anchor(self) -> Self:
        if self.before_id is not None and self.after_id is not None:
            raise ValueError("Choose one ordering anchor")
        return self


class SprintInput(Schema):
    name: Name
    goal: Description = ""
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def ordered_dates(self) -> Self:
        if self.end_date < self.start_date:
            raise ValueError("End date precedes start date")
        return self


class SprintOut(SprintInput):
    id: str
    project_id: str
    status: Literal["planned", "active", "completed"]


class SprintPatch(Schema):
    status: Literal["active", "completed"]


class CommentInput(Schema):
    body: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=8000)
    ]


class CommentCreate(CommentInput):
    mention_ids: list[
        Annotated[str, StringConstraints(min_length=1, max_length=36)]
    ] = Field(default_factory=list, max_length=10)


class CommentOut(CommentInput):
    id: str
    issue_id: str
    author_id: str
    created_at: datetime


class DependencyInput(Schema):
    depends_on_id: str


class ActivityOut(Schema):
    id: str
    project_id: str
    issue_id: str | None
    actor_id: str
    summary: str
    event: str
    created_at: datetime
