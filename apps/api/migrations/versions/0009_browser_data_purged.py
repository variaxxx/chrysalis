"""Track completed browser data cleanup."""

import sqlalchemy as sa
from alembic import op

revision = "0009_browser_data_purged"
down_revision = "0008_auth_sessions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add the cleanup completion timestamp."""
    op.add_column(
        "profiles",
        sa.Column("browser_data_purged_at", sa.DateTime(timezone=True)),
    )


def downgrade() -> None:
    """Drop the cleanup completion timestamp."""
    op.drop_column("profiles", "browser_data_purged_at")
