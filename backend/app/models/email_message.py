import uuid
from datetime import UTC, datetime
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

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.models.evidence import CreatedAtMixin, EvidenceOwnedMixin, values_sql

if TYPE_CHECKING:
    from app.models.email_thread import EmailThread


class EmailDirection(StrEnum):
    OUTBOUND = "outbound"
    INBOUND = "inbound"


class EmailMessage(UUIDPrimaryKeyMixin, CreatedAtMixin, EvidenceOwnedMixin, Base):
    """One email in a thread. Original evidence: never edited, only added."""

    __tablename__ = "email_messages"
    __table_args__ = (
        UniqueConstraint(
            "email_thread_id",
            "provider_message_id",
            name="uq_email_messages_thread_provider_message_id",
        ),
        CheckConstraint(
            values_sql("direction", EmailDirection), name="direction_valid"
        ),
    )

    email_thread_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("email_threads.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    direction: Mapped[str] = mapped_column(String(16), nullable=False)
    provider_message_id: Mapped[str] = mapped_column(String(255), nullable=False)
    sender: Mapped[str] = mapped_column(String(320), nullable=False)
    recipient: Mapped[str] = mapped_column(String(320), nullable=False)
    body_text: Mapped[str] = mapped_column(Text, nullable=False)
    sent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    email_thread: Mapped["EmailThread"] = relationship(back_populates="messages")
