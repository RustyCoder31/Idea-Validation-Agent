import uuid
from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, WorkspaceOwnedMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.validation_run import ValidationRun


class ApprovalStage(StrEnum):
    VALIDATION_PLAN = "validation_plan"
    VETTED_LEAD_LIST = "vetted_lead_list"
    OUTREACH_PLAYBOOK = "outreach_playbook"


class ApprovalStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class Approval(UUIDPrimaryKeyMixin, TimestampMixin, WorkspaceOwnedMixin, Base):
    __tablename__ = "approvals"
    __table_args__ = (
        UniqueConstraint(
            "validation_run_id",
            "artifact_type",
            "artifact_version",
            name="uq_approvals_run_artifact_version",
        ),
        Index("ix_approvals_workspace_status", "workspace_id", "status"),
    )

    validation_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("validation_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    approval_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )
    artifact_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )
    artifact_version: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(32),
        default=ApprovalStatus.PENDING,
        nullable=False,
    )

    decided_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    decided_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    comments: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    validation_run: Mapped["ValidationRun"] = relationship(back_populates="approvals")
    decided_by: Mapped["User | None"] = relationship()
