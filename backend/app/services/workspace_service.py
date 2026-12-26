from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.audit_log import AuditLog
from app.models.workspace import Workspace
from app.models.workspace_member import MembershipStatus, WorkspaceMember, WorkspaceRole
from app.repositories.user_repository import UserRepository
from app.repositories.workspace_repository import WorkspaceRepository

ADMIN_ROLES = {WorkspaceRole.OWNER, WorkspaceRole.ADMIN}


class WorkspaceService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.workspaces = WorkspaceRepository(db)
        self.users = UserRepository(db)

    def create_workspace(
        self,
        *,
        creator_user_id: UUID,
        name: str,
        slug: str,
    ) -> Workspace:
        if self.workspaces.get_by_slug(slug) is not None:
            raise ConflictError(f"Workspace slug '{slug}' is already in use.")

        workspace = self.workspaces.create(name=name, slug=slug)
        self.workspaces.add_member(
            workspace_id=workspace.id,
            user_id=creator_user_id,
            role=WorkspaceRole.OWNER,
            status=MembershipStatus.ACTIVE,
        )
        self.db.add(
            AuditLog(
                workspace_id=workspace.id,
                actor_user_id=creator_user_id,
                action="workspace.created",
                resource_type="workspace",
                resource_id=workspace.id,
                details={"name": name, "slug": slug},
            )
        )
        self.db.commit()
        return self.workspaces.get_by_id(workspace.id) or workspace

    def validate_membership(
        self,
        *,
        workspace_id: UUID,
        user_id: UUID,
        allowed_roles: set[WorkspaceRole] | None = None,
    ) -> WorkspaceMember:
        member = self.workspaces.get_membership(workspace_id, user_id)
        if member is None or member.status != MembershipStatus.ACTIVE:
            raise ForbiddenError("You do not have active membership in this workspace.")

        if (
            allowed_roles is not None
            and WorkspaceRole(member.role) not in allowed_roles
        ):
            raise ForbiddenError("Your workspace role does not permit this action.")

        return member

    def get_workspace(self, *, workspace_id: UUID, user_id: UUID) -> Workspace:
        self.validate_membership(workspace_id=workspace_id, user_id=user_id)
        workspace = self.workspaces.get_by_id(workspace_id)
        if workspace is None:
            raise NotFoundError("Workspace not found.")
        return workspace

    def list_user_workspaces(
        self,
        *,
        user_id: UUID,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Workspace], int]:
        return self.workspaces.list_for_user(user_id, limit=limit, offset=offset)

    def list_members(
        self,
        *,
        workspace_id: UUID,
        actor_user_id: UUID,
    ) -> list[WorkspaceMember]:
        self.validate_membership(workspace_id=workspace_id, user_id=actor_user_id)
        return self.workspaces.list_members(workspace_id)

    def add_member(
        self,
        *,
        workspace_id: UUID,
        actor_user_id: UUID,
        target_user_id: UUID,
        role: WorkspaceRole = WorkspaceRole.MEMBER,
    ) -> WorkspaceMember:
        self.validate_membership(
            workspace_id=workspace_id,
            user_id=actor_user_id,
            allowed_roles=ADMIN_ROLES,
        )
        if self.users.get_by_id(target_user_id) is None:
            raise NotFoundError("Target user not found.")

        existing = self.workspaces.get_membership(workspace_id, target_user_id)
        if existing is not None:
            raise ConflictError(
                "User already has a membership record in this workspace."
            )

        member = self.workspaces.add_member(
            workspace_id=workspace_id,
            user_id=target_user_id,
            role=role,
            status=MembershipStatus.ACTIVE,
        )
        self.db.add(
            AuditLog(
                workspace_id=workspace_id,
                actor_user_id=actor_user_id,
                action="workspace.member_added",
                resource_type="workspace_member",
                resource_id=member.id,
                details={"target_user_id": str(target_user_id), "role": role.value},
            )
        )
        self.db.commit()
        return member

    def update_member(
        self,
        *,
        workspace_id: UUID,
        actor_user_id: UUID,
        target_user_id: UUID,
        role: WorkspaceRole | None = None,
        status: MembershipStatus | None = None,
    ) -> WorkspaceMember:
        self.validate_membership(
            workspace_id=workspace_id,
            user_id=actor_user_id,
            allowed_roles=ADMIN_ROLES,
        )
        member = self.workspaces.get_membership(workspace_id, target_user_id)
        if member is None:
            raise NotFoundError("Workspace membership not found.")

        updated = self.workspaces.update_membership(member, role=role, status=status)
        self.db.add(
            AuditLog(
                workspace_id=workspace_id,
                actor_user_id=actor_user_id,
                action="workspace.member_updated",
                resource_type="workspace_member",
                resource_id=member.id,
                details={
                    "target_user_id": str(target_user_id),
                    "role": updated.role,
                    "status": updated.status,
                },
            )
        )
        self.db.commit()
        return updated
