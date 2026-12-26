from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.core.auth import authenticate_dev_user
from app.db.session import get_db
from app.models.user import User
from app.models.workspace_member import WorkspaceMember, WorkspaceRole
from app.schemas.common import PaginationParams
from app.services.workspace_service import WorkspaceService

DBSession = Annotated[Session, Depends(get_db)]


def get_current_user(
    db: DBSession,
    x_user_id: Annotated[UUID | None, Header(alias="X-User-Id")] = None,
) -> User:
    return authenticate_dev_user(db, x_user_id)


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_authorized_workspace_member(
    db: DBSession,
    current_user: CurrentUser,
    x_workspace_id: Annotated[UUID | None, Header(alias="X-Workspace-Id")] = None,
) -> WorkspaceMember:
    if x_workspace_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "missing_workspace",
                "message": "Missing X-Workspace-Id header.",
            },
        )
    return WorkspaceService(db).validate_membership(
        workspace_id=x_workspace_id,
        user_id=current_user.id,
    )


ActiveMembership = Annotated[WorkspaceMember, Depends(get_authorized_workspace_member)]


def require_roles(
    *allowed_roles: WorkspaceRole,
) -> Callable[[WorkspaceMember], WorkspaceMember]:
    """Route-level role guard enforcing RBAC before endpoint execution."""

    def _guard(membership: ActiveMembership) -> WorkspaceMember:
        if WorkspaceRole(membership.role) not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "code": "forbidden",
                    "message": "Your workspace role does not permit this action.",
                },
            )
        return membership

    return _guard


Pagination = Annotated[PaginationParams, Depends()]
