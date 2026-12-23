from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.deps import ActiveMembership, CurrentUser, DBSession, require_roles
from app.models.approval import ApprovalStatus
from app.models.workspace_member import WorkspaceRole
from app.schemas.approval import (
    ApprovalDecisionRequest,
    ApprovalListResponse,
    ApprovalResponse,
)
from app.schemas.common import PaginationParams
from app.services.approval_service import ApprovalService

router = APIRouter(prefix="/approvals", tags=["Approvals"])

APPROVER_GUARD = [
    Depends(require_roles(WorkspaceRole.OWNER, WorkspaceRole.ADMIN)),
]

@router.get("", response_model=ApprovalListResponse)
def list_approvals(
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
    validation_run_id: UUID | None = None,
    approval_status: ApprovalStatus | None = ApprovalStatus.PENDING,
    pagination: PaginationParams = Depends(),
) -> ApprovalListResponse:
    items, total = ApprovalService(db).list_approvals(
        workspace_id=membership.workspace_id,
        user_id=current_user.id,
        validation_run_id=validation_run_id,
        status=approval_status,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return ApprovalListResponse(
        items=[ApprovalResponse.model_validate(a) for a in items],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )

@router.post(
    "/{approval_id}/approve",
    response_model=ApprovalResponse,
    dependencies=APPROVER_GUARD,
)
def approve_artifact(
    approval_id: UUID,
    payload: ApprovalDecisionRequest,
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
) -> ApprovalResponse:
    approval = ApprovalService(db).approve_artifact(
        workspace_id=membership.workspace_id,
        actor_user_id=current_user.id,
        approval_id=approval_id,
        comments=payload.comments,
    )
    return ApprovalResponse.model_validate(approval)

@router.post(
    "/{approval_id}/reject",
    response_model=ApprovalResponse,
    dependencies=APPROVER_GUARD,
)
def reject_artifact(
    approval_id: UUID,
    payload: ApprovalDecisionRequest,
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
) -> ApprovalResponse:
    approval = ApprovalService(db).reject_artifact(
        workspace_id=membership.workspace_id,
        actor_user_id=current_user.id,
        approval_id=approval_id,
        comments=payload.comments,
    )
    return ApprovalResponse.model_validate(approval)
