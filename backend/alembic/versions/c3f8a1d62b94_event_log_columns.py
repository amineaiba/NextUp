"""event log columns

Revision ID: c3f8a1d62b94
Revises: b7d2e05a4c18
Create Date: 2026-12-25 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'c3f8a1d62b94'
down_revision: Union[str, None] = 'b7d2e05a4c18'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

OLD_TYPES = ["joined", "called", "skipped", "no_show", "done"]
NEW_TYPES = [
    "queue_opened",
    "queue_stopped",
    "queue_reopened",
    "queue_ended",
    "joined",
    "added",
    "called",
    "called_out_of_order",
    "done",
    "no_show",
    "put_back",
    "left",
    "removed",
]


def _set_event_types(old: list[str], new: list[str]) -> None:
    op.drop_constraint("queue_event_type", "queue_events", type_="check")
    op.alter_column(
        "queue_events",
        "event_type",
        existing_type=sa.VARCHAR(length=max(len(v) for v in old)),
        type_=sa.VARCHAR(length=max(len(v) for v in new)),
        existing_nullable=False,
    )
    op.create_check_constraint(
        "queue_event_type", "queue_events", sa.column("event_type").in_(new)
    )


def upgrade() -> None:
    _set_event_types(OLD_TYPES, NEW_TYPES)

    op.add_column("queue_events", sa.Column("queue_id", sa.UUID(), nullable=True))
    op.execute(
        "UPDATE queue_events SET queue_id = queue_entries.queue_id "
        "FROM queue_entries WHERE queue_entries.id = queue_events.queue_entry_id"
    )
    op.alter_column("queue_events", "queue_id", nullable=False)
    op.create_foreign_key(
        "queue_events_queue_id_fkey",
        "queue_events",
        "queues",
        ["queue_id"],
        ["id"],
        ondelete="CASCADE",
    )

    op.add_column("queue_events", sa.Column("counter_id", sa.UUID(), nullable=True))
    op.create_foreign_key(
        "queue_events_counter_id_fkey",
        "queue_events",
        "counters",
        ["counter_id"],
        ["id"],
    )
    op.alter_column("queue_events", "queue_entry_id", nullable=True)


def downgrade() -> None:
    # The old table cannot hold events without an entry or of a new type.
    events = sa.table(
        "queue_events", sa.column("queue_entry_id"), sa.column("event_type")
    )
    op.execute(
        events.delete().where(
            sa.or_(
                events.c.queue_entry_id.is_(None),
                events.c.event_type.not_in(OLD_TYPES),
            )
        )
    )

    op.alter_column("queue_events", "queue_entry_id", nullable=False)
    op.drop_column("queue_events", "counter_id")
    op.drop_column("queue_events", "queue_id")
    _set_event_types(NEW_TYPES, OLD_TYPES)
