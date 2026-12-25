"""count the no-shows of a queue entry

Revision ID: a1f4c7e90b52
Revises: d8f3a6c25e71
Create Date: 2026-12-25 12:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "a1f4c7e90b52"
down_revision: Union[str, None] = "d8f3a6c25e71"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "queue_entries",
        sa.Column("no_show_count", sa.Integer(), server_default="0", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("queue_entries", "no_show_count")
