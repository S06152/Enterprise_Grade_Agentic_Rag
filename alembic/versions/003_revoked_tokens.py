"""Create revoked access tokens table.

Revision ID: 003_revoked_tokens
Revises: 002_password_resets
"""

from alembic import op
import sqlalchemy as sa


revision = "003_revoked_tokens"
down_revision = "002_password_resets"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create the revoked_tokens table."""

    op.create_table(
        "revoked_tokens",

        sa.Column(
            "jti",
            sa.String(36),
            primary_key=True,
            nullable=False,
        ),

        sa.Column(
            "user_id",
            sa.String(36),
            sa.ForeignKey(
                "users.id",
                ondelete="CASCADE",
            ),
            nullable=False,
        ),

        sa.Column(
            "expires_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),

        sa.Column(
            "revoked_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
    )

    op.create_index(
        "ix_revoked_tokens_user_id",
        "revoked_tokens",
        ["user_id"],
    )


def downgrade() -> None:
    """Remove the revoked_tokens table."""

    op.drop_index(
        "ix_revoked_tokens_user_id",
        table_name="revoked_tokens",
    )

    op.drop_table("revoked_tokens")