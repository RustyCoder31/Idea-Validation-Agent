from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, WorkspaceOwnedMixin

if TYPE_CHECKING:
    from app.models.validation_run import ValidationRun
    from app.models.workspace import Workspace


class ProjectStatus(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    ARCHIVED = "archived"


class Project(UUIDPrimaryKeyMixin, TimestampMixin, WorkspaceOwnedMixin, Base):
    __tablename__ = "projects"
    __table_args__ = (Index("ix_projects_workspace_status", "workspace_id", "status"),)

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    business_idea: Mapped[str] = mapped_column(Text, nullable=False)
    industry: Mapped[str | None] = mapped_column(String(120), nullable=True)
    target_market: Mapped[str | None] = mapped_column(String(255), nullable=True)
    problem_statement: Mapped[str | None] = mapped_column(Text, nullable=True)

    status: Mapped[str] = mapped_column(
        String(32),
        default=ProjectStatus.DRAFT,
        nullable=False,
    )

    workspace: Mapped["Workspace"] = relationship(back_populates="projects")
    validation_runs: Mapped[list["ValidationRun"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="ValidationRun.run_number",
    )
