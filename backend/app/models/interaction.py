import uuid
from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.models.evidence import CreatedAtMixin, EvidenceOwnedMixin

CHANNEL_RECORD_MATCHES_TYPE = (
    "(interaction_type = 'email' AND email_thread_id IS NOT NULL "
    "AND voice_call_id IS NULL) "
    "OR (interaction_type = 'voice' AND voice_call_id IS NOT NULL "
    "AND email_thread_id IS NULL)"
)


class InteractionType(StrEnum):
    EMAIL = "email"
    VOICE = "voice"


class Interaction(UUIDPrimaryKeyMixin, CreatedAtMixin, EvidenceOwnedMixin, Base):
    """The hub: every email thread or call gets exactly one entry here."""

    __tablename__ = "interactions"
    __table_args__ = (
        CheckConstraint(
            CHANNEL_RECORD_MATCHES_TYPE, name="channel_record_matches_type"
        ),
        Index(
            "uq_interactions_email_thread_id",
            "email_thread_id",
            unique=True,
            postgresql_where=text("email_thread_id IS NOT NULL"),
        ),
        Index(
            "uq_interactions_voice_call_id",
            "voice_call_id",
            unique=True,
            postgresql_where=text("voice_call_id IS NOT NULL"),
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
    interaction_type: Mapped[str] = mapped_column(String(16), nullable=False)
    email_thread_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("email_threads.id", ondelete="RESTRICT"),
        nullable=True,
    )
    voice_call_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("voice_calls.id", ondelete="RESTRICT"),
        nullable=True,
    )
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
