"""
Create document_versions table.

Revision ID: 006_document_versions
Revises: 005_user_token_version

Phase 3 - Document Ingestion
"""

from alembic import op
import sqlalchemy as sa


# ==================================================
# Alembic Revision
# ==================================================

revision = "006_document_versions"

down_revision = "005_user_token_version"

branch_labels = None

depends_on = None


# ==================================================
# Upgrade
# ==================================================

def upgrade() -> None:
    """Create document version metadata table."""

    op.create_table(
        "document_versions",

        sa.Column(
            "id",
            sa.String(length=36),
            nullable=False,
        ),

        sa.Column(
            "document_id",
            sa.String(length=36),
            nullable=False,
        ),

        sa.Column(
            "version_number",
            sa.Integer(),
            nullable=False,
        ),

        sa.Column(
            "storage_bucket",
            sa.String(length=255),
            nullable=False,
        ),

        sa.Column(
            "storage_key",
            sa.Text(),
            nullable=False,
        ),

        sa.Column(
            "original_filename",
            sa.String(length=255),
            nullable=False,
        ),

        sa.Column(
            "mime_type",
            sa.String(length=255),
            nullable=False,
        ),

        sa.Column(
            "file_size_bytes",
            sa.BigInteger(),
            nullable=False,
        ),

        sa.Column(
            "checksum_sha256",
            sa.String(length=64),
            nullable=False,
        ),

        sa.Column(
            "processing_status",
            sa.String(length=50),
            nullable=False,
            server_default="uploaded",
        ),

        sa.Column(
            "processing_error",
            sa.Text(),
            nullable=True,
        ),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),

        sa.PrimaryKeyConstraint(
            "id",
        ),

        sa.ForeignKeyConstraint(
            ["document_id"],
            ["documents.id"],
            ondelete="RESTRICT",
        ),

        sa.UniqueConstraint(
            "document_id",
            "version_number",
            name="uq_document_versions_document_version",
        ),

        sa.UniqueConstraint(
            "storage_bucket",
            "storage_key",
            name="uq_document_versions_storage_object",
        ),

        sa.CheckConstraint(
            "version_number >= 1",
            name="ck_document_versions_positive_version",
        ),

        sa.CheckConstraint(
            "file_size_bytes >= 0",
            name="ck_document_versions_nonnegative_size",
        ),
    )

    op.create_index(
        "ix_document_versions_document_id",
        "document_versions",
        ["document_id"],
    )

    op.create_index(
        "ix_document_versions_document_created",
        "document_versions",
        ["document_id", "created_at"],
    )


# ==================================================
# Downgrade
# ==================================================

def downgrade() -> None:
    """Remove document version metadata table."""

    op.drop_index(
        "ix_document_versions_document_created",
        table_name="document_versions",
    )

    op.drop_index(
        "ix_document_versions_document_id",
        table_name="document_versions",
    )

    op.drop_table(
        "document_versions",
    )