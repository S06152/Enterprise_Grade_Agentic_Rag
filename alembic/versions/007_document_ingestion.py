"""
Create document_chunks and ingestion_jobs tables.

Enterprise Grade Agentic RAG Platform
Phase 3.9 - Document Ingestion

Revision ID: 007_document_ingestion
Revises: 006_document_versions

Responsibilities:
- Persist document chunks
- Track document ingestion jobs
- Support processing status and retries
- Preserve document version relationships
"""

# ============================================================
# Imports
# ============================================================

from alembic import op
import sqlalchemy as sa


# ============================================================
# Alembic Revision
# ============================================================

revision = "007_document_ingestion"

down_revision = "006_document_versions"

branch_labels = None

depends_on = None


# ============================================================
# Upgrade
# ============================================================

def upgrade() -> None:
    """Create Phase 3 ingestion tables."""

    # ========================================================
    # Document Chunks
    # ========================================================

    op.create_table(
        "document_chunks",

        sa.Column(
            "id",
            sa.String(length=36),
            primary_key=True,
            nullable=False,
        ),

        sa.Column(
            "chunk_id",
            sa.String(length=64),
            nullable=False,
        ),

        sa.Column(
            "document_id",
            sa.String(length=36),
            nullable=False,
        ),

        sa.Column(
            "document_version_id",
            sa.String(length=36),
            nullable=False,
        ),

        sa.Column(
            "chunk_index",
            sa.Integer(),
            nullable=False,
        ),

        sa.Column(
            "content",
            sa.Text(),
            nullable=False,
        ),

        sa.Column(
            "content_checksum_sha256",
            sa.String(length=64),
            nullable=False,
        ),

        sa.Column(
            "metadata",
            sa.JSON(),
            nullable=False,
        ),

        sa.Column(
            "owner_user_id",
            sa.String(length=36),
            nullable=False,
        ),

        sa.Column(
            "tenant_id",
            sa.String(length=36),
            nullable=True,
        ),

        sa.Column(
            "chunking_strategy_version",
            sa.String(length=50),
            nullable=False,
        ),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),

        # ----------------------------------------------------
        # Foreign Keys
        # ----------------------------------------------------

        sa.ForeignKeyConstraint(
            ["document_id"],
            ["documents.id"],
            ondelete="RESTRICT",
        ),

        sa.ForeignKeyConstraint(
            ["document_version_id"],
            ["document_versions.id"],
            ondelete="RESTRICT",
        ),

        sa.ForeignKeyConstraint(
            ["owner_user_id"],
            ["users.id"],
            ondelete="RESTRICT",
        ),

        # ----------------------------------------------------
        # Unique Constraints
        # ----------------------------------------------------

        sa.UniqueConstraint(
            "document_version_id",
            "chunk_index",
            name="uq_document_chunks_version_index",
        ),

        sa.UniqueConstraint(
            "chunk_id",
            name="uq_document_chunks_chunk_id",
        ),

        # ----------------------------------------------------
        # Check Constraints
        # ----------------------------------------------------

        sa.CheckConstraint(
            "chunk_index >= 1",
            name="ck_document_chunks_positive_index",
        ),
    )

    # ========================================================
    # Document Chunk Indexes
    # ========================================================

    op.create_index(
        "ix_document_chunks_document_version",
        "document_chunks",
        [
            "document_id",
            "document_version_id",
        ],
    )

    op.create_index(
        "ix_document_chunks_owner",
        "document_chunks",
        ["owner_user_id"],
    )

    # ========================================================
    # Ingestion Jobs
    # ========================================================

    op.create_table(
        "ingestion_jobs",

        sa.Column(
            "id",
            sa.String(length=36),
            primary_key=True,
            nullable=False,
        ),

        sa.Column(
            "document_id",
            sa.String(length=36),
            nullable=False,
        ),

        sa.Column(
            "document_version_id",
            sa.String(length=36),
            nullable=False,
        ),

        sa.Column(
            "status",
            sa.String(length=50),
            nullable=False,
        ),

        sa.Column(
            "retry_count",
            sa.Integer(),
            nullable=False,
        ),

        sa.Column(
            "max_retries",
            sa.Integer(),
            nullable=False,
        ),

        sa.Column(
            "error_message",
            sa.Text(),
            nullable=True,
        ),

        sa.Column(
            "started_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),

        sa.Column(
            "completed_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),

        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),

        # ----------------------------------------------------
        # Foreign Keys
        # ----------------------------------------------------

        sa.ForeignKeyConstraint(
            ["document_id"],
            ["documents.id"],
            ondelete="RESTRICT",
        ),

        sa.ForeignKeyConstraint(
            ["document_version_id"],
            ["document_versions.id"],
            ondelete="RESTRICT",
        ),

        # ----------------------------------------------------
        # Retry Constraints
        # ----------------------------------------------------

        sa.CheckConstraint(
            "retry_count >= 0",
            name="ck_ingestion_jobs_nonnegative_retries",
        ),

        sa.CheckConstraint(
            "max_retries >= 0",
            name="ck_ingestion_jobs_nonnegative_max_retries",
        ),

        sa.CheckConstraint(
            "retry_count <= max_retries",
            name="ck_ingestion_jobs_retry_limit",
        ),
    )

    # ========================================================
    # Ingestion Job Indexes
    # ========================================================

    op.create_index(
        "ix_ingestion_jobs_document_version",
        "ingestion_jobs",
        [
            "document_id",
            "document_version_id",
        ],
    )

    op.create_index(
        "ix_ingestion_jobs_status_created",
        "ingestion_jobs",
        [
            "status",
            "created_at",
        ],
    )


# ============================================================
# Downgrade
# ============================================================

def downgrade() -> None:
    """Remove Phase 3 ingestion tables."""

    # ========================================================
    # Remove Ingestion Jobs
    # ========================================================

    op.drop_index(
        "ix_ingestion_jobs_status_created",
        table_name="ingestion_jobs",
    )

    op.drop_index(
        "ix_ingestion_jobs_document_version",
        table_name="ingestion_jobs",
    )

    op.drop_table(
        "ingestion_jobs"
    )

    # ========================================================
    # Remove Document Chunks
    # ========================================================

    op.drop_index(
        "ix_document_chunks_owner",
        table_name="document_chunks",
    )

    op.drop_index(
        "ix_document_chunks_document_version",
        table_name="document_chunks",
    )

    op.drop_table(
        "document_chunks"
    )