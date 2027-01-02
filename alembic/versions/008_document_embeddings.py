"""
Enterprise Grade Agentic RAG Platform

Phase 4 - Document Embeddings

Revision ID: 008_document_embeddings
Revises: 007_document_ingestion

Responsibilities:
- Create document_embeddings table
- Store 384-dimensional pgvector embeddings
- Preserve document chunk relationships
- Support duplicate prevention
- Support document lifecycle cleanup
- Create vector similarity index
"""

from alembic import op

import sqlalchemy as sa

from pgvector.sqlalchemy import Vector


# ==================================================
# Alembic Revision
# ==================================================

revision = "008_document_embeddings"

down_revision = "007_document_ingestion"

branch_labels = None

depends_on = None


# ==================================================
# Upgrade
# ==================================================

def upgrade() -> None:
    """Create Phase 4 document embedding storage."""

    # ==================================================
    # Ensure pgvector Extension
    # ==================================================

    op.execute(
        "CREATE EXTENSION IF NOT EXISTS vector"
    )

    # ==================================================
    # Document Embeddings
    # ==================================================

    op.create_table(
        "document_embeddings",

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
            unique=True,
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
            "embedding",
            Vector(384),
            nullable=False,
        ),

        sa.Column(
            "embedding_model",
            sa.String(length=255),
            nullable=False,
        ),

        sa.Column(
            "embedding_model_version",
            sa.String(length=100),
            nullable=False,
        ),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),

        # ==================================================
        # Foreign Key
        # ==================================================

        sa.ForeignKeyConstraint(
            ["chunk_id"],
            ["document_chunks.chunk_id"],
            ondelete="CASCADE",
        ),

        # ==================================================
        # Check Constraints
        # ==================================================

        sa.CheckConstraint(
            "length(embedding_model) > 0",
            name="ck_document_embeddings_model",
        ),

        sa.CheckConstraint(
            "length(embedding_model_version) > 0",
            name="ck_document_embeddings_model_version",
        ),
    )

    # ==================================================
    # Document and Version Index
    # ==================================================

    op.create_index(
        "ix_document_embeddings_document_version",
        "document_embeddings",
        [
            "document_id",
            "document_version_id",
        ],
    )

    # ==================================================
    # Ownership Index
    # ==================================================

    op.create_index(
        "ix_document_embeddings_owner",
        "document_embeddings",
        ["owner_user_id"],
    )

    # ==================================================
    # Tenant Index
    # ==================================================

    op.create_index(
        "ix_document_embeddings_tenant",
        "document_embeddings",
        ["tenant_id"],
    )

    # ==================================================
    # Vector Similarity Index
    # ==================================================

    op.create_index(
        "ix_document_embeddings_vector_cosine",
        "document_embeddings",
        ["embedding"],
        postgresql_using="hnsw",
        postgresql_ops={
            "embedding": "vector_cosine_ops",
        },
    )


# ==================================================
# Downgrade
# ==================================================

def downgrade() -> None:
    """Remove Phase 4 document embedding storage."""

    op.drop_index(
        "ix_document_embeddings_vector_cosine",
        table_name="document_embeddings",
    )

    op.drop_index(
        "ix_document_embeddings_tenant",
        table_name="document_embeddings",
    )

    op.drop_index(
        "ix_document_embeddings_owner",
        table_name="document_embeddings",
    )

    op.drop_index(
        "ix_document_embeddings_document_version",
        table_name="document_embeddings",
    )

    op.drop_table(
        "document_embeddings"
    )