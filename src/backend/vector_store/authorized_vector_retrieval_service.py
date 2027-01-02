"""
Enterprise Grade Agentic RAG Platform

Phase 4 - Authorized Vector Retrieval Service

Responsibilities:
- Reuse existing document-level RBAC.
- Generate MiniLM query embeddings.
- Retrieve authorized document vectors.
- Exclude obsolete document versions.
- Exclude unprocessed document versions.
- Return authorized similarity-search results.

Database:
    Neon PostgreSQL + pgvector

AI Framework:
    LangChain

Security:
    User identity must originate from verified JWT authentication.
    Authorization is enforced using existing backend RBAC.
"""

import logging

from typing import Any

from sqlalchemy.orm import Session

from src.backend.authorization.services.rbac import (
    DocumentPermission,
)

from src.backend.documents.services.document_access import (
    get_authorized_documents_query,
)

from src.backend.embedding.embedding_service import (
    EmbeddingService,
)

from src.backend.vector_store.vector_store_service import (
    VectorStoreService,
)


logger = logging.getLogger(__name__)


class AuthorizedVectorRetrievalError(RuntimeError):
    """Raised when authorized vector retrieval fails."""


class AuthorizedVectorRetrievalService:
    """
    Coordinate document-authorized vector search.

    Authentication must already have been performed by FastAPI.
    """

    def __init__(
        self,
        embedding_service: EmbeddingService | None = None,
        vector_store: VectorStoreService | None = None,
    ) -> None:
        self.embedding_service = embedding_service
        self.vector_store = vector_store

    # ==================================================
    # Embedding Service Provider
    # ==================================================

    def _get_embedding_service(self) -> EmbeddingService:
        """Initialize the embedding model when required."""

        if self.embedding_service is None:
            self.embedding_service = EmbeddingService()

        return self.embedding_service

    # ==================================================
    # Vector Store Provider
    # ==================================================

    def _get_vector_store(self) -> VectorStoreService:
        """Initialize the vector store when required."""

        if self.vector_store is None:
            self.vector_store = VectorStoreService()

        return self.vector_store

    # ==================================================
    # Authorized Similarity Search
    # ==================================================

    def search(
        self,
        *,
        db: Session,
        user_id: str,
        query: str,
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        """
        Search current, processed document versions
        that the authenticated user is authorized to search.
        """

        # ====================================================
        # Validate User Identity
        # ====================================================

        if not isinstance(user_id, str) or not user_id.strip():
            raise AuthorizedVectorRetrievalError(
                "Authenticated user ID is required."
            )

        # ====================================================
        # Validate Query
        # ====================================================

        if not isinstance(query, str) or not query.strip():
            raise AuthorizedVectorRetrievalError(
                "Search query cannot be empty."
            )

        # ====================================================
        # Validate Top-K
        # ====================================================

        if not isinstance(top_k, int) or isinstance(top_k, bool):
            raise AuthorizedVectorRetrievalError(
                "top_k must be an integer."
            )

        if not 1 <= top_k <= 100:
            raise AuthorizedVectorRetrievalError(
                "top_k must be between 1 and 100."
            )

        # ====================================================
        # Step 1: Existing RBAC Authorization
        # ====================================================

        # Preserve HTTPException(403) from the existing
        # document-access service.

        authorized_query = get_authorized_documents_query(
            db=db,
            user_id=user_id,
            permission_name=DocumentPermission.SEARCH.value,
        )

        # ====================================================
        # Step 2: Retrieve Authorized Document IDs
        # ====================================================

        authorized_documents = db.scalars(
            authorized_query
        ).all()

        authorized_document_ids = list({
            str(document.id)
            for document in authorized_documents
        })

        if not authorized_document_ids:
            return []

        # ====================================================
        # Step 3: Generate Query Embedding
        # ====================================================

        try:
            query_embedding = (
                self._get_embedding_service().embed_query(
                    query
                )
            )

            # =================================================
            # Step 4: Authorized pgvector Search
            # =================================================

            # Current-version, processing-status and model
            # filters are enforced inside the SQL query
            # before applying top_k.

            results = (
                self._get_vector_store().similarity_search(
                    db=db,
                    query_embedding=query_embedding,
                    authorized_document_ids=(
                        authorized_document_ids
                    ),
                    top_k=top_k,
                )
            )

            logger.info(
                "Authorized vector retrieval completed. "
                "User ID: %s, Results: %s",
                user_id,
                len(results),
            )

            return results

        except Exception as exc:
            logger.exception(
                "Authorized vector retrieval failed."
            )

            raise AuthorizedVectorRetrievalError(
                "Unable to complete authorized vector retrieval."
            ) from exc