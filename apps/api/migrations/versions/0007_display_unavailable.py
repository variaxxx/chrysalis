"""Normalize browser display failure reasons."""

from alembic import op

revision = "0007_display_unavailable"
down_revision = "0006_browser_sessions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Replace the legacy display failure reasons in session history."""
    op.execute(
        "UPDATE browser_sessions "
        "SET end_reason = 'display_unavailable' "
        "WHERE end_reason IN "
        "('kasmvnc_display_unavailable', 'kasmvnc_display_busy')"
    )


def downgrade() -> None:
    """Use the nearest legacy reason for all display failures."""
    op.execute(
        "UPDATE browser_sessions "
        "SET end_reason = 'kasmvnc_display_unavailable' "
        "WHERE end_reason = 'display_unavailable'"
    )
