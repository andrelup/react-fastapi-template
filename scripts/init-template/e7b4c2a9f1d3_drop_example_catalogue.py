"""drop example catalogue

Revision ID: e7b4c2a9f1d3
Revises: a3f1c9b2d7e4
Create Date: 2026-12-18 17:30:00.000000

Written by hand and copied here by `scripts/init-template.sh --no-example`,
which removes the sample catalogue from the code. This revision removes it from
the database: the five tables of the example (`item_tags`, `item_collections`,
`items`, `tags` and `collections`), with their indexes and foreign keys, and
then the accounts `seed.py` created, every one on the `example.com` domain that
RFC 2606 reserves. It drops the tables first because `items.owner_id` points at
`users`. A `users` row a developer registered by hand on `example.com` goes
too: the domain is the seed's namespace.

The earlier revisions are left untouched, so a database that was already
migrated and seeded moves forward with `alembic upgrade head`, and a new one
creates the sample tables and drops them again on its way to the head.

`downgrade` restores the schema, not the code. It recreates the five tables
with their indexes, as `a3f1c9b2d7e4` left them, but by the time it can run
`--no-example` has deleted the models, repositories, services, routers and
screens that used them: the tables come back empty, with nothing that knows
how to read them, and the seeded accounts do not come back at all. The way
back from `--no-example` is `git checkout`, not `alembic downgrade`.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "e7b4c2a9f1d3"
down_revision: str | Sequence[str] | None = "a3f1c9b2d7e4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# The domain every seeded account uses (`EMAIL_DOMAIN` in the deleted seed.py).
_SEED_EMAIL_PATTERN = "%@example.com"


def upgrade() -> None:
    """Drop the example tables, association tables first, then the seeded users."""
    op.drop_index(op.f("ix_item_collections_collection_id"), table_name="item_collections")
    op.drop_table("item_collections")
    op.drop_index(op.f("ix_item_tags_tag_id"), table_name="item_tags")
    op.drop_table("item_tags")

    op.drop_index(op.f("ix_items_owner_id"), table_name="items")
    op.drop_index(op.f("ix_items_category"), table_name="items")
    op.drop_table("items")

    op.drop_index(op.f("ix_tags_name"), table_name="tags")
    op.drop_table("tags")
    op.drop_table("collections")

    users = sa.table("users", sa.column("email", sa.String))
    op.execute(users.delete().where(sa.func.lower(users.c.email).like(_SEED_EMAIL_PATTERN)))


def downgrade() -> None:
    """Recreate the five example tables, empty, in reverse dependency order."""
    op.create_table(
        "collections",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", name="uq_collections_name"),
    )

    op.create_table(
        "tags",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_tags_name"), "tags", ["name"], unique=True)

    op.create_table(
        "items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("category", sa.String(length=50), nullable=True),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["users.id"], name="fk_items_owner_id_users", ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_items_category"), "items", ["category"], unique=False)
    op.create_index(op.f("ix_items_owner_id"), "items", ["owner_id"], unique=False)

    op.create_table(
        "item_tags",
        sa.Column("item_id", sa.Integer(), nullable=False),
        sa.Column("tag_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["item_id"], ["items.id"], name="fk_item_tags_item_id_items", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["tag_id"], ["tags.id"], name="fk_item_tags_tag_id_tags", ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("item_id", "tag_id"),
    )
    op.create_index(op.f("ix_item_tags_tag_id"), "item_tags", ["tag_id"], unique=False)

    op.create_table(
        "item_collections",
        sa.Column("item_id", sa.Integer(), nullable=False),
        sa.Column("collection_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["item_id"], ["items.id"], name="fk_item_collections_item_id_items", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["collection_id"],
            ["collections.id"],
            name="fk_item_collections_collection_id_collections",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("item_id", "collection_id"),
    )
    op.create_index(
        op.f("ix_item_collections_collection_id"),
        "item_collections",
        ["collection_id"],
        unique=False,
    )
