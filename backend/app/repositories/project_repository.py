from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.project import Project, ProjectStatus


class ProjectRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        *,
        workspace_id: UUID,
        name: str,
        business_idea: str,
        industry: str,
        target_market: str,
        problem_statement: str | None = None,
    ) -> Project:
        project = Project(
            workspace_id=workspace_id,
            name=name,
            business_idea=business_idea,
            industry=industry,
            target_market=target_market,
            problem_statement=problem_statement,
        )
        self.db.add(project)
        self.db.flush()
        return project

    def get_by_id(self, workspace_id: UUID, project_id: UUID) -> Project | None:
        stmt = select(Project).where(
            Project.workspace_id == workspace_id,
            Project.id == project_id,
        )
        return self.db.scalar(stmt)

    def list_by_workspace(
        self,
        workspace_id: UUID,
        *,
        status: ProjectStatus | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Project], int]:
        base = select(Project).where(Project.workspace_id == workspace_id)
        if status is not None:
            base = base.where(Project.status == status)

        total = self.db.scalar(select(func.count()).select_from(base.subquery())) or 0
        items = list(
            self.db.scalars(
                base.order_by(Project.created_at.desc()).limit(limit).offset(offset)
            )
        )
        return items, total

    def update(self, project: Project, **fields: object) -> Project:
        for key, value in fields.items():
            if value is not None:
                setattr(project, key, value)
        self.db.flush()
        return project
