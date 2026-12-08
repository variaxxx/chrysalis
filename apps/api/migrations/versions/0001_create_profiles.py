"""Create the PostgreSQL profile registry."""

import sqlalchemy as sa
from alembic import op

revision = "0001_create_profiles"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create the profile table and its name uniqueness constraint."""
    op.create_table(
        "profiles",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("name", sa.Text(collation="C"), nullable=False),
        sa.Column("name_key", sa.Text(collation="C"), nullable=False),
        sa.Column("proxy", sa.Text(), nullable=True),
        sa.Column("os_type", sa.Text(), nullable=False),
        sa.Column("timezone", sa.Text(), nullable=True),
        sa.Column("locale", sa.Text(), nullable=True),
        sa.Column("engine", sa.Text(), nullable=False),
        sa.UniqueConstraint("name_key", name="uq_profiles_name_key"),
    )


def downgrade() -> None:
    """Drop the profile table."""
    op.drop_table("profiles")
