"""ticket number and place, one called entry per counter

Revision ID: d8f3a6c25e71
Revises: c9e2f4a17b36
Create Date: 2026-12-25 00:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "d8f3a6c25e71"
down_revision: Union[str, None] = "c9e2f4a17b36"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _check_status(*values: str) -> None:
    op.create_check_constraint(
        "entry_status", "queue_entries", sa.column("status").in_(values)
    )


def upgrade() -> None:
    op.drop_index("ix_queue_entries_queue_status_position", table_name="queue_entries")
    op.alter_column("queue_entries", "position", new_column_name="ticket_number")
    op.add_column("queue_entries", sa.Column("place", sa.Integer(), nullable=True))
    op.execute("UPDATE queue_entries SET place = ticket_number")
    op.alter_column("queue_entries", "place", nullable=False)
    op.create_unique_constraint(
        "uq_queue_entries_queue_ticket", "queue_entries", ["queue_id", "ticket_number"]
    )
    op.create_unique_constraint(
        "uq_queue_entries_queue_place", "queue_entries", ["queue_id", "place"]
    )
    op.create_index(
        "ix_queue_entries_queue_status_place",
        "queue_entries",
        ["queue_id", "status", "place"],
    )

    op.alter_column("queues", "next_position", new_column_name="last_ticket")
    op.add_column(
        "queues",
        sa.Column("last_place", sa.Integer(), server_default="0", nullable=False),
    )
    op.execute("UPDATE queues SET last_place = last_ticket")

    op.drop_constraint("entry_status", "queue_entries", type_="check")
    op.execute("UPDATE queue_entries SET status = 'called' WHERE status = 'serving'")
    op.execute("UPDATE queue_entries SET status = 'no_show' WHERE status = 'skipped'")
    _check_status("waiting", "called", "done", "no_show", "left", "removed")
    # Calling used to leave the previous client as called: only the newest stays.
    op.execute(
        "UPDATE queue_entries SET status = 'done', done_at = now() "
        "WHERE status = 'called' AND id NOT IN ("
        "SELECT DISTINCT ON (counter_id) id FROM queue_entries "
        "WHERE status = 'called' ORDER BY counter_id, called_at DESC NULLS LAST)"
    )
    op.create_index(
        "uq_queue_entries_called_counter",
        "queue_entries",
        ["counter_id"],
        unique=True,
        postgresql_where=sa.text("status = 'called'"),
    )

    op.alter_column(
        "queue_events", "created_at", server_default=sa.text("clock_timestamp()")
    )


def downgrade() -> None:
    op.alter_column("queue_events", "created_at", server_default=sa.text("now()"))

    op.drop_index("uq_queue_entries_called_counter", table_name="queue_entries")
    op.drop_constraint("entry_status", "queue_entries", type_="check")
    op.execute(
        "UPDATE queue_entries SET status = 'skipped' WHERE status IN ('left', 'removed')"
    )
    _check_status("waiting", "called", "serving", "done", "no_show", "skipped")

    op.drop_column("queues", "last_place")
    op.alter_column("queues", "last_ticket", new_column_name="next_position")

    op.drop_index("ix_queue_entries_queue_status_place", table_name="queue_entries")
    op.drop_constraint("uq_queue_entries_queue_ticket", "queue_entries", type_="unique")
    # Dropping the column drops its constraint too.
    op.drop_column("queue_entries", "place")
    op.alter_column("queue_entries", "ticket_number", new_column_name="position")
    op.create_index(
        "ix_queue_entries_queue_status_position",
        "queue_entries",
        ["queue_id", "status", "position"],
    )
