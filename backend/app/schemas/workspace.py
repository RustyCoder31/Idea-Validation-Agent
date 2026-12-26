from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.models.workspace_member import MembershipStatus, WorkspaceRole
from app.schemas.common import BaseSchema, IDTimestampMixin, PaginatedResponse
from app.schemas.user import UserSummary


class WorkspaceCreate(BaseSchema):
    name: str = Field(min_length=2, max_length=120)
    slug: str = Field(
        min_length=2, max_length=80, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$"
    )


class WorkspaceUpdate(BaseSchema):
    name: str | None = Field(default=None, min_length=2, max_length=120)


class WorkspaceMemberCreate(BaseSchema):
    user_id: UUID
    role: WorkspaceRole = WorkspaceRole.MEMBER


class WorkspaceMemberUpdate(BaseSchema):
    role: WorkspaceRole | None = None
    status: MembershipStatus | None = None


class WorkspaceMemberResponse(BaseSchema):
    id: UUID
    workspace_id: UUID
    user_id: UUID
    role: WorkspaceRole
    status: MembershipStatus
    created_at: datetime
    user: UserSummary | None = None


class WorkspaceResponse(IDTimestampMixin):
    name: str
    slug: str


class WorkspaceDetailResponse(WorkspaceResponse):
    members: list[WorkspaceMemberResponse] = Field(default_factory=list)


class WorkspaceListResponse(PaginatedResponse[WorkspaceResponse]):
    pass
