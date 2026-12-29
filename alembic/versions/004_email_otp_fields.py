"""Add email OTP verification fields.

Revision ID: 004_email_otp_fields
Revises: 003_revoked_tokens
"""

from alembic import op
import sqlalchemy as sa


# ==================================================
# Alembic Revision Identifiers
# ==================================================

revision = "004_email_otp_fields"
down_revision = "003_revoked_tokens"
branch_labels = None
depends_on = None


# ==================================================
# Upgrade
# ==================================================

def upgrade() -> None:
    """Add OTP verification fields."""

    op.add_column(
        "password_reset_tokens",
        sa.Column(
            "attempts",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
    )

    op.add_column(
        "password_reset_tokens",
        sa.Column(
            "is_verified",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )


# ==================================================
# Downgrade
# ==================================================

def downgrade() -> None:
    """Remove OTP verification fields."""

    op.drop_column(
        "password_reset_tokens",
        "is_verified",
    )

    op.drop_column(
        "password_reset_tokens",
        "attempts",
    )