"""Store the browser directory independently of the profile name."""

import sqlalchemy as sa
from alembic import op

revision = "0004_profile_storage_key"
down_revision = "0003_profile_tags_and_launch"
branch_labels = None
depends_on = None

profiles = sa.table("profiles", sa.column("name"), sa.column("storage_key"))


def upgrade() -> None:
    """Preserve existing data paths and assign each profile a storage key."""
    op.add_column("profiles", sa.Column("storage_key", sa.Text(collation="C")))
    op.execute(profiles.update().values(storage_key=profiles.c.name))
    op.alter_column("profiles", "storage_key", nullable=False)
    op.create_unique_constraint(
        "profiles_storage_key_key", "profiles", ["storage_key"]
    )


def downgrade() -> None:
    """Keep the storage mapping if old code would lose directory access."""
    mismatch = sa.select(
        sa.exists().where(profiles.c.storage_key != profiles.c.name)
    )
    if op.get_bind().scalar(mismatch):
        raise RuntimeError(
            "Cannot downgrade while profiles use independent paths"
        )
    op.drop_column("profiles", "storage_key")
