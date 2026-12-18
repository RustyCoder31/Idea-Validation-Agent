import uuid
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.models.evidence import CreatedAtMixin, EvidenceOwnedMixin

if TYPE_CHECKING:
    from app.models.transcript import Transcript


class TranscriptTurn(UUIDPrimaryKeyMixin, CreatedAtMixin, EvidenceOwnedMixin, Base):
    """One line spoken by one speaker. Immutable proof: corrections are annotations."""

    __tablename__ = "transcript_turns"
    __table_args__ = (
        UniqueConstraint(
            "transcript_id",
            "turn_index",
            name="uq_transcript_turns_transcript_turn_index",
        ),
        CheckConstraint("turn_index >= 0", name="turn_index_non_negative"),
        CheckConstraint(
            "start_offset_ms IS NULL OR end_offset_ms IS NULL "
            "OR end_offset_ms >= start_offset_ms",
            name="offsets_in_order",
        ),
    )

    transcript_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("transcripts.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    turn_index: Mapped[int] = mapped_column(Integer, nullable=False)
    speaker: Mapped[str] = mapped_column(String(100), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    # Offsets are milliseconds from the start of the conversation.
    start_offset_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    end_offset_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)

    transcript: Mapped["Transcript"] = relationship(back_populates="turns")
