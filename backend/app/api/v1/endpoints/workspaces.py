from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.api.deps import CurrentUser, DBSession
from app.schemas.common import PaginationParams
from app.schemas.workspace import (
    WorkspaceCreate,
    WorkspaceDetailResponse,
    WorkspaceListResponse,
    WorkspaceMemberCreate,
    WorkspaceMemberResponse,
    WorkspaceResponse,
)
from app.services.workspace_service import WorkspaceService

router = APIRouter(prefix="/workspaces", tags=["Workspaces"])

@router.post("", response_model=WorkspaceDetailResponse, status_code=status.HTTP_201_CREATED)
def create_workspace(
    payload: WorkspaceCreate,
    db: DBSession,
    current_user: CurrentUser,
) -> WorkspaceDetailResponse:
    workspace = WorkspaceService(db).create_workspace(
        creator_user_id=current_user.id,
        name=payload.name,
        slug=payload.slug,
    )
    return WorkspaceDetailResponse.model_validate(workspace)

@router.get("", response_model=WorkspaceListResponse)
def list_workspaces(
    db: DBSession,
    current_user: CurrentUser,
    pagination: PaginationParams = Depends(),
) -> WorkspaceListResponse:
    items, total = WorkspaceService(db).list_user_workspaces(
        user_id=current_user.id,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return WorkspaceListResponse(
        items=[WorkspaceResponse.model_validate(w) for w in items],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )

@router.get("/{workspace_id}", response_model=WorkspaceDetailResponse)
def get_workspace(
    workspace_id: UUID,
    db: DBSession,
    current_user: CurrentUser,
) -> WorkspaceDetailResponse:
    workspace = WorkspaceService(db).get_workspace(
        workspace_id=workspace_id,
        user_id=current_user.id,
    )
    return WorkspaceDetailResponse.model_validate(workspace)

@router.get("/{workspace_id}/members", response_model=list[WorkspaceMemberResponse])
def list_workspace_members(
    workspace_id: UUID,
    db: DBSession,
    current_user: CurrentUser,
) -> list[WorkspaceMemberResponse]:
    members = WorkspaceService(db).list_members(
        workspace_id=workspace_id,
        actor_user_id=current_user.id,
    )
    return [WorkspaceMemberResponse.model_validate(m) for m in members]

@router.post(
    "/{workspace_id}/members",
    response_model=WorkspaceMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_workspace_member(
    workspace_id: UUID,
    payload: WorkspaceMemberCreate,
    db: DBSession,
    current_user: CurrentUser,
) -> WorkspaceMemberResponse:
    member = WorkspaceService(db).add_member(
        workspace_id=workspace_id,
        actor_user_id=current_user.id,
        target_user_id=payload.user_id,
        role=payload.role,
    )
    return WorkspaceMemberResponse.model_validate(member)
