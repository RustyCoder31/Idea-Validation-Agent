from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.approval import Approval, ApprovalStage, ApprovalStatus
from app.models.audit_log import AuditLog
from app.models.workspace_member import WorkspaceRole
from app.repositories.approval_repository import ApprovalRepository
from app.repositories.validation_run_repository import ValidationRunRepository
from app.services.workspace_service import WorkspaceService

APPROVER_ROLES = {WorkspaceRole.OWNER, WorkspaceRole.ADMIN}


class ApprovalService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.approvals = ApprovalRepository(db)
        self.runs = ValidationRunRepository(db)
        self.workspace_service = WorkspaceService(db)

    def create_approval_request(
        self,
        *,
        workspace_id: UUID,
        validation_run_id: UUID,
        approval_type: str,
        artifact_type: ApprovalStage,
        artifact_version: int,
    ) -> Approval:
        if self.runs.get_by_id(workspace_id, validation_run_id) is None:
            raise NotFoundError("Validation run not found.")

        existing = self.approvals.get_for_artifact(
            workspace_id,
            validation_run_id,
            artifact_type,
            artifact_version,
        )
        if existing is not None:
            raise ConflictError(
                f"Approval already exists for {artifact_type.value} v{artifact_version}."
            )

        approval = self.approvals.create(
            workspace_id=workspace_id,
            validation_run_id=validation_run_id,
            approval_type=approval_type,
            artifact_type=artifact_type,
            artifact_version=artifact_version,
        )
        self.db.commit()
        return approval

    def list_approvals(
        self,
        *,
        workspace_id: UUID,
        user_id: UUID,
        validation_run_id: UUID | None = None,
        status: ApprovalStatus | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Approval], int]:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=user_id,
        )
        return self.approvals.list_by_workspace(
            workspace_id,
            validation_run_id=validation_run_id,
            status=status,
            limit=limit,
            offset=offset,
        )

    def _decide(
        self,
        *,
        workspace_id: UUID,
        actor_user_id: UUID,
        approval_id: UUID,
        decision: ApprovalStatus,
        comments: str | None = None,
    ) -> Approval:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=actor_user_id,
            allowed_roles=APPROVER_ROLES,
        )
        approval = self.approvals.get_by_id(workspace_id, approval_id)
        if approval is None:
            raise NotFoundError("Approval request not found.")

        if approval.status != ApprovalStatus.PENDING:
            raise ConflictError(
                f"Approval request has already been resolved as '{approval.status}'."
            )

        updated = self.approvals.record_decision(
            approval,
            status=decision,
            decided_by_user_id=actor_user_id,
            decided_at=datetime.now(UTC),
            comments=comments,
        )
        self.db.add(
            AuditLog(
                workspace_id=workspace_id,
                actor_user_id=actor_user_id,
                action=f"approval.{decision.value}",
                resource_type="approval",
                resource_id=approval.id,
                details={
                    "validation_run_id": str(approval.validation_run_id),
                    "artifact_type": approval.artifact_type,
                    "artifact_version": approval.artifact_version,
                    "comments": comments,
                },
            )
        )
        self.db.commit()
        return updated

    def approve_artifact(
        self,
        *,
        workspace_id: UUID,
        actor_user_id: UUID,
        approval_id: UUID,
        comments: str | None = None,
    ) -> Approval:
        return self._decide(
            workspace_id=workspace_id,
            actor_user_id=actor_user_id,
            approval_id=approval_id,
            decision=ApprovalStatus.APPROVED,
            comments=comments,
        )

    def reject_artifact(
        self,
        *,
        workspace_id: UUID,
        actor_user_id: UUID,
        approval_id: UUID,
        comments: str | None = None,
    ) -> Approval:
        return self._decide(
            workspace_id=workspace_id,
            actor_user_id=actor_user_id,
            approval_id=approval_id,
            decision=ApprovalStatus.REJECTED,
            comments=comments,
        )

    def verify_artifact_approved(
        self,
        *,
        workspace_id: UUID,
        validation_run_id: UUID,
        artifact_type: ApprovalStage,
        artifact_version: int,
    ) -> Approval:
        approval = self.approvals.get_for_artifact(
            workspace_id,
            validation_run_id,
            artifact_type,
            artifact_version,
        )
        if approval is None or approval.status != ApprovalStatus.APPROVED:
            raise ConflictError(
                f"{artifact_type.value} v{artifact_version} has not been approved yet."
            )
        return approval
