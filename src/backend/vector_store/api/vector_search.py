"""
Enterprise Grade Agentic RAG Platform

Phase 4 - Authorized Vector Search API

Responsibilities:
- Authenticate requests using existing JWT authentication.
- Reuse existing document-level RBAC.
- Generate query embeddings using the approved MiniLM model.
- Perform authorized similarity search using Neon pgvector.
- Return only current, successfully processed document chunks.

Excluded:
- BM25
- Hybrid search
- Reciprocal Rank Fusion
- Reranking
"""

import logging
from typing import Annotated, Any

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.backend.authentication.dependencies.auth_dependencies import (
    get_current_user,
)

from src.backend.core.database.database import get_db

from src.backend.authentication.models.user import User

from src.backend.vector_store.authorized_vector_retrieval_service import (
    AuthorizedVectorRetrievalError,
    AuthorizedVectorRetrievalService,
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/v1/vectors",
    tags=["Phase 4 - Vector Search"],
)


CurrentUser = Annotated[
    User,
    Depends(get_current_user),
]

Database = Annotated[
    Session,
    Depends(get_db),
]


class VectorSearchRequest(BaseModel):
    """Request for authorized vector similarity search."""

    query: str = Field(
        min_length=1,
        max_length=2000,
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=100,
    )


class VectorSearchResult(BaseModel):
    """One authorized document-chunk search result."""

    chunk_id: str
    document_id: str
    document_version_id: str
    owner_user_id: str
    tenant_id: str | None = None
    content: str
    distance: float
    embedding_model: str
    embedding_model_version: str


class VectorSearchResponse(BaseModel):
    """Authorized vector-search response."""

    results: list[VectorSearchResult]
    result_count: int


@router.post(
    "/search",
    response_model=VectorSearchResponse,
    status_code=status.HTTP_200_OK,
)
def search_vectors(
    request: VectorSearchRequest,
    current_user: CurrentUser,
    db: Database,
) -> VectorSearchResponse:
    """
    Search document embeddings accessible to the current user.

    User identity is obtained from JWT authentication.

    Document permissions are enforced by the existing
    AuthorizedVectorRetrievalService and document-access layer.
    """

    query_text = request.query.strip()

    if not query_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Search query cannot be empty.",
        )

    retrieval_service = AuthorizedVectorRetrievalService()

    try:
        results: list[dict[str, Any]] = retrieval_service.search(
            db=db,
            user_id=str(current_user.id),
            query=query_text,
            top_k=request.top_k,
        )

        return VectorSearchResponse(
            results=[
                VectorSearchResult.model_validate(result)
                for result in results
            ],
            result_count=len(results),
        )

    except HTTPException:
        # Preserve existing RBAC errors, including HTTP 403.
        raise

    except AuthorizedVectorRetrievalError as exc:
        logger.exception(
            "Authorized vector search failed."
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to complete vector search.",
        ) from exc

    except Exception as exc:
        logger.exception(
            "Unexpected vector-search failure."
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Vector search is temporarily unavailable.",
        ) from exc