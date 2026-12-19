import uuid
from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, WorkspaceOwnedMixin
from app.models.dispatch_batch import DispatchChannel
from app.models.evidence import values_sql

if TYPE_CHECKING:
    from app.models.dispatch_batch import DispatchBatch
    from app.models.lead import Lead


class DispatchRecordStatus(StrEnum):
    PENDING = "pending"
    SENDING = "sending"
    SENT = "sent"
    FAILED = "failed"
    SKIPPED = "skipped"


class DispatchRecord(UUIDPrimaryKeyMixin, TimestampMixin, WorkspaceOwnedMixin, Base):
    """One message to one lead inside a batch. The idempotency key stops doubles."""

    __tablename__ = "dispatch_records"
    __table_args__ = (
        UniqueConstraint(
            "workspace_id",
            "idempotency_key",
            name="uq_dispatch_records_workspace_idempotency_key",
        ),
        UniqueConstraint(
            "dispatch_batch_id",
            "lead_id",
            name="uq_dispatch_records_batch_lead",
        ),
        CheckConstraint(values_sql("channel", DispatchChannel), name="channel_valid"),
        CheckConstraint(
            values_sql("status", DispatchRecordStatus), name="status_valid"
        ),
    )

    dispatch_batch_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("dispatch_batches.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    lead_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("leads.id"),
        index=True,
        nullable=False,
    )
    channel: Mapped[str] = mapped_column(
        String(32),
        default=DispatchChannel.EMAIL,
        nullable=False,
    )
    provider: Mapped[str | None] = mapped_column(String(50), nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32),
        default=DispatchRecordStatus.PENDING,
        index=True,
        nullable=False,
    )
    provider_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    error_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    dispatch_batch: Mapped["DispatchBatch"] = relationship(back_populates="records")
    lead: Mapped["Lead"] = relationship()
