import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.evidence import EvidenceOwnedMixin, values_sql


class VoiceCallStatus(StrEnum):
    QUEUED = "queued"
    RINGING = "ringing"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    NO_ANSWER = "no_answer"
    FAILED = "failed"


class VoiceCall(UUIDPrimaryKeyMixin, TimestampMixin, EvidenceOwnedMixin, Base):
    """One phone call. Status and duration are filled in as the provider reports."""

    __tablename__ = "voice_calls"
    __table_args__ = (
        CheckConstraint(values_sql("status", VoiceCallStatus), name="status_valid"),
        CheckConstraint(
            "duration_seconds IS NULL OR duration_seconds >= 0",
            name="duration_non_negative",
        ),
        Index(
            "uq_voice_calls_workspace_provider_call_id",
            "workspace_id",
            "provider_call_id",
            unique=True,
            postgresql_where=text("provider_call_id IS NOT NULL"),
        ),
    )

    validation_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("validation_runs.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    lead_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("leads.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    provider_call_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(
        String(32),
        default=VoiceCallStatus.QUEUED,
        index=True,
        nullable=False,
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    # The call length limit lives in Essa's run configuration, not here.
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
