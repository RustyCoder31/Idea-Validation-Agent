import uuid
from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, WorkspaceOwnedMixin
from app.models.evidence import values_sql

if TYPE_CHECKING:
    from app.models.approval import Approval
    from app.models.dispatch_record import DispatchRecord
    from app.models.outreach_playbook import OutreachPlaybook
    from app.models.validation_run import ValidationRun


class DispatchChannel(StrEnum):
    EMAIL = "email"
    VOICE = "voice"


class DispatchBatchStatus(StrEnum):
    DRAFT = "draft"
    QUEUED = "queued"
    SENDING = "sending"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class DispatchBatch(UUIDPrimaryKeyMixin, TimestampMixin, WorkspaceOwnedMixin, Base):
    """One bundle of messages sent together under one approval and one playbook."""

    __tablename__ = "dispatch_batches"
    __table_args__ = (
        CheckConstraint(values_sql("channel", DispatchChannel), name="channel_valid"),
        CheckConstraint(values_sql("status", DispatchBatchStatus), name="status_valid"),
    )

    validation_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("validation_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    # A batch cannot exist without a playbook and an approval. No CASCADE here:
    # deleting an approval or playbook that a batch still uses must fail.
    outreach_playbook_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("outreach_playbooks.id"),
        index=True,
        nullable=False,
    )
    approval_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("approvals.id"),
        index=True,
        nullable=False,
    )
    channel: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32),
        default=DispatchBatchStatus.DRAFT,
        index=True,
        nullable=False,
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    validation_run: Mapped["ValidationRun"] = relationship()
    outreach_playbook: Mapped["OutreachPlaybook"] = relationship()
    approval: Mapped["Approval"] = relationship()
    records: Mapped[list["DispatchRecord"]] = relationship(
        back_populates="dispatch_batch",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
