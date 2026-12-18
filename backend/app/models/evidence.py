"""Shared building blocks for evidence tables (not a table itself).

Evidence (emails, calls, recordings, transcripts, consent records) must never
disappear when a workspace or run is deleted, so evidence tables use RESTRICT
instead of the CASCADE that Essa's WorkspaceOwnedMixin hard-codes.
"""

import uuid
from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import DateTime, ForeignKey, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column


class EvidenceOwnedMixin:
    """A workspace_id foreign key that blocks deleting a workspace with evidence."""

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("workspaces.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )


class CreatedAtMixin:
    """Only created_at, for append-only rows that are never updated."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
        nullable=False,
    )


class VerificationStatus(StrEnum):
    """Review state of anything an AI produced (PRD section 9.5.4)."""

    UNREVIEWED = "unreviewed"
    AI_LABELED = "ai_labeled"
    HUMAN_VERIFIED = "human_verified"
    REJECTED = "rejected"
    EXCLUDED = "excluded"


def values_sql(column: str, enum_cls: type[StrEnum]) -> str:
    """Build the SQL text for a CHECK constraint: column IN ('a', 'b', ...)."""
    quoted = ", ".join(f"'{member.value}'" for member in enum_cls)
    return f"{column} IN ({quoted})"
