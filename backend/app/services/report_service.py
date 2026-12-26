from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.audit_log import AuditLog
from app.models.report import Report, ReportRecommendation
from app.repositories.report_repository import ReportRepository
from app.repositories.validation_run_repository import ValidationRunRepository
from app.services.workspace_service import WorkspaceService


class ReportService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.reports = ReportRepository(db)
        self.runs = ValidationRunRepository(db)
        self.workspace_service = WorkspaceService(db)

    def create_report(
        self,
        *,
        workspace_id: UUID,
        validation_run_id: UUID,
        overall_outcome: str,
        recommendation: ReportRecommendation,
        findings: list[dict[str, Any]],
        evidence_references: list[dict[str, Any]],
        summary_metrics: dict[str, Any],
        actor_user_id: UUID | None = None,
    ) -> Report:
        if self.runs.get_by_id(workspace_id, validation_run_id) is None:
            raise NotFoundError("Validation run not found.")

        version = self.reports.get_next_version(workspace_id, validation_run_id)
        report = self.reports.create(
            workspace_id=workspace_id,
            validation_run_id=validation_run_id,
            version=version,
            overall_outcome=overall_outcome,
            recommendation=recommendation,
            findings=findings,
            evidence_references=evidence_references,
            summary_metrics=summary_metrics,
        )
        self.db.add(
            AuditLog(
                workspace_id=workspace_id,
                actor_user_id=actor_user_id,
                action="report.generated",
                resource_type="report",
                resource_id=report.id,
                details={
                    "validation_run_id": str(validation_run_id),
                    "version": version,
                    "recommendation": recommendation.value,
                },
            )
        )
        self.db.commit()
        return report

    def get_report(
        self,
        *,
        workspace_id: UUID,
        user_id: UUID,
        report_id: UUID,
    ) -> Report:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=user_id,
        )
        report = self.reports.get_by_id(workspace_id, report_id)
        if report is None:
            raise NotFoundError("Report not found.")
        return report

    def list_reports(
        self,
        *,
        workspace_id: UUID,
        user_id: UUID,
        validation_run_id: UUID | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Report], int]:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=user_id,
        )
        return self.reports.list_by_workspace(
            workspace_id,
            validation_run_id=validation_run_id,
            limit=limit,
            offset=offset,
        )
