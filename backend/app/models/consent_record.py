import uuid
from datetime import UTC, datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.models.evidence import CreatedAtMixin, EvidenceOwnedMixin, values_sql

if TYPE_CHECKING:
    from app.models.lead import Lead


class ConsentChannel(StrEnum):
    EMAIL = "email"
    VOICE = "voice"
    RECORDING = "recording"


class ConsentStatus(StrEnum):
    GRANTED = "granted"
    DENIED = "denied"
    UNKNOWN = "unknown"


class ConsentRecord(UUIDPrimaryKeyMixin, CreatedAtMixin, EvidenceOwnedMixin, Base):
    """Append-only proof of what a lead agreed to. Never updated: add a new row."""

    __tablename__ = "consent_records"
    __table_args__ = (
        CheckConstraint(values_sql("channel", ConsentChannel), name="channel_valid"),
        CheckConstraint(
            values_sql("consent_status", ConsentStatus), name="consent_status_valid"
        ),
        Index("ix_consent_records_lead_channel", "lead_id", "channel"),
    )

    lead_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("leads.id", ondelete="RESTRICT"),
        nullable=False,
    )
    channel: Mapped[str] = mapped_column(String(32), nullable=False)
    # Consent that is not known is never treated as granted.
    consent_status: Mapped[str] = mapped_column(
        String(32),
        default=ConsentStatus.UNKNOWN,
        nullable=False,
    )
    source: Mapped[str] = mapped_column(String(100), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    evidence_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    lead: Mapped["Lead"] = relationship()
