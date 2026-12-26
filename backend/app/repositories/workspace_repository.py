from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.workspace import Workspace
from app.models.workspace_member import MembershipStatus, WorkspaceMember, WorkspaceRole


class WorkspaceRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, *, name: str, slug: str) -> Workspace:
        workspace = Workspace(name=name, slug=slug)
        self.db.add(workspace)
        self.db.flush()
        return workspace

    def get_by_id(self, workspace_id: UUID) -> Workspace | None:
        stmt = (
            select(Workspace)
            .options(selectinload(Workspace.members).selectinload(WorkspaceMember.user))
            .where(Workspace.id == workspace_id)
        )
        return self.db.scalar(stmt)

    def get_by_slug(self, slug: str) -> Workspace | None:
        return self.db.scalar(select(Workspace).where(Workspace.slug == slug))

    def list_for_user(
        self,
        user_id: UUID,
        *,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Workspace], int]:
        base = (
            select(Workspace)
            .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
            .where(
                WorkspaceMember.user_id == user_id,
                WorkspaceMember.status == MembershipStatus.ACTIVE,
            )
        )
        total = self.db.scalar(select(func.count()).select_from(base.subquery())) or 0
        items = list(
            self.db.scalars(
                base.order_by(Workspace.created_at.desc()).limit(limit).offset(offset)
            )
        )
        return items, total

    def update(self, workspace: Workspace, *, name: str | None = None) -> Workspace:
        if name is not None:
            workspace.name = name
        self.db.flush()
        return workspace

    def add_member(
        self,
        *,
        workspace_id: UUID,
        user_id: UUID,
        role: WorkspaceRole = WorkspaceRole.MEMBER,
        status: MembershipStatus = MembershipStatus.ACTIVE,
    ) -> WorkspaceMember:
        member = WorkspaceMember(
            workspace_id=workspace_id,
            user_id=user_id,
            role=role,
            status=status,
        )
        self.db.add(member)
        self.db.flush()
        return member

    def get_membership(
        self,
        workspace_id: UUID,
        user_id: UUID,
    ) -> WorkspaceMember | None:
        stmt = (
            select(WorkspaceMember)
            .options(selectinload(WorkspaceMember.user))
            .where(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.user_id == user_id,
            )
        )
        return self.db.scalar(stmt)

    def list_members(self, workspace_id: UUID) -> list[WorkspaceMember]:
        stmt = (
            select(WorkspaceMember)
            .options(selectinload(WorkspaceMember.user))
            .where(WorkspaceMember.workspace_id == workspace_id)
            .order_by(WorkspaceMember.created_at.asc())
        )
        return list(self.db.scalars(stmt))

    def update_membership(
        self,
        member: WorkspaceMember,
        *,
        role: WorkspaceRole | None = None,
        status: MembershipStatus | None = None,
    ) -> WorkspaceMember:
        if role is not None:
            member.role = role
        if status is not None:
            member.status = status
        self.db.flush()
        return member
