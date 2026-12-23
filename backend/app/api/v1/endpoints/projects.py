from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.api.deps import ActiveMembership, CurrentUser, DBSession, require_roles
from app.models.project import ProjectStatus
from app.models.workspace_member import WorkspaceRole
from app.schemas.common import PaginationParams
from app.schemas.project import (
    ProjectCreate,
    ProjectDetailResponse,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdate,
)
from app.services.project_service import ProjectService

router = APIRouter(prefix="/projects", tags=["Projects"])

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
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=WRITER_GUARD,
)
def create_project(
    payload: ProjectCreate,
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
) -> ProjectResponse:
    project = ProjectService(db).create_project(
        workspace_id=membership.workspace_id,
        actor_user_id=current_user.id,
        name=payload.name,
        business_idea=payload.business_idea,
        industry=payload.industry,
        target_market=payload.target_market,
        problem_statement=payload.problem_statement,
    )
    return ProjectResponse.model_validate(project)

@router.get("", response_model=ProjectListResponse)
def list_projects(
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
    project_status: ProjectStatus | None = None,
    pagination: PaginationParams = Depends(),
) -> ProjectListResponse:
    items, total = ProjectService(db).list_projects(
        workspace_id=membership.workspace_id,
        user_id=current_user.id,
        status=project_status,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return ProjectListResponse(
        items=[ProjectResponse.model_validate(p) for p in items],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )

@router.get("/{project_id}", response_model=ProjectDetailResponse)
def get_project(
    project_id: UUID,
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
) -> ProjectDetailResponse:
    project = ProjectService(db).get_project(
        workspace_id=membership.workspace_id,
        user_id=current_user.id,
        project_id=project_id,
    )
    return ProjectDetailResponse.model_validate(project)

@router.patch(
    "/{project_id}",
    response_model=ProjectResponse,
    dependencies=WRITER_GUARD,
)
def update_project(
    project_id: UUID,
    payload: ProjectUpdate,
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
) -> ProjectResponse:
    project = ProjectService(db).update_project(
        workspace_id=membership.workspace_id,
        actor_user_id=current_user.id,
        project_id=project_id,
        **payload.model_dump(exclude_unset=True),
    )
    return ProjectResponse.model_validate(project)

@router.post(
    "/{project_id}/archive",
    response_model=ProjectResponse,
    dependencies=WRITER_GUARD,
)
def archive_project(
    project_id: UUID,
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
) -> ProjectResponse:
    project = ProjectService(db).archive_project(
        workspace_id=membership.workspace_id,
        actor_user_id=current_user.id,
        project_id=project_id,
    )
    return ProjectResponse.model_validate(project)
