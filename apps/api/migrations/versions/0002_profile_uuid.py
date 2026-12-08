"""Use UUID profile IDs and index names without an extra column."""

import sqlalchemy as sa
from alembic import op

revision = "0002_profile_uuid"
down_revision = "0001_create_profiles"
branch_labels = None
depends_on = None

NAME_INDEX = "uq_profiles_lower_name"
profiles = sa.table(
    "profiles",
    sa.column("id"),
    sa.column("name", sa.Text()),
    sa.column("name_key", sa.Text()),
    sa.column("created_at", sa.DateTime(timezone=True)),
)


def upgrade() -> None:
    """Assign UUIDs to existing profiles and replace the name-key constraint."""
    op.add_column(
        "profiles",
        sa.Column(
            "uuid",
            sa.Uuid(),
            nullable=False,
            server_default=sa.func.gen_random_uuid(),
        ),
    )
    op.add_column(
        "profiles", sa.Column("created_at", sa.DateTime(timezone=True))
    )
    # Keep existing rows in their original order ahead of newly created rows.
    op.execute(
        profiles.update().values(
            created_at=sa.literal_column("TIMESTAMPTZ 'epoch'")
            + profiles.c.id * sa.literal_column("INTERVAL '1 microsecond'")
        )
    )
    op.alter_column(
        "profiles",
        "created_at",
        nullable=False,
        server_default=sa.func.clock_timestamp(),
    )
    op.create_index(
        NAME_INDEX,
        "profiles",
        [sa.func.lower(profiles.c.name.collate("default"))],
        unique=True,
    )
    op.drop_constraint("uq_profiles_name_key", "profiles", type_="unique")
    op.drop_column("profiles", "name_key")
    op.drop_constraint("profiles_pkey", "profiles", type_="primary")
    op.drop_column("profiles", "id")
    op.alter_column("profiles", "uuid", new_column_name="id")
    op.create_primary_key("profiles_pkey", "profiles", ["id"])


def downgrade() -> None:
    """Restore numeric IDs and backfill the previous case-folded name key."""
    op.add_column(
        "profiles", sa.Column("name_key", sa.Text(collation="C"), nullable=True)
    )
    connection = op.get_bind()
    names = connection.scalars(sa.select(profiles.c.name)).all()
    for name in names:
        connection.execute(
            profiles.update()
            .where(profiles.c.name == name)
            .values(name_key=name.casefold())
        )
    op.alter_column("profiles", "name_key", nullable=False)
    op.create_unique_constraint(
        "uq_profiles_name_key", "profiles", ["name_key"]
    )
    op.drop_index(NAME_INDEX, table_name="profiles")
    op.drop_column("profiles", "created_at")
    op.drop_constraint("profiles_pkey", "profiles", type_="primary")
    op.drop_column("profiles", "id")
    op.add_column(
        "profiles", sa.Column("id", sa.BigInteger(), sa.Identity())
    )
    op.create_primary_key("profiles_pkey", "profiles", ["id"])
