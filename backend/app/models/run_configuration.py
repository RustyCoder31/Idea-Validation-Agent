import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, CheckConstraint, Float, ForeignKey, Integer, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.validation_run import ValidationRun


class RunConfiguration(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "run_configurations"
    __table_args__ = (
        CheckConstraint(
            "max_lead_quantity <= 300",
            name="ck_run_configurations_max_lead_quantity_limit",
        ),
        CheckConstraint(
            "lead_quantity <= max_lead_quantity",
            name="ck_run_configurations_lead_within_max",
        ),
    )

    validation_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("validation_runs.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )

    lead_quantity: Mapped[int] = mapped_column(Integer, default=50, nullable=False)
    max_lead_quantity: Mapped[int] = mapped_column(Integer, default=300, nullable=False)
    icp_threshold: Mapped[float] = mapped_column(Float, default=0.75, nullable=False)
    min_qualifying_responses: Mapped[int] = mapped_column(
        Integer, default=10, nullable=False
    )

    email_outreach_enabled: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )
    voice_outreach_enabled: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    voice_call_duration_limit_sec: Mapped[int] = mapped_column(
        Integer, default=300, nullable=False
    )

    extra_settings: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
    )

    validation_run: Mapped["ValidationRun"] = relationship(
        back_populates="configuration"
    )

    @validates("max_lead_quantity")
    def validate_max_lead_quantity(self, _key: str, value: int) -> int:
        if value > 300:
            raise ValueError("max_lead_quantity cannot exceed 300")
        return value
