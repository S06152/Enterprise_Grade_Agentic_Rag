"""
Enterprise Grade Agentic RAG Platform
Phase 3.9 - Document Processing Status API

Endpoint:
GET /api/v1/documents/{document_id}/processing-status

Responsibilities:
- Enforce JWT authentication
- Enforce document-level RBAC
- Retrieve current document version
- Retrieve latest ingestion-job status
- Retrieve persisted chunk count
- Return processing status to Streamlit

This endpoint does not:
- Start ingestion jobs
- Modify document metadata
- Execute OCR
- Generate embeddings
- Write to ChromaDB

Excluded:
- Kafka
- Worker leases
- Heartbeats
- Migration 008
"""

# ============================================================
# Standard Library
# ============================================================

import logging

from typing import Annotated


# ============================================================
# Third-Party Imports
# ============================================================

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from pydantic import BaseModel, ConfigDict

from sqlalchemy import func, select
from sqlalchemy.orm import Session


# ============================================================
# Application Imports
# ============================================================

from src.backend.authentication.dependencies.auth_dependencies import get_current_user
from src.backend.core.database.database import get_db
from src.backend.authorization.services.rbac import DocumentPermission

from src.backend.model_registry import User

from src.backend.documents.models.document_version import DocumentVersion
from src.backend.ingestion.models.document_chunk import DocumentChunk
from src.backend.ingestion.models.ingestion_job import IngestionJob

from src.backend.documents.services.document_access import (
    get_authorized_document,
)


# ============================================================
# Configuration
# ============================================================

logger = logging.getLogger(__name__)


# ============================================================
# Router
# ============================================================

router = APIRouter(
    prefix="/api/v1/documents",
    tags=["Document Processing"],
)


# ============================================================
# Dependencies
# ============================================================

CurrentUser = Annotated[
    User,
    Depends(get_current_user),
]

Database = Annotated[
    Session,
    Depends(get_db),
]


# ============================================================
# Response Schema
# ============================================================

class DocumentProcessingStatusResponse(BaseModel):
    """
    Processing status response for Streamlit.

    All values correspond to the current document version.
    """

    model_config = ConfigDict(from_attributes=True)

    document_id: str

    document_version_id: str

    version_number: int

    processing_status: str

    ingestion_job_id: str | None = None

    retry_count: int = 0

    max_retries: int = 0

    chunk_count: int = 0

    error_message: str | None = None


# ============================================================
# Processing Status Endpoint
# ============================================================

@router.get(
    "/{document_id}/processing-status",
    response_model=DocumentProcessingStatusResponse,
    status_code=status.HTTP_200_OK,
)
def get_document_processing_status(
    document_id: str,
    current_user: CurrentUser,
    db: Database,
):
    """
    Retrieve processing status for an authorized document.

    Employees can access only documents permitted by
    the existing document authorization service.

    Admin access follows existing RBAC rules.

    The endpoint is read-only.
    """

    # ========================================================
    # Step 1: Authorization
    # ========================================================

    document = get_authorized_document(
        db=db,
        user_id=current_user.id,
        document_id=document_id,
        permission_name=DocumentPermission.VIEW.value,
    )

    authorized_document_id = str(document.id)

    # ========================================================
    # Step 2: Retrieve Current Version
    # ========================================================

    version = db.scalar(
        select(DocumentVersion)
        .where(
            DocumentVersion.document_id
            == authorized_document_id,

            DocumentVersion.storage_key
            == document.storage_key,
        )
        .limit(1)
    )

    if version is None:

        logger.warning(
            "Current document version metadata missing: %s",
            authorized_document_id,
        )

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Current document version metadata "
                "is unavailable."
            ),
        )

    # ========================================================
    # Step 3: Retrieve Latest Ingestion Job
    # ========================================================

    job = db.scalar(
        select(IngestionJob)
        .where(
            IngestionJob.document_version_id == version.id
        )
        .order_by(
            IngestionJob.created_at.desc(),
            IngestionJob.id.desc(),
        )
        .limit(1)
    )

    # ========================================================
    # Step 4: Count Persisted Chunks
    # ========================================================

    chunk_count = db.scalar(
        select(func.count(DocumentChunk.id))
        .where(
            DocumentChunk.document_version_id == version.id
        )
    )

    # ========================================================
    # Step 5: Default Values
    # ========================================================

    processing_status = version.processing_status

    ingestion_job_id = None

    retry_count = 0

    max_retries = 0

    error_message = None

    # ========================================================
    # Step 6: Ingestion Job Status
    # ========================================================

    if job is not None:

        ingestion_job_id = str(job.id)

        processing_status = job.status

        retry_count = job.retry_count

        max_retries = job.max_retries

        # Display errors only for failed processing.

        if processing_status == "failed":

            error_message = (
                job.error_message
                or version.processing_error
            )

    else:

        # Fall back to version-level status.

        if processing_status == "failed":

            error_message = version.processing_error

    # ========================================================
    # Step 7: Logging
    # ========================================================

    logger.debug(
        "Document processing status retrieved: "
        "document_id=%s version=%s status=%s chunks=%s",
        authorized_document_id,
        version.version_number,
        processing_status,
        chunk_count or 0,
    )

    # ========================================================
    # Step 8: Response
    # ========================================================

    return DocumentProcessingStatusResponse(
        document_id=authorized_document_id,
        document_version_id=str(version.id),
        version_number=version.version_number,
        processing_status=processing_status,
        ingestion_job_id=ingestion_job_id,
        retry_count=retry_count,
        max_retries=max_retries,
        chunk_count=chunk_count or 0,
        error_message=error_message,
    )