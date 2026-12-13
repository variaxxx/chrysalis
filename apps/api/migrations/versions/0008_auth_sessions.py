"""Add the refresh token allowlist."""

import sqlalchemy as sa
from alembic import op

revision = "0008_auth_sessions"
down_revision = "0007_display_unavailable"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create the allowlist and expiration index."""
    op.create_table(
        "auth_sessions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("subject", sa.String(64), nullable=False),
        sa.Column("digest", sa.String(64), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_auth_sessions_expires_at", "auth_sessions", ["expires_at"]
    )


def downgrade() -> None:
    """Remove the allowlist."""
    op.drop_table("auth_sessions")
