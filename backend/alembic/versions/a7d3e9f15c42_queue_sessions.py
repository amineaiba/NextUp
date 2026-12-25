"""a queue is a session, not a day

Revision ID: a7d3e9f15c42
Revises: f1b6d4a90c58
Create Date: 2026-12-25 00:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "a7d3e9f15c42"
down_revision: Union[str, None] = "f1b6d4a90c58"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _resize_status(old: int, new: int) -> None:
    op.alter_column(
        "queues",
        "status",
        existing_type=sa.VARCHAR(length=old),
        type_=sa.VARCHAR(length=new),
        existing_nullable=False,
    )


def _check_status(*values: str) -> None:
    op.create_check_constraint(
        "queue_status", "queues", sa.column("status").in_(values)
    )


def upgrade() -> None:
    op.drop_constraint("uq_queues_service_date", "queues", type_="unique")
    op.add_column(
        "queues",
        sa.Column(
            "opened_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.drop_constraint("queue_status", "queues", type_="check")
    _resize_status(6, 7)
    op.execute("UPDATE queues SET status = 'ended', opened_at = date")
    _check_status("open", "stopped", "ended")
    op.drop_column("queues", "date")
    op.create_index(
        "uq_queues_live_service",
        "queues",
        ["service_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('open', 'stopped')"),
    )


def downgrade() -> None:
    op.drop_index("uq_queues_live_service", table_name="queues")
    op.add_column("queues", sa.Column("date", sa.Date(), nullable=True))
    op.execute("UPDATE queues SET date = opened_at::date")
    # The old schema holds one queue per service per day: only the newest stays.
    op.execute(
        "DELETE FROM queues WHERE id NOT IN ("
        "SELECT DISTINCT ON (service_id, date) id FROM queues "
        "ORDER BY service_id, date, opened_at DESC)"
    )
    op.alter_column("queues", "date", nullable=False)
    op.drop_constraint("queue_status", "queues", type_="check")
    op.execute("UPDATE queues SET status = 'closed' WHERE status <> 'open'")
    _resize_status(7, 6)
    _check_status("open", "closed")
    op.drop_column("queues", "opened_at")
    op.create_unique_constraint(
        "uq_queues_service_date", "queues", ["service_id", "date"]
    )
