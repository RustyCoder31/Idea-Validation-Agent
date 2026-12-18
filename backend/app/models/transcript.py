import uuid
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.models.evidence import (
    CreatedAtMixin,
    EvidenceOwnedMixin,
    VerificationStatus,
    values_sql,
)

if TYPE_CHECKING:
    from app.models.transcript_turn import TranscriptTurn


class TranscriptSource(StrEnum):
    HUMAN = "human"
    MACHINE = "machine"


class Transcript(UUIDPrimaryKeyMixin, CreatedAtMixin, EvidenceOwnedMixin, Base):
    """The written version of a call or conversation. Original text is immutable."""

    __tablename__ = "transcripts"
    __table_args__ = (
        CheckConstraint(values_sql("source", TranscriptSource), name="source_valid"),
        CheckConstraint(
            values_sql("verification_status", VerificationStatus),
            name="verification_status_valid",
        ),
    )

    interaction_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("interactions.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    language: Mapped[str | None] = mapped_column(String(16), nullable=True)
    source: Mapped[str] = mapped_column(String(16), nullable=False)
    verification_status: Mapped[str] = mapped_column(
        String(32),
        default=VerificationStatus.UNREVIEWED,
        nullable=False,
    )

    turns: Mapped[list["TranscriptTurn"]] = relationship(
        back_populates="transcript",
        order_by="TranscriptTurn.turn_index",
    )
