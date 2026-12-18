import uuid
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.evidence import EvidenceOwnedMixin, VerificationStatus, values_sql

if TYPE_CHECKING:
    from app.models.transcript_turn import TranscriptTurn


class AnnotationAuthorType(StrEnum):
    HUMAN = "human"
    AI = "ai"


class Annotation(UUIDPrimaryKeyMixin, TimestampMixin, EvidenceOwnedMixin, Base):
    """A note on a turn, kept apart so the original words are never touched."""

    __tablename__ = "annotations"
    __table_args__ = (
        CheckConstraint(
            values_sql("author_type", AnnotationAuthorType), name="author_type_valid"
        ),
        CheckConstraint(
            values_sql("verification_status", VerificationStatus),
            name="verification_status_valid",
        ),
    )

    transcript_turn_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("transcript_turns.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    author_type: Mapped[str] = mapped_column(String(16), nullable=False)
    label: Mapped[str] = mapped_column(String(100), nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    # AI output is never ground truth: it starts unreviewed until a human decides.
    verification_status: Mapped[str] = mapped_column(
        String(32),
        default=VerificationStatus.UNREVIEWED,
        index=True,
        nullable=False,
    )

    transcript_turn: Mapped["TranscriptTurn"] = relationship()
