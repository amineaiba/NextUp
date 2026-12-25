"""rate limit hits

Revision ID: c9e2f4a17b36
Revises: a7d3e9f15c42
Create Date: 2026-12-25 00:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "c9e2f4a17b36"
down_revision: Union[str, None] = "a7d3e9f15c42"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "rate_limit_hits",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("key_hash", sa.String(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.clock_timestamp(),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_rate_limit_hits_key_hash_created_at",
        "rate_limit_hits",
        ["key_hash", "created_at"],
    )
    op.create_index(
        "ix_rate_limit_hits_created_at", "rate_limit_hits", ["created_at"]
    )


def downgrade() -> None:
    op.drop_table("rate_limit_hits")
