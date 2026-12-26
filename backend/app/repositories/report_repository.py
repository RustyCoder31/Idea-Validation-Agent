from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.report import Report, ReportRecommendation


class ReportRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_next_version(self, workspace_id: UUID, validation_run_id: UUID) -> int:
        stmt = select(func.coalesce(func.max(Report.version), 0)).where(
            Report.workspace_id == workspace_id,
            Report.validation_run_id == validation_run_id,
        )
        current_max = self.db.scalar(stmt) or 0
        return int(current_max) + 1

    def create(
        self,
        *,
        workspace_id: UUID,
        validation_run_id: UUID,
        version: int,
        overall_outcome: str,
        recommendation: ReportRecommendation,
        findings: list[dict[str, Any]],
        evidence_references: list[dict[str, Any]],
        summary_metrics: dict[str, Any],
    ) -> Report:
        report = Report(
            workspace_id=workspace_id,
            validation_run_id=validation_run_id,
            version=version,
            overall_outcome=overall_outcome,
            recommendation=recommendation,
            findings=findings,
            evidence_references=evidence_references,
            summary_metrics=summary_metrics,
        )
        self.db.add(report)
        self.db.flush()
        return report

    def get_by_id(self, workspace_id: UUID, report_id: UUID) -> Report | None:
        stmt = select(Report).where(
            Report.workspace_id == workspace_id,
            Report.id == report_id,
        )
        return self.db.scalar(stmt)

    def list_by_workspace(
        self,
        workspace_id: UUID,
        *,
        validation_run_id: UUID | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Report], int]:
        base = select(Report).where(Report.workspace_id == workspace_id)
        if validation_run_id is not None:
            base = base.where(Report.validation_run_id == validation_run_id)

        total = self.db.scalar(select(func.count()).select_from(base.subquery())) or 0
        items = list(
            self.db.scalars(
                base.order_by(Report.version.desc(), Report.created_at.desc())
                .limit(limit)
                .offset(offset)
            )
        )
        return items, total
