from uuid import UUID

from pydantic import Field

from app.models.project import ProjectStatus
from app.schemas.common import BaseSchema, IDTimestampMixin, PaginatedResponse


class ProjectCreate(BaseSchema):
    name: str = Field(min_length=2, max_length=160)
    business_idea: str = Field(min_length=10, max_length=4000)
    industry: str = Field(min_length=2, max_length=120)
    target_market: str = Field(min_length=2, max_length=255)
    problem_statement: str | None = Field(default=None, max_length=4000)


class ProjectUpdate(BaseSchema):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    business_idea: str | None = Field(default=None, min_length=10, max_length=4000)
    industry: str | None = Field(default=None, min_length=2, max_length=120)
    target_market: str | None = Field(default=None, min_length=2, max_length=255)
    problem_statement: str | None = Field(default=None, max_length=4000)
    status: ProjectStatus | None = None


class ProjectResponse(IDTimestampMixin):
    workspace_id: UUID
    name: str
    business_idea: str
    industry: str
    target_market: str
    problem_statement: str | None = None
    status: ProjectStatus


class ProjectDetailResponse(ProjectResponse):
    total_runs: int = 0


class ProjectListResponse(PaginatedResponse[ProjectResponse]):
    pass
