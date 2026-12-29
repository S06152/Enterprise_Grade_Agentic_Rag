"""Add user-level JWT token version.

Revision ID: 005_user_token_version
Revises: 004_email_otp_fields
"""

from alembic import op
import sqlalchemy as sa


revision = "005_user_token_version"
down_revision = "004_email_otp_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add token version to existing users."""

    op.add_column(
        "users",
        sa.Column(
            "token_version",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
    )


def downgrade() -> None:
    """Remove token version from users."""

    op.drop_column(
        "users",
        "token_version",
    )