"""
Enterprise Grade Agentic RAG Platform

Phase 4 - PostgreSQL pgvector Store Service

Responsibilities:
- Insert and update 384-dimensional embeddings.
- Delete vectors using chunk identifiers.
- Perform cosine similarity search.
- Apply authorized document and metadata filtering.
- Exclude obsolete and unprocessed document versions.
- Prevent duplicate vectors.
- Track embedding model identity and version.

Database:
    Neon PostgreSQL + pgvector

Security:
    FastAPI must enforce JWT and RBAC.
    Authorized document IDs must originate from trusted
    backend authorization logic.

Transaction Management:
    The caller controls database commits.
"""

import logging
import math
import uuid

from typing import Any, Sequence

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from src.backend.core.config import get_settings

from src.backend.documents.models.document import Document
from src.backend.documents.models.document_version import DocumentVersion

from src.backend.ingestion.models.document_chunk import DocumentChunk

from src.backend.vector_store.models.document_embedding import (
    DocumentEmbedding,
)


logger = logging.getLogger(__name__)


class VectorStoreError(RuntimeError):
    """Raised when vector-store operations fail."""


class VectorStoreValidationError(VectorStoreError):
    """Raised when vector-store input is invalid."""


class VectorStoreService:
    """
    PostgreSQL pgvector storage and similarity-search service.

    The calling service owns the SQLAlchemy transaction.
    """

    def __init__(self) -> None:
        self.settings = get_settings()

        self.embedding_dimensions = (
            self.settings.EMBEDDING_DIMENSIONS
        )

        self.embedding_model = (
            self.settings.EMBEDDING_MODEL_NAME
        )

        self.embedding_model_version = (
            self.settings.EMBEDDING_MODEL_VERSION
        )

        if self.embedding_dimensions != 384:
            raise VectorStoreValidationError(
                "The approved embedding dimension is 384."
            )

    # ==================================================
    # Validate Chunk Identifiers
    # ==================================================

    @staticmethod
    def _validate_chunk_ids(
        chunk_ids: Sequence[str],
    ) -> list[str]:
        """Validate document chunk identifiers."""

        if isinstance(chunk_ids, (str, bytes)):
            raise VectorStoreValidationError(
                "Chunk IDs must be supplied as a sequence."
            )

        validated_ids: list[str] = []

        for chunk_id in chunk_ids:
            if (
                not isinstance(chunk_id, str)
                or not chunk_id.strip()
            ):
                raise VectorStoreValidationError(
                    "Every chunk ID must be a non-empty string."
                )

            validated_ids.append(chunk_id)

        return validated_ids

    # ==================================================
    # Validate Embedding
    # ==================================================

    def _validate_embedding(
        self,
        embedding: Sequence[float],
    ) -> list[float]:
        """Validate a 384-dimensional numeric embedding."""

        if isinstance(embedding, (str, bytes)):
            raise VectorStoreValidationError(
                "Embedding must be a numeric sequence."
            )

        try:
            dimension_count = len(embedding)
        except TypeError as exc:
            raise VectorStoreValidationError(
                "Embedding must be a numeric sequence."
            ) from exc

        if dimension_count != self.embedding_dimensions:
            raise VectorStoreValidationError(
                f"Expected {self.embedding_dimensions} "
                f"dimensions, received {dimension_count}."
            )

        validated_vector: list[float] = []

        for value in embedding:
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
            ):
                raise VectorStoreValidationError(
                    "Embedding contains a non-numeric value."
                )

            numeric_value = float(value)

            if not math.isfinite(numeric_value):
                raise VectorStoreValidationError(
                    "Embedding contains a non-finite value."
                )

            validated_vector.append(numeric_value)

        return validated_vector

    # ==================================================
    # Vector Insertion and Update
    # ==================================================

    def upsert_vectors(
        self,
        *,
        db: Session,
        chunk_ids: Sequence[str],
        embeddings: Sequence[Sequence[float]],
    ) -> int:
        """
        Insert or update vectors for existing document chunks.

        Document metadata comes from trusted PostgreSQL
        DocumentChunk records.

        The caller must commit the transaction.
        """

        validated_ids = self._validate_chunk_ids(chunk_ids)

        if not validated_ids:
            return 0

        if len(validated_ids) != len(embeddings):
            raise VectorStoreValidationError(
                "Chunk IDs and embedding counts must match."
            )

        if len(set(validated_ids)) != len(validated_ids):
            raise VectorStoreValidationError(
                "Duplicate chunk IDs supplied."
            )

        validated_embeddings = [
            self._validate_embedding(vector)
            for vector in embeddings
        ]

        try:
            chunks = db.scalars(
                select(DocumentChunk).where(
                    DocumentChunk.chunk_id.in_(validated_ids)
                )
            ).all()

            chunk_map = {
                chunk.chunk_id: chunk
                for chunk in chunks
            }

            if len(chunk_map) != len(validated_ids):
                raise VectorStoreValidationError(
                    "One or more document chunks were not found."
                )

            count = 0

            for chunk_id, embedding in zip(
                validated_ids,
                validated_embeddings,
            ):
                chunk = chunk_map[chunk_id]

                statement = insert(DocumentEmbedding).values(
                    id=str(uuid.uuid4()),
                    chunk_id=chunk.chunk_id,
                    document_id=chunk.document_id,
                    document_version_id=(
                        chunk.document_version_id
                    ),
                    owner_user_id=chunk.owner_user_id,
                    tenant_id=chunk.tenant_id,
                    embedding=embedding,
                    embedding_model=self.embedding_model,
                    embedding_model_version=(
                        self.embedding_model_version
                    ),
                )

                statement = statement.on_conflict_do_update(
                    index_elements=["chunk_id"],
                    set_={
                        "embedding": embedding,
                        "document_id": chunk.document_id,
                        "document_version_id": (
                            chunk.document_version_id
                        ),
                        "owner_user_id": chunk.owner_user_id,
                        "tenant_id": chunk.tenant_id,
                        "embedding_model": self.embedding_model,
                        "embedding_model_version": (
                            self.embedding_model_version
                        ),
                    },
                )

                db.execute(statement)
                count += 1

            db.flush()

            logger.info(
                "Upserted %s document embeddings.",
                count,
            )

            return count

        except VectorStoreValidationError:
            raise

        except Exception as exc:
            logger.exception(
                "PostgreSQL vector upsert failed."
            )

            raise VectorStoreError(
                "Unable to insert or update document vectors."
            ) from exc

    # ==================================================
    # Vector Deletion
    # ==================================================

    def delete_vectors(
        self,
        *,
        db: Session,
        chunk_ids: Sequence[str],
    ) -> int:
        """
        Delete embeddings associated with chunk IDs.

        This is an internal operation.
        The caller must enforce document permissions.
        """

        validated_ids = self._validate_chunk_ids(chunk_ids)

        if not validated_ids:
            return 0

        try:
            result = db.execute(
                delete(DocumentEmbedding).where(
                    DocumentEmbedding.chunk_id.in_(
                        validated_ids
                    )
                )
            )

            db.flush()

            deleted_count = result.rowcount or 0

            logger.info(
                "Deleted %s document embeddings.",
                deleted_count,
            )

            return deleted_count

        except Exception as exc:
            logger.exception(
                "PostgreSQL vector deletion failed."
            )

            raise VectorStoreError(
                "Unable to delete document vectors."
            ) from exc

    # ==================================================
    # Similarity Search
    # ==================================================

    def similarity_search(
        self,
        *,
        db: Session,
        query_embedding: Sequence[float],
        authorized_document_ids: Sequence[str],
        top_k: int = 5,
        document_version_id: str | None = None,
        owner_user_id: str | None = None,
        tenant_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """
        Search current, processed versions of authorized documents.

        All authorization, version and processing filters
        are applied before PostgreSQL LIMIT.

        The authorized document IDs must be obtained from
        trusted FastAPI authorization logic.
        """

        if not isinstance(top_k, int) or isinstance(top_k, bool):
            raise VectorStoreValidationError(
                "top_k must be an integer."
            )

        if not 1 <= top_k <= 100:
            raise VectorStoreValidationError(
                "top_k must be between 1 and 100."
            )

        authorized_ids = self._validate_chunk_ids(
            authorized_document_ids
        )

        if not authorized_ids:
            return []

        vector = self._validate_embedding(query_embedding)

        try:
            distance = (
                DocumentEmbedding.embedding.cosine_distance(
                    vector
                )
            )

            statement = (
                select(
                    DocumentEmbedding,
                    DocumentChunk.content,
                    distance.label("distance"),
                )
                .join(
                    DocumentChunk,
                    DocumentEmbedding.chunk_id
                    == DocumentChunk.chunk_id,
                )
                .join(
                    DocumentVersion,
                    DocumentEmbedding.document_version_id
                    == DocumentVersion.id,
                )
                .join(
                    Document,
                    DocumentEmbedding.document_id
                    == Document.id,
                )
                .where(
                    # Authorized documents only
                    Document.id.in_(authorized_ids),

                    # Current version only
                    DocumentVersion.storage_key
                    == Document.storage_key,

                    # Successfully processed only
                    DocumentVersion.processing_status
                    == "processed",

                    # Consistent document relationships
                    DocumentChunk.document_id
                    == Document.id,

                    DocumentChunk.document_version_id
                    == DocumentVersion.id,

                    DocumentVersion.document_id
                    == Document.id,

                    # Matching embedding model
                    DocumentEmbedding.embedding_model
                    == self.embedding_model,

                    DocumentEmbedding.embedding_model_version
                    == self.embedding_model_version,
                )
            )

            if document_version_id is not None:
                statement = statement.where(
                    DocumentEmbedding.document_version_id
                    == document_version_id
                )

            if owner_user_id is not None:
                statement = statement.where(
                    Document.owner_user_id == owner_user_id
                )

            if tenant_id is not None:
                statement = statement.where(
                    DocumentChunk.tenant_id == tenant_id,
                    DocumentEmbedding.tenant_id == tenant_id,
                )

            statement = (
                statement
                .order_by(distance)
                .limit(top_k)
            )

            rows = db.execute(statement).all()

            results: list[dict[str, Any]] = []

            for embedding_record, content, score in rows:
                results.append(
                    {
                        "chunk_id": embedding_record.chunk_id,
                        "document_id": embedding_record.document_id,
                        "document_version_id": (
                            embedding_record.document_version_id
                        ),
                        "owner_user_id": (
                            embedding_record.owner_user_id
                        ),
                        "tenant_id": embedding_record.tenant_id,
                        "content": content,
                        "distance": float(score),
                        "embedding_model": (
                            embedding_record.embedding_model
                        ),
                        "embedding_model_version": (
                            embedding_record.embedding_model_version
                        ),
                    }
                )

            return results

        except Exception as exc:
            logger.exception(
                "PostgreSQL vector similarity search failed."
            )

            raise VectorStoreError(
                "Unable to perform vector similarity search."
            ) from exc

    # ==================================================
    # Authorized Vector Retrieval
    # ==================================================

    def get_vectors(
        self,
        *,
        db: Session,
        chunk_ids: Sequence[str],
        authorized_document_ids: Sequence[str],
    ) -> list[DocumentEmbedding]:
        """
        Retrieve current, processed vectors from authorized documents.

        Authorized document IDs must originate from
        trusted FastAPI authorization logic.
        """

        validated_ids = self._validate_chunk_ids(chunk_ids)

        authorized_ids = self._validate_chunk_ids(
            authorized_document_ids
        )

        if not validated_ids or not authorized_ids:
            return []

        try:
            statement = (
                select(DocumentEmbedding)
                .join(
                    DocumentChunk,
                    DocumentEmbedding.chunk_id
                    == DocumentChunk.chunk_id,
                )
                .join(
                    DocumentVersion,
                    DocumentEmbedding.document_version_id
                    == DocumentVersion.id,
                )
                .join(
                    Document,
                    DocumentEmbedding.document_id
                    == Document.id,
                )
                .where(
                    DocumentEmbedding.chunk_id.in_(
                        validated_ids
                    ),
                    Document.id.in_(authorized_ids),
                    DocumentVersion.storage_key
                    == Document.storage_key,
                    DocumentVersion.processing_status
                    == "processed",
                    DocumentVersion.document_id
                    == Document.id,
                    DocumentChunk.document_id
                    == Document.id,
                    DocumentChunk.document_version_id
                    == DocumentVersion.id,
                    DocumentEmbedding.embedding_model
                    == self.embedding_model,
                    DocumentEmbedding.embedding_model_version
                    == self.embedding_model_version,
                )
            )

            return list(db.scalars(statement).all())

        except Exception as exc:
            logger.exception(
                "PostgreSQL vector retrieval failed."
            )

            raise VectorStoreError(
                "Unable to retrieve document vectors."
            ) from exc

    # ==================================================
    # Vector Count
    # ==================================================

    def get_vector_count(
        self,
        *,
        db: Session,
    ) -> int:
        """Return total stored vector count for internal use."""

        try:
            count = db.scalar(
                select(func.count(DocumentEmbedding.id))
            )

            return int(count or 0)

        except Exception as exc:
            logger.exception(
                "Unable to retrieve vector count."
            )

            raise VectorStoreError(
                "Unable to retrieve vector count."
            ) from exc