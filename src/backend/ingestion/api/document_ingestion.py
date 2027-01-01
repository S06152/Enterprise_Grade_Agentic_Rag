"""
Enterprise Grade Agentic RAG Platform
Phase 3 - Document Ingestion Retry API

Endpoint:
POST /api/v1/documents/{document_id}/retry-ingestion

Responsibilities:
- Authenticate the caller
- Enforce document-level permissions
- Identify the current document version
- Verify ingestion retry eligibility
- Enforce retry limits
- Prevent concurrent retry scheduling
- Schedule background processing after commit

Excluded:
- Worker leases
- Heartbeats
- Kafka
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
    BackgroundTasks,
    Depends,
    HTTPException,
    status,
)

from sqlalchemy import select
from sqlalchemy.orm import Session


# ============================================================
# Application Imports
# ============================================================

from src.backend.authentication.dependencies.auth_dependencies import get_current_user
from src.backend.core.database.database import get_db
from src.backend.authorization.services.rbac import DocumentPermission

from src.backend.model_registry import User

from src.backend.documents.models.document_version import DocumentVersion
from src.backend.ingestion.models.ingestion_job import IngestionJob

from src.backend.documents.services.document_access import (
    get_authorized_document,
)

from src.backend.ingestion.services.lifecycle.document_ingestion_persistence_service import (
    DocumentIngestionPersistenceService,
    IngestionPersistenceError,
)

from src.backend.ingestion.services.lifecycle.document_ingestion_background_service import (
    execute_document_ingestion,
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
    tags=["Document Ingestion"],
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
# Retry Document Ingestion
# ============================================================

@router.post(
    "/{document_id}/retry-ingestion",
    status_code=status.HTTP_202_ACCEPTED,
)
def retry_document_ingestion(
    document_id: str,
    background_tasks: BackgroundTasks,
    current_user: CurrentUser,
    db: Database,
):
    """
    Retry failed ingestion for an authorized document.

    Rules:
    - Caller must have UPDATE permission.
    - Only the current document version is eligible.
    - Only failed ingestion jobs can be retried.
    - Retry count must remain below max_retries.
    - Retry scheduling must be committed before execution.
    """

    # ========================================================
    # Authorization
    # ========================================================

    document = get_authorized_document(
        db=db,
        user_id=current_user.id,
        document_id=document_id,
        permission_name=DocumentPermission.UPDATE.value,
    )

    authorized_document_id = str(document.id)

    try:

        # ====================================================
        # Current Document Version
        # ====================================================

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
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Current document version was not found."
                ),
            )

        version_number = version.version_number

        # ====================================================
        # Latest Ingestion Job
        # ====================================================

        job = db.scalar(
            select(IngestionJob)
            .where(
                IngestionJob.document_version_id
                == version.id
            )
            .order_by(
                IngestionJob.created_at.desc(),
                IngestionJob.id.desc(),
            )
            .with_for_update()
            .limit(1)
        )

        if job is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "No ingestion job exists for this version."
                ),
            )

        # ====================================================
        # Retry Eligibility
        # ====================================================

        if job.status != "failed":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Only failed ingestion jobs can be retried."
                ),
            )

        # ====================================================
        # Retry Limit
        # ====================================================

        if job.retry_count >= job.max_retries:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Maximum ingestion retry attempts exceeded."
                ),
            )

        # ====================================================
        # Schedule Retry in Database
        # ====================================================

        persistence = DocumentIngestionPersistenceService()

        job_id = str(job.id)

        persistence.schedule_retry(
            db=db,
            job_id=job_id,
        )

        # Flush changes before reading updated values.

        db.flush()

        db.refresh(job)

        retry_count = job.retry_count
        processing_status = job.status

        # ====================================================
        # Commit Retry State
        # ====================================================

        db.commit()

        logger.info(
            "Ingestion retry scheduled: "
            "document_id=%s version=%s job_id=%s retry=%s",
            authorized_document_id,
            version_number,
            job_id,
            retry_count,
        )

    # ========================================================
    # HTTP Errors
    # ========================================================

    except HTTPException:
        db.rollback()
        raise

    # ========================================================
    # Persistence Errors
    # ========================================================

    except IngestionPersistenceError as exc:
        db.rollback()

        logger.warning(
            "Unable to schedule ingestion retry: %s",
            authorized_document_id,
            exc_info=True,
        )

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to schedule ingestion retry.",
        ) from exc

    # ========================================================
    # Unexpected Errors
    # ========================================================

    except Exception as exc:
        db.rollback()

        logger.exception(
            "Unexpected ingestion retry error: %s",
            authorized_document_id,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "An unexpected error occurred while "
                "scheduling document ingestion retry."
            ),
        ) from exc

    # ========================================================
    # Schedule Background Processing After Commit
    # ========================================================

    background_tasks.add_task(
        execute_document_ingestion,
        document_id=authorized_document_id,
        version_number=version_number,
        job_id=job_id,
    )

    # ========================================================
    # Response
    # ========================================================

    return {
        "document_id": authorized_document_id,
        "version_number": version_number,
        "ingestion_job_id": job_id,
        "retry_count": retry_count,
        "processing_status": processing_status,
        "message": "Document ingestion retry accepted.",
    }