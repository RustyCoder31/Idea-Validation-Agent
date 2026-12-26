from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError, ValidationRuleError
from app.models.audit_log import AuditLog
from app.models.lead import Lead, LeadStatus
from app.models.run_lead import RunLead, RunLeadStatus
from app.models.workspace_member import WorkspaceRole
from app.repositories.lead_repository import LeadRepository
from app.repositories.validation_run_repository import ValidationRunRepository
from app.services.workspace_service import WorkspaceService

WRITE_ROLES = {WorkspaceRole.OWNER, WorkspaceRole.ADMIN, WorkspaceRole.MEMBER}


class LeadService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.leads = LeadRepository(db)
        self.runs = ValidationRunRepository(db)
        self.workspace_service = WorkspaceService(db)

    def create_or_deduplicate_lead(
        self,
        *,
        workspace_id: UUID,
        actor_user_id: UUID,
        lead_data: dict[str, Any],
        source_type: str | None = None,
        source_record_id: str | None = None,
        source_url: str | None = None,
        raw_payload: dict[str, Any] | None = None,
    ) -> Lead:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=actor_user_id,
            allowed_roles=WRITE_ROLES,
        )
        existing = self.leads.find_by_email_or_linkedin(
            workspace_id,
            email=lead_data.get("email"),
            linkedin_url=lead_data.get("linkedin_url"),
        )
        if existing is not None:
            lead = existing
        else:
            lead = self.leads.create(workspace_id=workspace_id, **lead_data)

        if source_type is not None:
            self.leads.add_source(
                workspace_id=workspace_id,
                lead_id=lead.id,
                source_type=source_type,
                source_record_id=source_record_id,
                source_url=source_url,
                raw_payload=raw_payload,
            )

        self.db.commit()
        return self.leads.get_by_id(workspace_id, lead.id) or lead

    def get_lead(
        self,
        *,
        workspace_id: UUID,
        user_id: UUID,
        lead_id: UUID,
    ) -> Lead:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=user_id,
        )
        lead = self.leads.get_by_id(workspace_id, lead_id)
        if lead is None:
            raise NotFoundError("Lead not found.")
        return lead

    def list_leads(
        self,
        *,
        workspace_id: UUID,
        user_id: UUID,
        status: LeadStatus | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Lead], int]:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=user_id,
        )
        return self.leads.list_by_workspace(
            workspace_id,
            status=status,
            limit=limit,
            offset=offset,
        )

    def associate_lead_with_run(
        self,
        *,
        workspace_id: UUID,
        actor_user_id: UUID,
        validation_run_id: UUID,
        lead_id: UUID,
        lead_list_id: UUID | None = None,
        icp_score: Decimal | None = None,
        qualification_explanation: str | None = None,
        scoring_evidence: dict[str, Any] | None = None,
        status: RunLeadStatus = RunLeadStatus.DISCOVERED,
    ) -> RunLead:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=actor_user_id,
            allowed_roles=WRITE_ROLES,
        )
        run = self.runs.get_by_id(workspace_id, validation_run_id)
        if run is None:
            raise NotFoundError("Validation run not found.")

        lead = self.leads.get_by_id(workspace_id, lead_id)
        if lead is None:
            raise NotFoundError("Lead not found.")
        if lead.status == LeadStatus.OPTED_OUT:
            raise ConflictError(
                "Cannot associate an opted-out lead with a validation run."
            )

        if (
            self.leads.get_run_lead(workspace_id, validation_run_id, lead_id)
            is not None
        ):
            raise ConflictError("Lead is already associated with this validation run.")

        if run.configuration is not None:
            _, current_count = self.leads.list_by_run(
                workspace_id, validation_run_id, limit=1, offset=0
            )
            if current_count >= run.configuration.max_lead_quantity:
                raise ValidationRuleError(
                    f"Run has reached its max_lead_quantity limit ({run.configuration.max_lead_quantity})."
                )

        run_lead = self.leads.associate_with_run(
            workspace_id=workspace_id,
            validation_run_id=validation_run_id,
            lead_id=lead_id,
            lead_list_id=lead_list_id,
            icp_score=icp_score,
            qualification_explanation=qualification_explanation,
            scoring_evidence=scoring_evidence,
            status=status,
        )
        self.db.commit()
        return (
            self.leads.get_run_lead(workspace_id, validation_run_id, lead_id)
            or run_lead
        )

    def list_run_leads(
        self,
        *,
        workspace_id: UUID,
        user_id: UUID,
        validation_run_id: UUID,
        status: RunLeadStatus | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[RunLead], int]:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=user_id,
        )
        if self.runs.get_by_id(workspace_id, validation_run_id) is None:
            raise NotFoundError("Validation run not found.")

        return self.leads.list_by_run(
            workspace_id,
            validation_run_id,
            status=status,
            limit=limit,
            offset=offset,
        )

    def update_qualification_status(
        self,
        *,
        workspace_id: UUID,
        actor_user_id: UUID,
        validation_run_id: UUID,
        lead_id: UUID,
        status: RunLeadStatus,
        icp_score: Decimal | None = None,
        qualification_explanation: str | None = None,
    ) -> RunLead:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=actor_user_id,
            allowed_roles=WRITE_ROLES,
        )
        run_lead = self.leads.get_run_lead(workspace_id, validation_run_id, lead_id)
        if run_lead is None:
            raise NotFoundError("Run lead association not found.")

        run_lead.status = status
        if icp_score is not None:
            run_lead.icp_score = icp_score
        if qualification_explanation is not None:
            run_lead.qualification_explanation = qualification_explanation

        self.db.add(
            AuditLog(
                workspace_id=workspace_id,
                actor_user_id=actor_user_id,
                action="run_lead.qualification_updated",
                resource_type="run_lead",
                resource_id=run_lead.id,
                details={
                    "validation_run_id": str(validation_run_id),
                    "lead_id": str(lead_id),
                    "status": status.value,
                },
            )
        )
        self.db.commit()
        return run_lead
