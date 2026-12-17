"""initial baseline

Revision ID: a02890ca6679
Revises:
Create Date: 2026-12-17 01:35:41.476184

"""

from collections.abc import Sequence

# revision identifiers, used by Alembic.
revision: str = "a02890ca6679"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""


def downgrade() -> None:
    """Downgrade schema."""
