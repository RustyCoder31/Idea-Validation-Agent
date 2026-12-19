import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import ForeignKey, Integer, UniqueConstraint, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, WorkspaceOwnedMixin

if TYPE_CHECKING:
    from app.models.validation_run import ValidationRun


class OutreachPlaybook(UUIDPrimaryKeyMixin, TimestampMixin, WorkspaceOwnedMixin, Base):
    __tablename__ = "outreach_playbooks"
    __table_args__ = (
        UniqueConstraint(
            "validation_run_id",
            "version",
            name="uq_outreach_playbooks_run_id_version",
        ),
    )

    validation_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("validation_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    # Structured channel strategies & guardrails
    email_strategy: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, nullable=False
    )
    voice_strategy: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, nullable=False
    )
    discovery_questions: Mapped[list[str]] = mapped_column(
        JSONB, default=list, nullable=False
    )
    follow_up_rules: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, nullable=False
    )
    situation_matrix: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, nullable=False
    )
    no_pitch_rules: Mapped[list[str]] = mapped_column(
        JSONB, default=list, nullable=False
    )

    validation_run: Mapped["ValidationRun"] = relationship(
        back_populates="outreach_playbooks"
    )
