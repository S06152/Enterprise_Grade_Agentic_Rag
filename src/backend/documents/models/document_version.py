"""
Document version model.

Enterprise Grade Agentic RAG Platform
Phase 3 - Document Ingestion

Stores metadata for individual versions of documents.

Original files are stored in Supabase Storage.
Metadata is stored in Neon PostgreSQL.
"""

import uuid

from datetime import datetime, timezone

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
)

from src.backend.core.database.database import Base


class DocumentVersion(Base):
    """Represent one stored version of a document."""

    __tablename__ = "document_versions"

    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "version_number",
            name="uq_document_versions_document_version",
        ),

        UniqueConstraint(
            "storage_bucket",
            "storage_key",
            name="uq_document_versions_storage_object",
        ),

        CheckConstraint(
            "version_number >= 1",
            name="ck_document_versions_positive_version",
        ),

        CheckConstraint(
            "file_size_bytes >= 0",
            name="ck_document_versions_nonnegative_size",
        ),

        Index(
            "ix_document_versions_document_created",
            "document_id",
            "created_at",
        ),
    )

    # ==================================================
    # Primary Key
    # ==================================================

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )

    # ==================================================
    # Parent Document
    # ==================================================

    document_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "documents.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    # ==================================================
    # Version Information
    # ==================================================

    version_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    # ==================================================
    # Supabase Storage Information
    # ==================================================

    storage_bucket: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    storage_key: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    # ==================================================
    # File Metadata
    # ==================================================

    original_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    mime_type: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    file_size_bytes: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )

    checksum_sha256: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    # ==================================================
    # Processing Status
    # ==================================================

    processing_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="uploaded",
    )

    processing_error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # ==================================================
    # Timestamp
    # ==================================================

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )