from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.api.deps import ActiveMembership, CurrentUser, DBSession, require_roles
from app.models.lead import LeadStatus
from app.models.run_lead import RunLeadStatus
from app.models.workspace_member import WorkspaceRole
from app.schemas.common import PaginationParams
from app.schemas.lead import (
    LeadCreate,
    LeadDetailResponse,
    LeadListResponse,
    LeadResponse,
    RunLeadListResponse,
    RunLeadQualificationUpdate,
    RunLeadResponse,
)
from app.services.lead_service import LeadService

router = APIRouter(prefix="/leads", tags=["Leads"])

WRITER_GUARD = [
    Depends(
        require_roles(
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
            WorkspaceRole.MEMBER,
        )
    ),
]

@router.post(
    "",
    response_model=LeadDetailResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=WRITER_GUARD,
)
def create_or_deduplicate_lead(
    payload: LeadCreate,
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
) -> LeadDetailResponse:
    lead = LeadService(db).create_or_deduplicate_lead(
        workspace_id=membership.workspace_id,
        actor_user_id=current_user.id,
        lead_data=payload.model_dump(),
    )
    return LeadDetailResponse.model_validate(lead)

@router.get("", response_model=LeadListResponse)
def list_leads(
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
    lead_status: LeadStatus | None = None,
    pagination: PaginationParams = Depends(),
) -> LeadListResponse:
    items, total = LeadService(db).list_leads(
        workspace_id=membership.workspace_id,
        user_id=current_user.id,
        status=lead_status,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return LeadListResponse(
        items=[LeadResponse.model_validate(lead) for lead in items],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )

@router.get("/runs/{validation_run_id}", response_model=RunLeadListResponse)
def list_run_leads(
    validation_run_id: UUID,
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
    run_lead_status: RunLeadStatus | None = None,
    pagination: PaginationParams = Depends(),
) -> RunLeadListResponse:
    items, total = LeadService(db).list_run_leads(
        workspace_id=membership.workspace_id,
        user_id=current_user.id,
        validation_run_id=validation_run_id,
        status=run_lead_status,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return RunLeadListResponse(
        items=[RunLeadResponse.model_validate(rl) for rl in items],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )

@router.patch(
    "/runs/{validation_run_id}/{lead_id}/qualification",
    response_model=RunLeadResponse,
    dependencies=WRITER_GUARD,
)
def update_run_lead_qualification(
    validation_run_id: UUID,
    lead_id: UUID,
    payload: RunLeadQualificationUpdate,
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
) -> RunLeadResponse:
    run_lead = LeadService(db).update_qualification_status(
        workspace_id=membership.workspace_id,
        actor_user_id=current_user.id,
        validation_run_id=validation_run_id,
        lead_id=lead_id,
        status=payload.status,
        icp_score=payload.icp_score,
        qualification_explanation=payload.qualification_explanation,
    )
    return RunLeadResponse.model_validate(run_lead)

@router.get("/{lead_id}", response_model=LeadDetailResponse)
def get_lead(
    lead_id: UUID,
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
) -> LeadDetailResponse:
    lead = LeadService(db).get_lead(
        workspace_id=membership.workspace_id,
        user_id=current_user.id,
        lead_id=lead_id,
    )
    return LeadDetailResponse.model_validate(lead)
