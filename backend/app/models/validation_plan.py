import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import ForeignKey, Integer, UniqueConstraint, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, WorkspaceOwnedMixin

if TYPE_CHECKING:
    from app.models.validation_run import ValidationRun


class ValidationPlan(UUIDPrimaryKeyMixin, TimestampMixin, WorkspaceOwnedMixin, Base):
    __tablename__ = "validation_plans"
    __table_args__ = (
        UniqueConstraint(
            "validation_run_id",
            "version",
            name="uq_validation_plans_run_id_version",
        ),
    )

    validation_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("validation_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    # Structured research artifacts
    research_objectives: Mapped[list[str]] = mapped_column(
        JSONB, default=list, nullable=False
    )
    target_customer_profile: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, nullable=False
    )
    market_assumptions: Mapped[list[str]] = mapped_column(
        JSONB, default=list, nullable=False
    )
    hypotheses: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, default=list, nullable=False
    )
    validation_questions: Mapped[list[str]] = mapped_column(
        JSONB, default=list, nullable=False
    )
    success_criteria: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, nullable=False
    )
    kill_criteria: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, nullable=False
    )

    # Flexible container for competitor research & extra agent notes
    competitor_landscape: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, nullable=False
    )

    validation_run: Mapped["ValidationRun"] = relationship(
        back_populates="validation_plans"
    )
