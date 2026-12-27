"""Initial application schema.

Revision ID: 001_initial_schema
Revises:
"""

import uuid

from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = "001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:

    # ----------------------------------------
    # Users
    # ----------------------------------------

    op.create_table(
        "users",

        sa.Column(
            "id",
            sa.String(36),
            primary_key=True,
        ),

        sa.Column(
            "email",
            sa.String(255),
            nullable=False,
        ),

        sa.Column(
            "hashed_password",
            sa.String(255),
            nullable=False,
        ),

        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    op.create_index(
        "ix_users_email",
        "users",
        ["email"],
        unique=True,
    )

    # ----------------------------------------
    # Roles
    # ----------------------------------------

    op.create_table(
        "roles",

        sa.Column(
            "id",
            sa.String(36),
            primary_key=True,
        ),

        sa.Column(
            "name",
            sa.String(50),
            nullable=False,
            unique=True,
        ),

        sa.Column(
            "description",
            sa.String(255),
            nullable=True,
        ),
    )

    # ----------------------------------------
    # Permissions
    # ----------------------------------------

    op.create_table(
        "permissions",

        sa.Column(
            "id",
            sa.String(36),
            primary_key=True,
        ),

        sa.Column(
            "name",
            sa.String(100),
            nullable=False,
            unique=True,
        ),

        sa.Column(
            "description",
            sa.String(255),
            nullable=True,
        ),
    )

    # ----------------------------------------
    # User Roles
    # ----------------------------------------

    op.create_table(
        "user_roles",

        sa.Column(
            "user_id",
            sa.String(36),
            sa.ForeignKey(
                "users.id",
                ondelete="CASCADE",
            ),
            primary_key=True,
        ),

        sa.Column(
            "role_id",
            sa.String(36),
            sa.ForeignKey(
                "roles.id",
                ondelete="CASCADE",
            ),
            nullable=False,
        ),
    )

    # ----------------------------------------
    # Role Permissions
    # ----------------------------------------

    op.create_table(
        "role_permissions",

        sa.Column(
            "role_id",
            sa.String(36),
            sa.ForeignKey(
                "roles.id",
                ondelete="CASCADE",
            ),
            primary_key=True,
        ),

        sa.Column(
            "permission_id",
            sa.String(36),
            sa.ForeignKey(
                "permissions.id",
                ondelete="CASCADE",
            ),
            primary_key=True,
        ),
    )

    # ----------------------------------------
    # Documents
    # ----------------------------------------

    op.create_table(
        "documents",

        sa.Column(
            "id",
            sa.String(36),
            primary_key=True,
        ),

        sa.Column(
            "owner_user_id",
            sa.String(36),
            sa.ForeignKey(
                "users.id",
                ondelete="RESTRICT",
            ),
            nullable=False,
        ),

        sa.Column(
            "filename",
            sa.String(255),
            nullable=False,
        ),

        sa.Column(
            "file_type",
            sa.String(100),
            nullable=False,
        ),

        sa.Column(
            "storage_key",
            sa.Text(),
            nullable=False,
        ),

        sa.Column(
            "metadata",
            sa.JSON(),
            nullable=False,
        ),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),

        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    op.create_index(
        "ix_documents_owner_user_id",
        "documents",
        ["owner_user_id"],
    )

    op.create_index(
        "ix_documents_owner_created",
        "documents",
        ["owner_user_id", "created_at"],
    )


def downgrade() -> None:

    op.drop_index(
        "ix_documents_owner_created",
        table_name="documents",
    )

    op.drop_index(
        "ix_documents_owner_user_id",
        table_name="documents",
    )

    op.drop_table("documents")

    op.drop_table("role_permissions")

    op.drop_table("user_roles")

    op.drop_table("permissions")

    op.drop_table("roles")

    op.drop_index(
        "ix_users_email",
        table_name="users",
    )

    op.drop_table("users")