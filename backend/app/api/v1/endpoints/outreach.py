from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.api.deps import ActiveMembership, CurrentUser, DBSession, require_roles
from app.models.dispatch_record import DispatchRecordStatus
from app.models.workspace_member import WorkspaceRole
from app.schemas.common import PaginationParams
from app.schemas.outreach import (
    DispatchBatchCreate,
    DispatchBatchDetailResponse,
    DispatchBatchListResponse,
    DispatchBatchResponse,
    DispatchRecordResponse,
    OutreachPlaybookResponse,
)
from app.services.outreach_service import OutreachService

router = APIRouter(prefix="/outreach", tags=["Outreach"])

DISPATCH_GUARD = [
    Depends(require_roles(WorkspaceRole.OWNER, WorkspaceRole.ADMIN)),
]

@router.get("/runs/{validation_run_id}/playbook", response_model=OutreachPlaybookResponse)
def get_run_playbook(
    validation_run_id: UUID,
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
) -> OutreachPlaybookResponse:
    playbook = OutreachService(db).get_latest_playbook(
        workspace_id=membership.workspace_id,
        user_id=current_user.id,
        validation_run_id=validation_run_id,
    )
    return OutreachPlaybookResponse.model_validate(playbook)

@router.post(
    "/batches",
    response_model=DispatchBatchDetailResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=DISPATCH_GUARD,
)
def create_dispatch_batch(
    payload: DispatchBatchCreate,
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
) -> DispatchBatchDetailResponse:
    batch = OutreachService(db).create_dispatch_batch(
        workspace_id=membership.workspace_id,
        actor_user_id=current_user.id,
        validation_run_id=payload.validation_run_id,
        outreach_playbook_id=payload.outreach_playbook_id,
        approval_id=payload.approval_id,
        channel=payload.channel,
        lead_ids=payload.lead_ids,
    )
    return _build_batch_detail(batch)

@router.get("/batches", response_model=DispatchBatchListResponse)
def list_dispatch_batches(
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
    validation_run_id: UUID | None = None,
    pagination: PaginationParams = Depends(),
) -> DispatchBatchListResponse:
    items, total = OutreachService(db).list_dispatch_batches(
        workspace_id=membership.workspace_id,
        user_id=current_user.id,
        validation_run_id=validation_run_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return DispatchBatchListResponse(
        items=[DispatchBatchResponse.model_validate(b) for b in items],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )

@router.get("/batches/{batch_id}", response_model=DispatchBatchDetailResponse)
def get_dispatch_batch_status(
    batch_id: UUID,
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
) -> DispatchBatchDetailResponse:
    batch = OutreachService(db).get_dispatch_batch(
        workspace_id=membership.workspace_id,
        user_id=current_user.id,
        batch_id=batch_id,
    )
    return _build_batch_detail(batch)

def _build_batch_detail(batch: object) -> DispatchBatchDetailResponse:
    base = DispatchBatchResponse.model_validate(batch)
    records = [DispatchRecordResponse.model_validate(r) for r in getattr(batch, "records", [])]
    sent_count = sum(1 for r in records if r.status == DispatchRecordStatus.SENT)
    failed_count = sum(1 for r in records if r.status == DispatchRecordStatus.FAILED)
    return DispatchBatchDetailResponse(
        **base.model_dump(),
        total_records=len(records),
        sent_count=sent_count,
        failed_count=failed_count,
        records=records,
    )
