import uuid
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, WorkspaceOwnedMixin

if TYPE_CHECKING:
    from app.models.lead import Lead
    from app.models.lead_list import LeadList
    from app.models.validation_run import ValidationRun


class RunLeadStatus(StrEnum):
    DISCOVERED = "discovered"
    QUALIFIED = "qualified"
    APPROVED = "approved"
    REJECTED = "rejected"


class RunLead(UUIDPrimaryKeyMixin, TimestampMixin, WorkspaceOwnedMixin, Base):
    """Which lead belongs to which validation run, with its ICP fit score."""

    __tablename__ = "run_leads"
    __table_args__ = (
        CheckConstraint("icp_score BETWEEN 0 AND 1", name="icp_score_range"),
        UniqueConstraint(
            "validation_run_id",
            "lead_id",
            name="uq_run_leads_run_lead",
        ),
    )

    validation_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("validation_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    lead_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("leads.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    lead_list_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("lead_lists.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    icp_score: Mapped[Decimal | None] = mapped_column(Numeric(4, 3), nullable=True)
    qualification_explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    scoring_evidence: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(32),
        default=RunLeadStatus.DISCOVERED,
        index=True,
        nullable=False,
    )

    lead: Mapped["Lead"] = relationship(back_populates="run_leads")
    validation_run: Mapped["ValidationRun"] = relationship()
    lead_list: Mapped["LeadList | None"] = relationship()
