import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, String, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.models.evidence import CreatedAtMixin, EvidenceOwnedMixin

if TYPE_CHECKING:
    from app.models.email_message import EmailMessage


class EmailThread(UUIDPrimaryKeyMixin, CreatedAtMixin, EvidenceOwnedMixin, Base):
    """One whole email conversation with one lead, as a container for messages."""

    __tablename__ = "email_threads"
    __table_args__ = (
        Index(
            "uq_email_threads_workspace_provider_thread_id",
            "workspace_id",
            "provider_thread_id",
            unique=True,
            postgresql_where=text("provider_thread_id IS NOT NULL"),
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
    subject: Mapped[str | None] = mapped_column(String(500), nullable=True)
    provider_thread_id: Mapped[str | None] = mapped_column(String(255), nullable=True)

    messages: Mapped[list["EmailMessage"]] = relationship(
        back_populates="email_thread",
        order_by="EmailMessage.sent_at",
    )
