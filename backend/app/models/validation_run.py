import uuid
from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, WorkspaceOwnedMixin

if TYPE_CHECKING:
    from app.models.approval import Approval
    from app.models.lead_list import LeadList
    from app.models.outreach_playbook import OutreachPlaybook
    from app.models.project import Project
    from app.models.report import Report
    from app.models.run_configuration import RunConfiguration
    from app.models.validation_plan import ValidationPlan
    from app.models.workspace import Workspace


class ValidationRunStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ValidationRun(UUIDPrimaryKeyMixin, TimestampMixin, WorkspaceOwnedMixin, Base):
    __tablename__ = "validation_runs"
    __table_args__ = (
        UniqueConstraint(
            "project_id",
            "run_number",
            name="uq_validation_runs_project_id_run_number",
        ),
        Index("ix_validation_runs_workspace_status", "workspace_id", "status"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    run_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32),
        default=ValidationRunStatus.PENDING,
        index=True,
        nullable=False,
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    current_stage: Mapped[str | None] = mapped_column(String(80), nullable=True)
    failure_info: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    workspace: Mapped["Workspace"] = relationship(back_populates="validation_runs")
    project: Mapped["Project"] = relationship(back_populates="validation_runs")
    configuration: Mapped["RunConfiguration | None"] = relationship(
        back_populates="validation_run",
        uselist=False,
        cascade="all, delete-orphan",
    )

    validation_plans: Mapped[list["ValidationPlan"]] = relationship(
        back_populates="validation_run",
        cascade="all, delete-orphan",
    )
    lead_lists: Mapped[list["LeadList"]] = relationship(
        back_populates="validation_run",
        cascade="all, delete-orphan",
    )
    outreach_playbooks: Mapped[list["OutreachPlaybook"]] = relationship(
        back_populates="validation_run",
        cascade="all, delete-orphan",
    )
    approvals: Mapped[list["Approval"]] = relationship(
        back_populates="validation_run",
        cascade="all, delete-orphan",
    )
    reports: Mapped[list["Report"]] = relationship(
        back_populates="validation_run",
        cascade="all, delete-orphan",
    )
