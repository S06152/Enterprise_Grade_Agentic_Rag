"""
Enterprise Grade Agentic RAG Platform

Phase 4 - Document Embedding Model

Responsibilities:
- Store 384-dimensional MiniLM embeddings
- Associate embeddings with document chunks
- Preserve document and version references
- Preserve ownership and tenant metadata
- Track embedding model identity and version
- Prevent duplicate embeddings for the same chunk
- Support vector deletion through chunk lifecycle

Database:
    Neon PostgreSQL + pgvector

ORM:
    SQLAlchemy
"""

import uuid

from datetime import datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
)

from pgvector.sqlalchemy import Vector

from src.backend.core.database.database import Base


class DocumentEmbedding(Base):
    """
    Represent the active vector embedding
    associated with one document chunk.
    """

    __tablename__ = "document_embeddings"

    __table_args__ = (
        CheckConstraint(
            "length(embedding_model) > 0",
            name="ck_document_embeddings_model",
        ),
        CheckConstraint(
            "length(embedding_model_version) > 0",
            name="ck_document_embeddings_model_version",
        ),
        Index(
            "ix_document_embeddings_document_version",
            "document_id",
            "document_version_id",
        ),
        Index(
            "ix_document_embeddings_owner",
            "owner_user_id",
        ),
        Index(
            "ix_document_embeddings_tenant",
            "tenant_id",
        ),
        Index(
            "ix_document_embeddings_vector_cosine",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={
                "embedding": "vector_cosine_ops",
            },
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
    # Chunk Identity
    # ==================================================

    chunk_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey(
            "document_chunks.chunk_id",
            ondelete="CASCADE",
        ),
        unique=True,
        nullable=False,
    )

    # ==================================================
    # Document References
    # ==================================================

    document_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
    )

    document_version_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
    )

    # ==================================================
    # Ownership and Tenant
    # ==================================================

    owner_user_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
    )

    tenant_id: Mapped[str | None] = mapped_column(
        String(36),
        nullable=True,
    )

    # ==================================================
    # Vector Embedding
    # ==================================================

    embedding: Mapped[list[float]] = mapped_column(
        Vector(384),
        nullable=False,
    )

    # ==================================================
    # Embedding Model
    # ==================================================

    embedding_model: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    embedding_model_version: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    # ==================================================
    # Creation Timestamp
    # ==================================================

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )