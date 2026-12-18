import uuid
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.evidence import EvidenceOwnedMixin, VerificationStatus, values_sql


class SignalStrength(StrEnum):
    WEAK = "weak"
    MODERATE = "moderate"
    STRONG = "strong"


class CustomerSignal(UUIDPrimaryKeyMixin, TimestampMixin, EvidenceOwnedMixin, Base):
    """A small finding, such as 'this person said they would pay'. Always sourced."""

    __tablename__ = "customer_signals"
    __table_args__ = (
        CheckConstraint(
            "transcript_turn_id IS NOT NULL OR email_message_id IS NOT NULL",
            name="source_required",
        ),
        CheckConstraint(values_sql("strength", SignalStrength), name="strength_valid"),
        CheckConstraint(
            values_sql("verification_status", VerificationStatus),
            name="verification_status_valid",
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
    interaction_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interactions.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    # At least one of these two points to the original words.
    transcript_turn_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("transcript_turns.id", ondelete="RESTRICT"),
        index=True,
        nullable=True,
    )
    email_message_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("email_messages.id", ondelete="RESTRICT"),
        index=True,
        nullable=True,
    )
    signal_type: Mapped[str] = mapped_column(String(50), index=True, nullable=False)
    strength: Mapped[str] = mapped_column(
        String(16),
        default=SignalStrength.MODERATE,
        nullable=False,
    )
    quote_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(32),
        default=VerificationStatus.UNREVIEWED,
        index=True,
        nullable=False,
    )
