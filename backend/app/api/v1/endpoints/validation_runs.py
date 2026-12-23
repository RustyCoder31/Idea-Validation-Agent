from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.api.deps import ActiveMembership, CurrentUser, DBSession, require_roles
from app.models.validation_run import ValidationRunStatus
from app.models.workspace_member import WorkspaceRole
from app.schemas.common import PaginationParams
from app.schemas.validation_run import (
    RunConfigurationUpdate,
    ValidationRunCreate,
    ValidationRunDetailResponse,
    ValidationRunListResponse,
    ValidationRunResponse,
    ValidationRunStatusResponse,
)
from app.services.validation_run_service import ValidationRunService

router = APIRouter(prefix="/validation-runs", tags=["Validation Runs"])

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
    response_model=ValidationRunDetailResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=WRITER_GUARD,
)
def create_validation_run(
    payload: ValidationRunCreate,
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
) -> ValidationRunDetailResponse:
    run = ValidationRunService(db).create_run(
        workspace_id=membership.workspace_id,
        actor_user_id=current_user.id,
        project_id=payload.project_id,
        config_data=payload.configuration.model_dump(),
    )
    return ValidationRunDetailResponse.model_validate(run)

@router.get("", response_model=ValidationRunListResponse)
def list_validation_runs(
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
    project_id: UUID | None = None,
    run_status: ValidationRunStatus | None = None,
    pagination: PaginationParams = Depends(),
) -> ValidationRunListResponse:
    items, total = ValidationRunService(db).list_runs(
        workspace_id=membership.workspace_id,
        user_id=current_user.id,
        project_id=project_id,
        status=run_status,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return ValidationRunListResponse(
        items=[ValidationRunResponse.model_validate(r) for r in items],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )

@router.get("/{run_id}", response_model=ValidationRunDetailResponse)
def get_validation_run(
    run_id: UUID,
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
) -> ValidationRunDetailResponse:
    run = ValidationRunService(db).get_run(
        workspace_id=membership.workspace_id,
        user_id=current_user.id,
        run_id=run_id,
    )
    return ValidationRunDetailResponse.model_validate(run)

@router.get("/{run_id}/status", response_model=ValidationRunStatusResponse)
def get_validation_run_status(
    run_id: UUID,
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
) -> ValidationRunStatusResponse:
    run = ValidationRunService(db).get_run(
        workspace_id=membership.workspace_id,
        user_id=current_user.id,
        run_id=run_id,
    )
    return ValidationRunStatusResponse.model_validate(run)

@router.patch(
    "/{run_id}/configuration",
    response_model=ValidationRunDetailResponse,
    dependencies=WRITER_GUARD,
)
def update_validation_run_configuration(
    run_id: UUID,
    payload: RunConfigurationUpdate,
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
) -> ValidationRunDetailResponse:
    run = ValidationRunService(db).update_configuration(
        workspace_id=membership.workspace_id,
        actor_user_id=current_user.id,
        run_id=run_id,
        **payload.model_dump(exclude_unset=True),
    )
    return ValidationRunDetailResponse.model_validate(run)
