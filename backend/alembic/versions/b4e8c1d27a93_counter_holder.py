"""a counter is held by one account

Revision ID: b4e8c1d27a93
Revises: a7d3e9f15c42
Create Date: 2026-12-25 00:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "b4e8c1d27a93"
down_revision: Union[str, None] = "a7d3e9f15c42"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("counters", sa.Column("held_by_id", sa.UUID(), nullable=True))
    op.create_foreign_key(
        "counters_held_by_id_fkey",
        "counters",
        "accounts",
        ["held_by_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_unique_constraint("uq_counters_held_by", "counters", ["held_by_id"])


def downgrade() -> None:
    # Dropping the column drops its constraints too.
    op.drop_column("counters", "held_by_id")
