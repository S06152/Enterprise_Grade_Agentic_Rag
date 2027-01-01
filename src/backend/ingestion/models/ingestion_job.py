"""
Enterprise Grade Agentic RAG Platform
Phase 3.9 - Ingestion Job Model

Tracks document processing attempts and failures.

Database: Neon PostgreSQL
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
    String,
    Text,
)

from sqlalchemy.orm import Mapped, mapped_column


# ============================================================
# Application Imports
# ============================================================

from src.backend.core.database.database import Base


# ============================================================
# Ingestion Job Model
# ============================================================

class IngestionJob(Base):
    """Represent one document ingestion processing job."""

    __tablename__ = "ingestion_jobs"

    # ========================================================
    # Constraints and Indexes
    # ========================================================

    __table_args__ = (
        CheckConstraint(
            "retry_count >= 0",
            name="ck_ingestion_jobs_nonnegative_retries",
        ),
        CheckConstraint(
            "max_retries >= 0",
            name="ck_ingestion_jobs_nonnegative_max_retries",
        ),
        CheckConstraint(
            "retry_count <= max_retries",
            name="ck_ingestion_jobs_retry_limit",
        ),
        Index(
            "ix_ingestion_jobs_document_version",
            "document_id",
            "document_version_id",
        ),
        Index(
            "ix_ingestion_jobs_status_created",
            "status",
            "created_at",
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
    # Processing Status
    # ========================================================

    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="uploaded",
    )

    # ========================================================
    # Retry Tracking
    # ========================================================

    retry_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    max_retries: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=3,
    )

    # ========================================================
    # Error Information
    # ========================================================

    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # ========================================================
    # Processing Timestamps
    # ========================================================

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # ========================================================
    # Audit Timestamps
    # ========================================================

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )