from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.run_configuration import RunConfiguration
from app.models.validation_run import ValidationRun, ValidationRunStatus


class ValidationRunRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_next_run_number(self, workspace_id: UUID, project_id: UUID) -> int:
        stmt = select(func.coalesce(func.max(ValidationRun.run_number), 0)).where(
            ValidationRun.workspace_id == workspace_id,
            ValidationRun.project_id == project_id,
        )
        current_max = self.db.scalar(stmt) or 0
        return int(current_max) + 1

    def create(
        self,
        *,
        workspace_id: UUID,
        project_id: UUID,
        run_number: int,
        config_data: dict[str, Any],
    ) -> ValidationRun:
        run = ValidationRun(
            workspace_id=workspace_id,
            project_id=project_id,
            run_number=run_number,
        )
        self.db.add(run)
        self.db.flush()

        data = dict(config_data or {})
        max_leads = data.get("max_lead_quantity", 300)
        data.setdefault("lead_quantity", min(50, max_leads))

        config = RunConfiguration(
            validation_run_id=run.id,
            **data,
        )
        self.db.add(config)
        self.db.flush()
        run.configuration = config
        return run

    def get_by_id(self, workspace_id: UUID, run_id: UUID) -> ValidationRun | None:
        stmt = (
            select(ValidationRun)
            .options(selectinload(ValidationRun.configuration))
            .where(
                ValidationRun.workspace_id == workspace_id,
                ValidationRun.id == run_id,
            )
        )
        return self.db.scalar(stmt)

    def list_by_workspace(
        self,
        workspace_id: UUID,
        *,
        project_id: UUID | None = None,
        status: ValidationRunStatus | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[ValidationRun], int]:
        base = select(ValidationRun).where(ValidationRun.workspace_id == workspace_id)
        if project_id is not None:
            base = base.where(ValidationRun.project_id == project_id)
        if status is not None:
            base = base.where(ValidationRun.status == status)

        total = self.db.scalar(select(func.count()).select_from(base.subquery())) or 0
        items = list(
            self.db.scalars(
                base.order_by(ValidationRun.created_at.desc())
                .limit(limit)
                .offset(offset)
            )
        )
        return items, total

    def update_configuration(
        self,
        configuration: RunConfiguration,
        **fields: object,
    ) -> RunConfiguration:
        for key, value in fields.items():
            if value is not None:
                setattr(configuration, key, value)
        self.db.flush()
        return configuration
