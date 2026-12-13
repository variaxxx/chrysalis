"""Store profile tags and the time of the last successful launch."""

import sqlalchemy as sa
from alembic import op

revision = "0003_profile_tags_and_launch"
down_revision = "0002_profile_uuid"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add the launch timestamp, tag registry and profile-to-tag links."""
    op.add_column(
        "profiles",
        sa.Column(
            "last_launched_at", sa.DateTime(timezone=True), nullable=True
        ),
    )
    op.create_table(
        "tags",
        sa.Column(
            "id",
            sa.Uuid(),
            primary_key=True,
            server_default=sa.func.gen_random_uuid(),
        ),
        sa.Column(
            "name", sa.String(64, collation="C"), nullable=False, unique=True
        ),
    )
    op.create_table(
        "profile_tags",
        sa.Column(
            "profile_id",
            sa.Uuid(),
            sa.ForeignKey("profiles.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "tag_id",
            sa.Uuid(),
            sa.ForeignKey("tags.id", ondelete="CASCADE"),
            primary_key=True,
        ),
    )


def downgrade() -> None:
    """Remove tag assignments and launch timestamps."""
    op.drop_table("profile_tags")
    op.drop_table("tags")
    op.drop_column("profiles", "last_launched_at")
