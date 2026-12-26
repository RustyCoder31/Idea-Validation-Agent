from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.approval import Approval, ApprovalStage, ApprovalStatus


class ApprovalRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        *,
        workspace_id: UUID,
        validation_run_id: UUID,
        approval_type: str,
        artifact_type: ApprovalStage,
        artifact_version: int,
    ) -> Approval:
        approval = Approval(
            workspace_id=workspace_id,
            validation_run_id=validation_run_id,
            approval_type=approval_type,
            artifact_type=artifact_type,
            artifact_version=artifact_version,
        )
        self.db.add(approval)
        self.db.flush()
        return approval

    def get_by_id(self, workspace_id: UUID, approval_id: UUID) -> Approval | None:
        stmt = select(Approval).where(
            Approval.workspace_id == workspace_id,
            Approval.id == approval_id,
        )
        return self.db.scalar(stmt)

    def get_for_artifact(
        self,
        workspace_id: UUID,
        validation_run_id: UUID,
        artifact_type: ApprovalStage,
        artifact_version: int,
    ) -> Approval | None:
        stmt = select(Approval).where(
            Approval.workspace_id == workspace_id,
            Approval.validation_run_id == validation_run_id,
            Approval.artifact_type == artifact_type,
            Approval.artifact_version == artifact_version,
        )
        return self.db.scalar(stmt)

    def list_by_workspace(
        self,
        workspace_id: UUID,
        *,
        validation_run_id: UUID | None = None,
        status: ApprovalStatus | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Approval], int]:
        base = select(Approval).where(Approval.workspace_id == workspace_id)
        if validation_run_id is not None:
            base = base.where(Approval.validation_run_id == validation_run_id)
        if status is not None:
            base = base.where(Approval.status == status)

        total = self.db.scalar(select(func.count()).select_from(base.subquery())) or 0
        items = list(
            self.db.scalars(
                base.order_by(Approval.created_at.desc()).limit(limit).offset(offset)
            )
        )
        return items, total

    def record_decision(
        self,
        approval: Approval,
        *,
        status: ApprovalStatus,
        decided_by_user_id: UUID,
        decided_at: datetime,
        comments: str | None = None,
    ) -> Approval:
        approval.status = status
        approval.decided_by_user_id = decided_by_user_id
        approval.decided_at = decided_at
        approval.comments = comments
        self.db.flush()
        return approval
