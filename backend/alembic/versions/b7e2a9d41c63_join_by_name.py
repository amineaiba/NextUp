"""clients join by name, one active entry per phone

Revision ID: b7e2a9d41c63
Revises: a1f4c7e90b52
Create Date: 2026-12-25 00:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "b7e2a9d41c63"
down_revision: Union[str, None] = "a1f4c7e90b52"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # There is no real data, and an old row has no name to keep.
    op.execute("DELETE FROM queue_entries")
    op.drop_constraint("uq_queue_entries_queue_email", "queue_entries", type_="unique")
    op.drop_column("queue_entries", "email")
    op.drop_column("queue_entries", "push_subscription")
    op.add_column("queue_entries", sa.Column("name", sa.String(), nullable=False))
    op.add_column("queue_entries", sa.Column("phone_hash", sa.String(), nullable=True))
    op.create_index(
        "uq_queue_entries_active_phone",
        "queue_entries",
        ["queue_id", "phone_hash"],
        unique=True,
        postgresql_where=sa.text("status IN ('waiting', 'called')"),
    )


def downgrade() -> None:
    op.drop_index("uq_queue_entries_active_phone", table_name="queue_entries")
    op.drop_column("queue_entries", "phone_hash")
    op.drop_column("queue_entries", "name")
    op.add_column(
        "queue_entries", sa.Column("push_subscription", sa.String(), nullable=True)
    )
    op.add_column("queue_entries", sa.Column("email", sa.String(), nullable=True))
    # The old column is required and unique per queue.
    op.execute("UPDATE queue_entries SET email = id::text")
    op.alter_column("queue_entries", "email", nullable=False)
    op.create_unique_constraint(
        "uq_queue_entries_queue_email", "queue_entries", ["queue_id", "email"]
    )
