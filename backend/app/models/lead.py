from enum import StrEnum
from typing import TYPE_CHECKING, Any

from sqlalchemy import Index, String, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, WorkspaceOwnedMixin

if TYPE_CHECKING:
    from app.models.lead_source import LeadSource
    from app.models.run_lead import RunLead


class LeadStatus(StrEnum):
    NEW = "new"
    ACTIVE = "active"
    OPTED_OUT = "opted_out"
    INVALID = "invalid"


class Lead(UUIDPrimaryKeyMixin, TimestampMixin, WorkspaceOwnedMixin, Base):
    """One person we might contact. Shared by every run in the workspace."""

    __tablename__ = "leads"
    __table_args__ = (
        Index(
            "uq_leads_workspace_email_normalized",
            "workspace_id",
            "email_normalized",
            unique=True,
            postgresql_where=text("email_normalized IS NOT NULL"),
        ),
        Index(
            "uq_leads_workspace_linkedin_url",
            "workspace_id",
            "linkedin_url",
            unique=True,
            postgresql_where=text("linkedin_url IS NOT NULL"),
        ),
    )

    first_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    last_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    email_normalized: Mapped[str | None] = mapped_column(String(320), nullable=True)
    linkedin_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    company_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    company_website: Mapped[str | None] = mapped_column(String(500), nullable=True)
    industry: Mapped[str | None] = mapped_column(String(120), nullable=True)
    job_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    other_contact_details: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(32),
        default=LeadStatus.NEW,
        index=True,
        nullable=False,
    )

    sources: Mapped[list["LeadSource"]] = relationship(
        back_populates="lead",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    run_leads: Mapped[list["RunLead"]] = relationship(
        back_populates="lead",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    @validates("email")
    def sync_email_normalized(self, _key: str, value: str | None) -> str | None:
        """Keep email_normalized (trimmed, lower-cased) in step with email."""
        normalized = value.strip().lower() if value else ""
        self.email_normalized = normalized or None
        return value
