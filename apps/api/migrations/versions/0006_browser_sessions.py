"""Store browser sessions and archive profiles with their history."""

import sqlalchemy as sa
from alembic import op

revision = "0006_browser_sessions"
down_revision = "0005_proxy_profiles"
branch_labels = None
depends_on = None

PROFILE_NAME = sa.text('lower(name COLLATE "default")')


def upgrade() -> None:
    """Create the session registry and allow reuse of archived profile names."""
    op.add_column(
        "profiles", sa.Column("deleted_at", sa.DateTime(timezone=True))
    )
    op.drop_index("uq_profiles_lower_name", table_name="profiles")
    op.create_index(
        "uq_profiles_lower_name",
        "profiles",
        [PROFILE_NAME],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.create_table(
        "browser_sessions",
        sa.Column(
            "id",
            sa.Uuid(),
            primary_key=True,
            server_default=sa.func.gen_random_uuid(),
        ),
        sa.Column(
            "profile_id",
            sa.Uuid(),
            sa.ForeignKey("profiles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("profile_name", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("ended_at", sa.DateTime(timezone=True)),
        sa.Column("end_reason", sa.Text()),
        sa.Column("exit_code", sa.Integer()),
    )
    op.create_index(
        "uq_browser_sessions_active_profile",
        "browser_sessions",
        ["profile_id"],
        unique=True,
        postgresql_where=sa.text(
            "status IN ('starting', 'running', 'stopping')"
        ),
    )
    op.create_index(
        "ix_browser_sessions_profile_history",
        "browser_sessions",
        ["profile_id", sa.text("requested_at DESC"), sa.text("id DESC")],
    )


def downgrade() -> None:
    """Restore the profile registry without exposing archived profiles."""
    if op.get_bind().scalar(
        sa.text(
            "SELECT EXISTS (SELECT 1 FROM profiles "
            "WHERE deleted_at IS NOT NULL)"
        )
    ):
        raise RuntimeError("Cannot downgrade while archived profiles exist")
    op.drop_table("browser_sessions")
    op.drop_index("uq_profiles_lower_name", table_name="profiles")
    op.create_index(
        "uq_profiles_lower_name", "profiles", [PROFILE_NAME], unique=True
    )
    op.drop_column("profiles", "deleted_at")
