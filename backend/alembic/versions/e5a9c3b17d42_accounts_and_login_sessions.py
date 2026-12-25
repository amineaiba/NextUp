"""accounts and login sessions

Revision ID: e5a9c3b17d42
Revises: c3f8a1d62b94
Create Date: 2026-12-25 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'e5a9c3b17d42'
down_revision: Union[str, None] = 'c3f8a1d62b94'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "accounts",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("business_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column("password_hash", sa.String(), nullable=False),
        sa.Column(
            "role",
            sa.Enum(
                "owner",
                "staff",
                name="account_role",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("email = lower(email)", name="ck_accounts_email_lower"),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email", name="uq_accounts_email"),
    )
    op.create_table(
        "login_sessions",
        sa.Column("token_hash", sa.String(), nullable=False),
        sa.Column("account_id", sa.UUID(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["accounts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("token_hash"),
    )

    op.add_column("queue_events", sa.Column("account_id", sa.UUID(), nullable=True))
    op.create_foreign_key(
        "queue_events_account_id_fkey",
        "queue_events",
        "accounts",
        ["account_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.drop_column("businesses", "email")


def downgrade() -> None:
    op.add_column("businesses", sa.Column("email", sa.String(), nullable=True))
    # Give each business its owner's email back. '' when it has no account.
    op.execute(
        "UPDATE businesses SET email = COALESCE("
        "(SELECT email FROM accounts WHERE accounts.business_id = businesses.id "
        "AND accounts.role = 'owner' ORDER BY accounts.created_at LIMIT 1), '')"
    )
    op.alter_column("businesses", "email", nullable=False)

    op.drop_column("queue_events", "account_id")
    op.drop_table("login_sessions")
    op.drop_table("accounts")
