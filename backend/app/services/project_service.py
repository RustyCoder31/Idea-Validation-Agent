from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.audit_log import AuditLog
from app.models.project import Project, ProjectStatus
from app.models.workspace_member import WorkspaceRole
from app.repositories.project_repository import ProjectRepository
from app.services.workspace_service import WorkspaceService

WRITE_ROLES = {WorkspaceRole.OWNER, WorkspaceRole.ADMIN, WorkspaceRole.MEMBER}


class ProjectService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.projects = ProjectRepository(db)
        self.workspace_service = WorkspaceService(db)

    def create_project(
        self,
        *,
        workspace_id: UUID,
        actor_user_id: UUID,
        name: str,
        business_idea: str,
        industry: str,
        target_market: str,
        problem_statement: str | None = None,
    ) -> Project:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=actor_user_id,
            allowed_roles=WRITE_ROLES,
        )
        project = self.projects.create(
            workspace_id=workspace_id,
            name=name,
            business_idea=business_idea,
            industry=industry,
            target_market=target_market,
            problem_statement=problem_statement,
        )
        self.db.add(
            AuditLog(
                workspace_id=workspace_id,
                actor_user_id=actor_user_id,
                action="project.created",
                resource_type="project",
                resource_id=project.id,
                details={"name": name},
            )
        )
        self.db.commit()
        return project

    def get_project(
        self,
        *,
        workspace_id: UUID,
        user_id: UUID,
        project_id: UUID,
    ) -> Project:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=user_id,
        )
        project = self.projects.get_by_id(workspace_id, project_id)
        if project is None:
            raise NotFoundError("Project not found.")
        return project

    def list_projects(
        self,
        *,
        workspace_id: UUID,
        user_id: UUID,
        status: ProjectStatus | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Project], int]:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=user_id,
        )
        return self.projects.list_by_workspace(
            workspace_id,
            status=status,
            limit=limit,
            offset=offset,
        )

    def update_project(
        self,
        *,
        workspace_id: UUID,
        actor_user_id: UUID,
        project_id: UUID,
        **fields: object,
    ) -> Project:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=actor_user_id,
            allowed_roles=WRITE_ROLES,
        )
        project = self.projects.get_by_id(workspace_id, project_id)
        if project is None:
            raise NotFoundError("Project not found.")

        updated = self.projects.update(project, **fields)
        self.db.add(
            AuditLog(
                workspace_id=workspace_id,
                actor_user_id=actor_user_id,
                action="project.updated",
                resource_type="project",
                resource_id=project.id,
                details={k: str(v) for k, v in fields.items() if v is not None},
            )
        )
        self.db.commit()
        return updated

    def archive_project(
        self,
        *,
        workspace_id: UUID,
        actor_user_id: UUID,
        project_id: UUID,
    ) -> Project:
        return self.update_project(
            workspace_id=workspace_id,
            actor_user_id=actor_user_id,
            project_id=project_id,
            status=ProjectStatus.ARCHIVED,
        )
