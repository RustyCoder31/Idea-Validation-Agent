import uuid
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.models.evidence import CreatedAtMixin, EvidenceOwnedMixin

if TYPE_CHECKING:
    from app.models.consent_record import ConsentRecord
    from app.models.voice_call import VoiceCall


class Recording(UUIDPrimaryKeyMixin, CreatedAtMixin, EvidenceOwnedMixin, Base):
    """A pointer to call audio kept in object storage. Never the audio itself."""

    __tablename__ = "recordings"
    __table_args__ = (
        CheckConstraint(
            "size_bytes IS NULL OR size_bytes >= 0", name="size_non_negative"
        ),
    )

    voice_call_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("voice_calls.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    # The permission to record. Required: no consent record, no recording row.
    consent_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("consent_records.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    storage_key: Mapped[str] = mapped_column(String(1024), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int | None] = mapped_column(BigInteger, nullable=True)

    voice_call: Mapped["VoiceCall"] = relationship()
    consent_record: Mapped["ConsentRecord"] = relationship()
