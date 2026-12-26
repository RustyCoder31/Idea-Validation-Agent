from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError, ValidationRuleError
from app.models.approval import ApprovalStage, ApprovalStatus
from app.models.audit_log import AuditLog
from app.models.dispatch_batch import (
    DispatchBatch,
    DispatchBatchStatus,
    DispatchChannel,
)
from app.models.lead import LeadStatus
from app.models.outreach_playbook import OutreachPlaybook
from app.models.workspace_member import WorkspaceRole
from app.repositories.approval_repository import ApprovalRepository
from app.repositories.interaction_repository import InteractionRepository
from app.repositories.lead_repository import LeadRepository
from app.repositories.validation_run_repository import ValidationRunRepository
from app.services.workspace_service import WorkspaceService

DISPATCH_ROLES = {WorkspaceRole.OWNER, WorkspaceRole.ADMIN}


class OutreachService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.interactions = InteractionRepository(db)
        self.approvals = ApprovalRepository(db)
        self.leads = LeadRepository(db)
        self.runs = ValidationRunRepository(db)
        self.workspace_service = WorkspaceService(db)

    @staticmethod
    def build_idempotency_key(
        *,
        validation_run_id: UUID,
        playbook_version: int,
        lead_id: UUID,
        channel: DispatchChannel,
    ) -> str:
        return f"run:{validation_run_id}:pb:v{playbook_version}:lead:{lead_id}:{channel.value}"

    def get_latest_playbook(
        self,
        *,
        workspace_id: UUID,
        user_id: UUID,
        validation_run_id: UUID,
    ) -> OutreachPlaybook:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=user_id,
        )
        playbook = self.interactions.get_latest_playbook_for_run(
            workspace_id, validation_run_id
        )
        if playbook is None:
            raise NotFoundError("Outreach playbook not found for this validation run.")
        return playbook

    def create_dispatch_batch(
        self,
        *,
        workspace_id: UUID,
        actor_user_id: UUID,
        validation_run_id: UUID,
        outreach_playbook_id: UUID,
        approval_id: UUID,
        channel: DispatchChannel,
        lead_ids: list[UUID],
    ) -> DispatchBatch:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=actor_user_id,
            allowed_roles=DISPATCH_ROLES,
        )
        if not lead_ids:
            raise ValidationRuleError(
                "At least one lead_id is required to create a dispatch batch."
            )

        run = self.runs.get_by_id(workspace_id, validation_run_id)
        if run is None:
            raise NotFoundError("Validation run not found.")

        playbook = self.interactions.get_playbook_by_id(
            workspace_id, outreach_playbook_id
        )
        if playbook is None or playbook.validation_run_id != validation_run_id:
            raise NotFoundError("Outreach playbook not found for this validation run.")

        # Enforce Gate 3 human approval before outreach can ever be queued
        approval = self.approvals.get_by_id(workspace_id, approval_id)
        if (
            approval is None
            or approval.validation_run_id != validation_run_id
            or approval.artifact_type != ApprovalStage.OUTREACH_PLAYBOOK
            or approval.artifact_version != playbook.version
            or approval.status != ApprovalStatus.APPROVED
        ):
            raise ConflictError(
                "Outreach dispatch requires an approved Gate 3 outreach playbook matching this version."
            )

        batch = self.interactions.create_dispatch_batch(
            workspace_id=workspace_id,
            validation_run_id=validation_run_id,
            outreach_playbook_id=outreach_playbook_id,
            approval_id=approval_id,
            channel=channel,
            status=DispatchBatchStatus.QUEUED,
        )

        created_records = 0
        for lead_id in dict.fromkeys(lead_ids):
            lead = self.leads.get_by_id(workspace_id, lead_id)
            if lead is None:
                raise NotFoundError(f"Lead '{lead_id}' not found.")
            if lead.status == LeadStatus.OPTED_OUT:
                continue

            idem_key = self.build_idempotency_key(
                validation_run_id=validation_run_id,
                playbook_version=playbook.version,
                lead_id=lead_id,
                channel=channel,
            )
            if (
                self.interactions.get_dispatch_record_by_idempotency(
                    workspace_id, idem_key
                )
                is not None
            ):
                raise ConflictError(
                    f"Duplicate dispatch blocked for lead '{lead_id}' on channel '{channel.value}'."
                )

            self.interactions.create_dispatch_record(
                workspace_id=workspace_id,
                dispatch_batch_id=batch.id,
                lead_id=lead_id,
                channel=channel,
                idempotency_key=idem_key,
            )
            created_records += 1

        if created_records == 0:
            raise ValidationRuleError(
                "No eligible (non-opted-out) leads remain to dispatch."
            )

        # Atomic transactional outbox ticket (no live provider calls here)
        self.interactions.add_outbox_event(
            workspace_id=workspace_id,
            aggregate_type="dispatch_batch",
            aggregate_id=batch.id,
            event_type="dispatch.batch.queued",
            payload={
                "validation_run_id": str(validation_run_id),
                "channel": channel.value,
                "record_count": created_records,
            },
        )
        self.db.add(
            AuditLog(
                workspace_id=workspace_id,
                actor_user_id=actor_user_id,
                action="outreach.batch_queued",
                resource_type="dispatch_batch",
                resource_id=batch.id,
                details={
                    "validation_run_id": str(validation_run_id),
                    "channel": channel.value,
                    "record_count": created_records,
                },
            )
        )
        self.db.commit()
        return (
            self.interactions.get_dispatch_batch_by_id(workspace_id, batch.id) or batch
        )

    def get_dispatch_batch(
        self,
        *,
        workspace_id: UUID,
        user_id: UUID,
        batch_id: UUID,
    ) -> DispatchBatch:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=user_id,
        )
        batch = self.interactions.get_dispatch_batch_by_id(workspace_id, batch_id)
        if batch is None:
            raise NotFoundError("Dispatch batch not found.")
        return batch

    def list_dispatch_batches(
        self,
        *,
        workspace_id: UUID,
        user_id: UUID,
        validation_run_id: UUID | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[DispatchBatch], int]:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=user_id,
        )
        return self.interactions.list_dispatch_batches(
            workspace_id,
            validation_run_id=validation_run_id,
            limit=limit,
            offset=offset,
        )
