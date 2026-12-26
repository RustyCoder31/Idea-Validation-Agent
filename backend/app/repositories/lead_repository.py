from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.lead import Lead, LeadStatus
from app.models.lead_source import LeadSource
from app.models.run_lead import RunLead, RunLeadStatus


class LeadRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, *, workspace_id: UUID, **fields: Any) -> Lead:
        lead = Lead(workspace_id=workspace_id, **fields)
        self.db.add(lead)
        self.db.flush()
        return lead

    def get_by_id(self, workspace_id: UUID, lead_id: UUID) -> Lead | None:
        stmt = (
            select(Lead)
            .options(selectinload(Lead.sources))
            .where(Lead.workspace_id == workspace_id, Lead.id == lead_id)
        )
        return self.db.scalar(stmt)

    def find_by_email_or_linkedin(
        self,
        workspace_id: UUID,
        *,
        email: str | None = None,
        linkedin_url: str | None = None,
    ) -> Lead | None:
        if email:
            normalized = email.strip().lower()
            lead = self.db.scalar(
                select(Lead).where(
                    Lead.workspace_id == workspace_id,
                    Lead.email_normalized == normalized,
                )
            )
            if lead is not None:
                return lead
        if linkedin_url:
            lead = self.db.scalar(
                select(Lead).where(
                    Lead.workspace_id == workspace_id,
                    Lead.linkedin_url == linkedin_url.strip(),
                )
            )
            if lead is not None:
                return lead
        return None

    def list_by_workspace(
        self,
        workspace_id: UUID,
        *,
        status: LeadStatus | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Lead], int]:
        base = select(Lead).where(Lead.workspace_id == workspace_id)
        if status is not None:
            base = base.where(Lead.status == status)

        total = self.db.scalar(select(func.count()).select_from(base.subquery())) or 0
        items = list(
            self.db.scalars(
                base.order_by(Lead.created_at.desc()).limit(limit).offset(offset)
            )
        )
        return items, total

    def update(self, lead: Lead, **fields: Any) -> Lead:
        for key, value in fields.items():
            if value is not None:
                setattr(lead, key, value)
        self.db.flush()
        return lead

    def add_source(
        self,
        *,
        workspace_id: UUID,
        lead_id: UUID,
        source_type: str,
        source_record_id: str | None = None,
        source_url: str | None = None,
        raw_payload: dict[str, Any] | None = None,
    ) -> LeadSource:
        source = LeadSource(
            workspace_id=workspace_id,
            lead_id=lead_id,
            source_type=source_type,
            source_record_id=source_record_id,
            source_url=source_url,
            raw_payload=raw_payload or {},
        )
        self.db.add(source)
        self.db.flush()
        return source

    def associate_with_run(
        self,
        *,
        workspace_id: UUID,
        validation_run_id: UUID,
        lead_id: UUID,
        lead_list_id: UUID | None = None,
        icp_score: Decimal | None = None,
        qualification_explanation: str | None = None,
        scoring_evidence: dict[str, Any] | None = None,
        status: RunLeadStatus = RunLeadStatus.DISCOVERED,
    ) -> RunLead:
        run_lead = RunLead(
            workspace_id=workspace_id,
            validation_run_id=validation_run_id,
            lead_id=lead_id,
            lead_list_id=lead_list_id,
            icp_score=icp_score,
            qualification_explanation=qualification_explanation,
            scoring_evidence=scoring_evidence or {},
            status=status,
        )
        self.db.add(run_lead)
        self.db.flush()
        return run_lead

    def get_run_lead(
        self,
        workspace_id: UUID,
        validation_run_id: UUID,
        lead_id: UUID,
    ) -> RunLead | None:
        stmt = (
            select(RunLead)
            .options(selectinload(RunLead.lead))
            .where(
                RunLead.workspace_id == workspace_id,
                RunLead.validation_run_id == validation_run_id,
                RunLead.lead_id == lead_id,
            )
        )
        return self.db.scalar(stmt)

    def list_by_run(
        self,
        workspace_id: UUID,
        validation_run_id: UUID,
        *,
        status: RunLeadStatus | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[RunLead], int]:
        base = (
            select(RunLead)
            .options(selectinload(RunLead.lead))
            .where(
                RunLead.workspace_id == workspace_id,
                RunLead.validation_run_id == validation_run_id,
            )
        )
        if status is not None:
            base = base.where(RunLead.status == status)

        total = self.db.scalar(select(func.count()).select_from(base.subquery())) or 0
        items = list(
            self.db.scalars(
                base.order_by(
                    RunLead.icp_score.desc().nulls_last(), RunLead.created_at.asc()
                )
                .limit(limit)
                .offset(offset)
            )
        )
        return items, total
