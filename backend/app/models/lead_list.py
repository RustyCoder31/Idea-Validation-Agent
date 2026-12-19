import uuid
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, WorkspaceOwnedMixin

if TYPE_CHECKING:
    from app.models.validation_run import ValidationRun


class LeadListGenerationStatus(StrEnum):
    PENDING = "pending"
    GENERATING = "generating"
    COMPLETED = "completed"
    FAILED = "failed"


class LeadList(UUIDPrimaryKeyMixin, TimestampMixin, WorkspaceOwnedMixin, Base):
    __tablename__ = "lead_lists"
    __table_args__ = (
        UniqueConstraint(
            "validation_run_id",
            "version",
            name="uq_lead_lists_run_id_version",
        ),
    )

    validation_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("validation_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    total_discovered_leads: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    total_qualified_leads: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    generation_status: Mapped[str] = mapped_column(
        String(32),
        default=LeadListGenerationStatus.PENDING,
        index=True,
        nullable=False,
    )

    validation_run: Mapped["ValidationRun"] = relationship(back_populates="lead_lists")
