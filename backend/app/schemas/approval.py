from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.models.approval import ApprovalStage, ApprovalStatus
from app.schemas.common import BaseSchema, IDTimestampMixin, PaginatedResponse


class ApprovalDecisionRequest(BaseSchema):
    comments: str | None = Field(default=None, max_length=2000)


class ApprovalResponse(IDTimestampMixin):
    workspace_id: UUID
    validation_run_id: UUID
    approval_type: str
    artifact_type: ApprovalStage
    artifact_version: int = Field(ge=1)
    status: ApprovalStatus
    decided_by_user_id: UUID | None = None
    decided_at: datetime | None = None
    comments: str | None = None


class ApprovalDetailResponse(ApprovalResponse):
    pass


class ApprovalListResponse(PaginatedResponse[ApprovalResponse]):
    pass
