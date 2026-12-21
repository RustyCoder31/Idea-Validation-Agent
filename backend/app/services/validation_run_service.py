from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError, ValidationRuleError
from app.models.project import ProjectStatus
from app.models.validation_run import ValidationRun, ValidationRunStatus
from app.models.workflow_event import WorkflowEvent
from app.models.workspace_member import WorkspaceRole
from app.repositories.project_repository import ProjectRepository
from app.repositories.validation_run_repository import ValidationRunRepository
from app.services.workspace_service import WorkspaceService

MAX_ALLOWED_LEADS = 300
WRITE_ROLES = {WorkspaceRole.OWNER, WorkspaceRole.ADMIN, WorkspaceRole.MEMBER}

ALLOWED_TRANSITIONS: dict[ValidationRunStatus, set[ValidationRunStatus]] = {
    ValidationRunStatus.PENDING: {
        ValidationRunStatus.RUNNING,
        ValidationRunStatus.CANCELLED,
        ValidationRunStatus.FAILED,
    },
    ValidationRunStatus.RUNNING: {
        ValidationRunStatus.COMPLETED,
        ValidationRunStatus.FAILED,
        ValidationRunStatus.CANCELLED,
    },
    ValidationRunStatus.COMPLETED: set(),
    ValidationRunStatus.FAILED: set(),
    ValidationRunStatus.CANCELLED: set(),
}

EDITABLE_CONFIG_STATUSES = {
    ValidationRunStatus.PENDING,
    ValidationRunStatus.RUNNING,
}


class ValidationRunService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.runs = ValidationRunRepository(db)
        self.projects = ProjectRepository(db)
        self.workspace_service = WorkspaceService(db)

    def _validate_configuration_rules(self, config_data: dict[str, Any]) -> None:
        max_leads = config_data.get("max_lead_quantity")
        if max_leads is not None and not (1 <= int(max_leads) <= MAX_ALLOWED_LEADS):
            raise ValidationRuleError(
                f"max_lead_quantity must be between 1 and {MAX_ALLOWED_LEADS}."
            )

    def create_run(
        self,
        *,
        workspace_id: UUID,
        actor_user_id: UUID,
        project_id: UUID,
        config_data: dict[str, Any],
    ) -> ValidationRun:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=actor_user_id,
            allowed_roles=WRITE_ROLES,
        )
        project = self.projects.get_by_id(workspace_id, project_id)
        if project is None:
            raise NotFoundError("Project not found.")
        if project.status == ProjectStatus.ARCHIVED:
            raise ConflictError("Cannot start a validation run on an archived project.")

        self._validate_configuration_rules(config_data)
        run_number = self.runs.get_next_run_number(workspace_id, project_id)
        run = self.runs.create(
            workspace_id=workspace_id,
            project_id=project_id,
            run_number=run_number,
            config_data=config_data,
        )
        self.db.add(
            WorkflowEvent(
                workspace_id=workspace_id,
                validation_run_id=run.id,
                event_type="run.created",
                from_status=None,
                to_status=ValidationRunStatus.PENDING,
                metadata_json={"run_number": run_number},
            )
        )
        self.db.commit()
        return run

    def get_run(
        self,
        *,
        workspace_id: UUID,
        user_id: UUID,
        run_id: UUID,
    ) -> ValidationRun:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=user_id,
        )
        run = self.runs.get_by_id(workspace_id, run_id)
        if run is None:
            raise NotFoundError("Validation run not found.")
        return run

    def list_runs(
        self,
        *,
        workspace_id: UUID,
        user_id: UUID,
        project_id: UUID | None = None,
        status: ValidationRunStatus | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[ValidationRun], int]:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=user_id,
        )
        return self.runs.list_by_workspace(
            workspace_id,
            project_id=project_id,
            status=status,
            limit=limit,
            offset=offset,
        )

    def update_configuration(
        self,
        *,
        workspace_id: UUID,
        actor_user_id: UUID,
        run_id: UUID,
        **fields: object,
    ) -> ValidationRun:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=actor_user_id,
            allowed_roles=WRITE_ROLES,
        )
        run = self.runs.get_by_id(workspace_id, run_id)
        if run is None or run.configuration is None:
            raise NotFoundError("Validation run configuration not found.")

        if ValidationRunStatus(run.status) not in EDITABLE_CONFIG_STATUSES:
            raise ConflictError(
                f"Cannot modify run configuration while run is in '{run.status}' state."
            )

        self._validate_configuration_rules(fields)
        self.runs.update_configuration(run.configuration, **fields)
        self.db.commit()
        return run

    def transition_status(
        self,
        *,
        workspace_id: UUID,
        run_id: UUID,
        target_status: ValidationRunStatus,
        metadata: dict[str, Any] | None = None,
    ) -> ValidationRun:
        run = self.runs.get_by_id(workspace_id, run_id)
        if run is None:
            raise NotFoundError("Validation run not found.")

        current = ValidationRunStatus(run.status)
        if target_status not in ALLOWED_TRANSITIONS.get(current, set()):
            raise ConflictError(
                f"Invalid state transition from '{current.value}' to '{target_status.value}'."
            )

        now = datetime.now(UTC)
        run.status = target_status
        if run.started_at is None and target_status == ValidationRunStatus.RUNNING:
            run.started_at = now
        if target_status in {
            ValidationRunStatus.COMPLETED,
            ValidationRunStatus.FAILED,
            ValidationRunStatus.CANCELLED,
        }:
            run.completed_at = now

        self.db.add(
            WorkflowEvent(
                workspace_id=workspace_id,
                validation_run_id=run.id,
                event_type="run.status_changed",
                from_status=current.value,
                to_status=target_status.value,
                metadata_json=metadata or {},
            )
        )
        self.db.commit()
        return run
