"""
Enterprise Grade Agentic RAG Platform
Phase 3.9 - Document Chunk Model

Stores extracted and chunked document content.

Original documents: Supabase Storage
Chunk metadata and text: Neon PostgreSQL
Vectors: Neon PostgreSQL + pgvector (Phase 4)
"""

# ============================================================
# Standard Library
# ============================================================

import uuid

from datetime import datetime, timezone


# ============================================================
# SQLAlchemy Imports
# ============================================================

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)

from sqlalchemy.orm import Mapped, mapped_column


# ============================================================
# Application Imports
# ============================================================

from src.backend.core.database.database import Base


# ============================================================
# Document Chunk Model
# ============================================================

class DocumentChunk(Base):
    """Represent one extracted document chunk."""

    __tablename__ = "document_chunks"

    __table_args__ = (
        UniqueConstraint(
            "document_version_id",
            "chunk_index",
            name="uq_document_chunks_version_index",
        ),
        UniqueConstraint(
            "chunk_id",
            name="uq_document_chunks_chunk_id",
        ),
        CheckConstraint(
            "chunk_index >= 1",
            name="ck_document_chunks_positive_index",
        ),
        Index(
            "ix_document_chunks_document_version",
            "document_id",
            "document_version_id",
        ),
        Index(
            "ix_document_chunks_owner",
            "owner_user_id",
        ),
    )

    # ========================================================
    # Primary Key
    # ========================================================

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )

    # ========================================================
    # Chunk Identity
    # ========================================================

    chunk_id: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    # ========================================================
    # Document References
    # ========================================================

    document_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "documents.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )

    document_version_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "document_versions.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )

    # ========================================================
    # Chunk Content
    # ========================================================

    chunk_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    content_checksum_sha256: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    # ========================================================
    # Chunk Metadata
    # ========================================================

    chunk_metadata: Mapped[dict] = mapped_column(
        "metadata",
        JSON,
        default=dict,
        nullable=False,
    )

    # ========================================================
    # Ownership and Tenant
    # ========================================================

    owner_user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "users.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )

    tenant_id: Mapped[str | None] = mapped_column(
        String(36),
        nullable=True,
    )

    # ========================================================
    # Chunking Strategy
    # ========================================================

    chunking_strategy_version: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="1.0",
    )

    # ========================================================
    # Creation Timestamp
    # ========================================================

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )