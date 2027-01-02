"""
Enterprise Grade Agentic RAG Platform

Phase 3 - Document Management and Ingestion
Phase 4 - pgvector Document Lifecycle Integration

Endpoints:
    GET    /api/v1/documents
    GET    /api/v1/documents/search
    POST   /api/v1/documents/upload
    PUT    /api/v1/documents/{document_id}/replace
    GET    /api/v1/documents/{document_id}/download
    DELETE /api/v1/documents/{document_id}
    GET    /api/v1/documents/{document_id}

Features:
- JWT authentication
- Document-level RBAC
- Admin and Employee ownership rules
- Multi-format document validation
- SHA-256 duplicate detection
- Supabase Storage integration
- Neon PostgreSQL metadata persistence
- Document versioning
- Version-specific ingestion jobs
- Background ingestion execution
- Filename search
- Latest-version download
- Download integrity verification
- Multi-version deletion
- Chunk and ingestion-job cleanup
- pgvector embedding cleanup on replacement and deletion

Important:
- FastAPI BackgroundTasks are best-effort.
- Background processing is not durable across restarts.
- Kafka ingestion workers belong to Phase 10.
- Phase 4 uses Neon PostgreSQL + pgvector.
"""

# ============================================================
# Standard Library
# ============================================================

import hashlib
import io
import logging
import uuid

from typing import Annotated
from urllib.parse import quote


# ============================================================
# FastAPI Imports
# ============================================================

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    HTTPException,
    Query,
    UploadFile,
    status,
)

from fastapi.responses import StreamingResponse


# ============================================================
# SQLAlchemy Imports
# ============================================================

from sqlalchemy import delete, select
from sqlalchemy.orm import Session


# ============================================================
# Application Imports
# ============================================================

from src.backend.authentication.dependencies.auth_dependencies import (
    get_current_user,
)

from src.backend.core.config import get_settings

from src.backend.core.database.database import get_db

from src.backend.authorization.services.rbac import (
    DocumentPermission,
)

from src.backend.model_registry import (
    Document,
    DocumentVersion,
    User,
)

from src.backend.ingestion.models.document_chunk import DocumentChunk

from src.backend.ingestion.models.ingestion_job import IngestionJob

from src.backend.vector_store.models.document_embedding import (
    DocumentEmbedding,
)

from src.backend.documents.schemas.document import DocumentResponse

from src.backend.documents.services.document_access import (
    get_authorized_document,
    get_authorized_documents_query,
    require_permission,
)

from src.backend.documents.services.document_storage_service import (
    DocumentStorageError,
    DocumentStorageService,
    StorageValidationError,
    get_document_storage_service,
)

from src.backend.documents.services.document_validation_service import (
    DocumentValidationError,
    DocumentValidationService,
    ValidatedDocument,
)

from src.backend.ingestion.services.lifecycle.document_ingestion_persistence_service import (
    DocumentIngestionPersistenceService,
)

from src.backend.ingestion.services.lifecycle.document_ingestion_background_service import (
    execute_document_ingestion,
)


# ============================================================
# Configuration
# ============================================================

logger = logging.getLogger(__name__)

settings = get_settings()


# ============================================================
# Router
# ============================================================

router = APIRouter(
    prefix="/api/v1/documents",
    tags=["Documents"],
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

Storage = Annotated[
    DocumentStorageService,
    Depends(get_document_storage_service),
]


# ============================================================
# Multi-format Validation
# ============================================================

def read_document(
    file: UploadFile,
) -> ValidatedDocument:
    """Read and validate an uploaded document."""

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    try:
        content = file.file.read(max_bytes + 1)

    except Exception as exc:
        logger.exception(
            "Unable to read uploaded document."
        )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to read uploaded file.",
        ) from exc

    finally:
        file.file.close()

    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File exceeds the maximum upload size.",
        )

    validator = DocumentValidationService()

    try:
        return validator.validate(
            filename=file.filename or "",
            content=content,
            declared_content_type=(
                file.content_type
                if file.content_type not in (
                    None,
                    "",
                    "application/octet-stream",
                )
                else None
            ),
        )

    except DocumentValidationError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from exc


# ============================================================
# Duplicate Detection
# ============================================================

def check_duplicate_document(
    db: Session,
    owner_user_id: str,
    checksum_sha256: str,
    exclude_document_id: str | None = None,
) -> None:
    """Detect identical content within one owner's documents."""

    stmt = (
        select(DocumentVersion.id)
        .join(
            Document,
            DocumentVersion.document_id == Document.id,
        )
        .where(
            Document.owner_user_id == owner_user_id,
            DocumentVersion.checksum_sha256 == checksum_sha256,
        )
    )

    if exclude_document_id is not None:
        stmt = stmt.where(
            Document.id != exclude_document_id
        )

    existing = db.scalar(stmt.limit(1))

    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "An identical document already exists "
                "in your document collection."
            ),
        )


# ============================================================
# Storage Upload
# ============================================================

def save_original(
    storage: DocumentStorageService,
    owner_id: str,
    document_id: str,
    version_number: int,
    validated: ValidatedDocument,
):
    """Upload validated content to private Supabase Storage."""

    try:
        return storage.upload_document(
            owner_user_id=owner_id,
            document_id=document_id,
            version_number=version_number,
            filename=validated.filename,
            content=validated.content,
            content_type=validated.content_type,
        )

    except StorageValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except DocumentStorageError as exc:
        logger.exception(
            "Supabase document upload failed."
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Document storage is unavailable.",
        ) from exc


# ============================================================
# Storage Cleanup
# ============================================================

def cleanup_object(
    storage: DocumentStorageService,
    storage_key: str,
) -> None:
    """Attempt cleanup after failed metadata persistence."""

    try:
        storage.delete_document(storage_key)

    except DocumentStorageError:
        logger.exception(
            "Storage cleanup failed; reconciliation required."
        )


# ============================================================
# Ingestion Job
# ============================================================

def create_document_ingestion_job(
    db: Session,
    document_id: str,
    version_number: int,
) -> IngestionJob:
    """Create a version-specific ingestion job."""

    persistence = DocumentIngestionPersistenceService()

    return persistence.create_job(
        db=db,
        document_id=document_id,
        version_number=version_number,
        max_retries=3,
    )


# ============================================================
# Background Ingestion
# ============================================================

def schedule_document_ingestion(
    background_tasks: BackgroundTasks,
    document_id: str,
    version_number: int,
    job_id: str,
) -> None:
    """Schedule ingestion after successful metadata commit."""

    background_tasks.add_task(
        execute_document_ingestion,
        document_id=document_id,
        version_number=version_number,
        job_id=job_id,
    )


# ============================================================
# Check Active Ingestion
# ============================================================

def has_active_ingestion(
    db: Session,
    document_id: str,
) -> bool:
    """Check whether any version is actively processing."""

    active_statuses = {
        "validating",
        "parsing",
        "extracting",
        "chunking",
        "pending_retry",
    }

    stmt = (
        select(IngestionJob.id)
        .where(
            IngestionJob.document_id == document_id,
            IngestionJob.status.in_(active_statuses),
        )
        .limit(1)
    )

    return db.scalar(stmt) is not None


# ============================================================
# List Documents
# ============================================================

@router.get(
    "",
    response_model=list[DocumentResponse],
    status_code=status.HTTP_200_OK,
)
def list_documents(
    current_user: CurrentUser,
    db: Database,
):
    """List authorized documents."""

    stmt = get_authorized_documents_query(
        db=db,
        user_id=current_user.id,
        permission_name=DocumentPermission.LIST.value,
    )

    return db.scalars(stmt).all()


# ============================================================
# Search Documents
# ============================================================

@router.get(
    "/search",
    response_model=list[DocumentResponse],
    status_code=status.HTTP_200_OK,
)
def search_documents(
    current_user: CurrentUser,
    db: Database,
    q: str = Query(
        min_length=1,
        max_length=150,
    ),
    limit: int = Query(
        default=50,
        ge=1,
        le=100,
    ),
):
    """Search authorized document filenames."""

    query_text = q.strip()

    if not query_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Search query cannot be empty.",
        )

    stmt = get_authorized_documents_query(
        db=db,
        user_id=current_user.id,
        permission_name=DocumentPermission.SEARCH.value,
    )

    escaped = (
        query_text
        .replace("\\", "\\\\")
        .replace("%", "\\%")
        .replace("_", "\\_")
    )

    stmt = (
        stmt.where(
            Document.filename.ilike(
                f"%{escaped}%",
                escape="\\",
            )
        )
        .order_by(
            Document.created_at.desc()
        )
        .limit(limit)
    )

    return db.scalars(stmt).all()


# ============================================================
# Upload Document
# ============================================================

@router.post(
    "/upload",
    status_code=status.HTTP_201_CREATED,
)
def upload_document(
    background_tasks: BackgroundTasks,
    current_user: CurrentUser,
    db: Database,
    storage: Storage,
    file: UploadFile = File(...),
):
    """Upload a document and create its ingestion job."""

    require_permission(
        db=db,
        user_id=current_user.id,
        permission_name=DocumentPermission.UPLOAD.value,
    )

    validated = read_document(file)

    check_duplicate_document(
        db=db,
        owner_user_id=str(current_user.id),
        checksum_sha256=validated.checksum_sha256,
    )

    document_id = str(uuid.uuid4())
    owner_id = str(current_user.id)

    stored = save_original(
        storage=storage,
        owner_id=owner_id,
        document_id=document_id,
        version_number=1,
        validated=validated,
    )

    committed = False

    try:
        document = Document(
            id=document_id,
            owner_user_id=owner_id,
            filename=validated.filename,
            file_type=validated.content_type,
            storage_key=stored.storage_key,
            document_metadata={
                "storage_provider": "supabase",
                "storage_bucket": stored.bucket,
                "checksum_sha256": stored.checksum_sha256,
                "file_size_bytes": stored.file_size_bytes,
                "current_version": 1,
            },
        )

        version = DocumentVersion(
            id=str(uuid.uuid4()),
            document_id=document_id,
            version_number=1,
            storage_bucket=stored.bucket,
            storage_key=stored.storage_key,
            original_filename=validated.filename,
            mime_type=stored.content_type,
            file_size_bytes=stored.file_size_bytes,
            checksum_sha256=stored.checksum_sha256,
            processing_status="uploaded",
        )

        db.add(document)
        db.flush()

        db.add(version)
        db.flush()

        job = create_document_ingestion_job(
            db=db,
            document_id=document_id,
            version_number=1,
        )

        job_id = str(job.id)

        db.commit()
        committed = True

    except Exception as exc:
        db.rollback()

        logger.exception(
            "Document upload metadata persistence failed."
        )

        if not committed:
            cleanup_object(
                storage,
                stored.storage_key,
            )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Unable to save document metadata "
                "and ingestion job."
            ),
        ) from exc

    schedule_document_ingestion(
        background_tasks=background_tasks,
        document_id=document_id,
        version_number=1,
        job_id=job_id,
    )

    return {
        "document_id": document_id,
        "version_number": 1,
        "filename": validated.filename,
        "file_size_bytes": stored.file_size_bytes,
        "checksum_sha256": stored.checksum_sha256,
        "processing_status": "uploaded",
        "ingestion_job_id": job_id,
        "message": (
            "Document uploaded successfully. "
            "Ingestion processing has been requested."
        ),
    }


# ============================================================
# Replace Document
# ============================================================

@router.put(
    "/{document_id}/replace",
    status_code=status.HTTP_200_OK,
)
def replace_document(
    document_id: str,
    background_tasks: BackgroundTasks,
    current_user: CurrentUser,
    db: Database,
    storage: Storage,
    file: UploadFile = File(...),
):
    """Replace a document while preserving version history."""

    require_permission(
        db=db,
        user_id=current_user.id,
        permission_name=DocumentPermission.UPDATE.value,
    )

    validated = read_document(file)

    stored = None
    committed = False

    try:
        authorized_document = get_authorized_document(
            db=db,
            user_id=current_user.id,
            document_id=document_id,
            permission_name=DocumentPermission.UPDATE.value,
        )

        stmt = (
            select(Document)
            .where(
                Document.id == authorized_document.id
            )
            .with_for_update()
        )

        document = db.scalar(stmt)

        if document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )

        if has_active_ingestion(
            db=db,
            document_id=str(document.id),
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Document processing is in progress. "
                    "Please retry replacement after processing."
                ),
            )

        current_version = db.scalar(
            select(DocumentVersion)
            .where(
                DocumentVersion.document_id == document.id
            )
            .order_by(
                DocumentVersion.version_number.desc()
            )
            .limit(1)
        )

        if current_version is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Document version history is missing.",
            )

        if (
            current_version.checksum_sha256
            == validated.checksum_sha256
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Replacement file is identical "
                    "to the current document version."
                ),
            )

        check_duplicate_document(
            db=db,
            owner_user_id=str(document.owner_user_id),
            checksum_sha256=validated.checksum_sha256,
            exclude_document_id=str(document.id),
        )

        new_version_number = current_version.version_number + 1

        stored = save_original(
            storage=storage,
            owner_id=str(document.owner_user_id),
            document_id=str(document.id),
            version_number=new_version_number,
            validated=validated,
        )

        new_version = DocumentVersion(
            id=str(uuid.uuid4()),
            document_id=document.id,
            version_number=new_version_number,
            storage_bucket=stored.bucket,
            storage_key=stored.storage_key,
            original_filename=validated.filename,
            mime_type=stored.content_type,
            file_size_bytes=stored.file_size_bytes,
            checksum_sha256=stored.checksum_sha256,
            processing_status="uploaded",
        )

        document.filename = validated.filename
        document.file_type = stored.content_type
        document.storage_key = stored.storage_key

        document.document_metadata = {
            **(document.document_metadata or {}),
            "storage_provider": "supabase",
            "storage_bucket": stored.bucket,
            "checksum_sha256": stored.checksum_sha256,
            "file_size_bytes": stored.file_size_bytes,
            "current_version": new_version_number,
        }

        db.add(new_version)
        db.flush()

        job = create_document_ingestion_job(
            db=db,
            document_id=str(document.id),
            version_number=new_version_number,
        )

        job_id = str(job.id)

        # ====================================================
        # Phase 4 - Remove Previous Version Embeddings
        # ====================================================

        db.execute(
            delete(DocumentEmbedding).where(
                DocumentEmbedding.document_id == document.id,
                DocumentEmbedding.document_version_id
                == current_version.id,
            )
        )

        db.flush()

        # ====================================================
        # Commit Metadata and Vector Lifecycle Changes
        # ====================================================

        db.commit()
        committed = True

    except HTTPException:
        db.rollback()

        if stored is not None and not committed:
            cleanup_object(
                storage,
                stored.storage_key,
            )

        raise

    except Exception as exc:
        db.rollback()

        if stored is not None and not committed:
            cleanup_object(
                storage,
                stored.storage_key,
            )

        logger.exception(
            "Document replacement failed."
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to replace document.",
        ) from exc

    schedule_document_ingestion(
        background_tasks=background_tasks,
        document_id=document_id,
        version_number=new_version_number,
        job_id=job_id,
    )

    return {
        "document_id": document_id,
        "version_number": new_version_number,
        "filename": validated.filename,
        "processing_status": "uploaded",
        "ingestion_job_id": job_id,
        "message": (
            "Document replaced successfully. "
            "Ingestion processing has been requested."
        ),
    }


# ============================================================
# Download Document
# ============================================================

@router.get(
    "/{document_id}/download",
    response_class=StreamingResponse,
    status_code=status.HTTP_200_OK,
)
def download_document(
    document_id: str,
    current_user: CurrentUser,
    db: Database,
    storage: Storage,
):
    """Download the latest authorized document version."""

    document = get_authorized_document(
        db=db,
        user_id=current_user.id,
        document_id=document_id,
        permission_name=DocumentPermission.VIEW.value,
    )

    version = db.scalar(
        select(DocumentVersion)
        .where(
            DocumentVersion.document_id == document.id,
            DocumentVersion.storage_key == document.storage_key,
        )
        .limit(1)
    )

    if version is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Document version metadata unavailable.",
        )

    if version.storage_bucket != storage.bucket:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Storage bucket mismatch.",
        )

    try:
        content = storage.download_document(
            version.storage_key
        )

    except DocumentStorageError as exc:
        logger.exception(
            "Document download failed."
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Document storage is unavailable.",
        ) from exc

    if (
        len(content) != version.file_size_bytes
        or hashlib.sha256(content).hexdigest()
        != version.checksum_sha256
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Document integrity verification failed.",
        )

    encoded_filename = quote(
        version.original_filename,
        safe="",
    )

    return StreamingResponse(
        io.BytesIO(content),
        media_type=version.mime_type,
        headers={
            "Content-Disposition": (
                f"attachment; filename*=UTF-8''{encoded_filename}"
            ),
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Length": str(len(content)),
        },
    )


# ============================================================
# Delete Document and All Versions
# ============================================================

@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_document(
    document_id: str,
    current_user: CurrentUser,
    db: Database,
    storage: Storage,
):
    """Delete an authorized document and all registered versions."""

    authorized_document = get_authorized_document(
        db=db,
        user_id=current_user.id,
        document_id=document_id,
        permission_name=DocumentPermission.DELETE.value,
    )

    try:
        stmt = (
            select(Document)
            .where(
                Document.id == authorized_document.id
            )
            .with_for_update()
        )

        document = db.scalar(stmt)

        if document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )

        if has_active_ingestion(
            db=db,
            document_id=str(document.id),
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Document processing is in progress. "
                    "Please retry deletion after processing."
                ),
            )

        versions = db.scalars(
            select(DocumentVersion)
            .where(
                DocumentVersion.document_id == document.id
            )
            .order_by(
                DocumentVersion.version_number.asc()
            )
        ).all()

        if not versions:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Document version metadata is missing.",
            )

        storage_keys = []

        for version in versions:
            if version.storage_bucket != storage.bucket:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Document storage bucket mismatch.",
                )

            if not version.storage_key:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Invalid document version storage key.",
                )

            storage_keys.append(version.storage_key)

        if document.storage_key not in storage_keys:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Current document version is inconsistent.",
            )

        # ====================================================
        # Delete and Verify Supabase Objects
        # ====================================================

        try:
            storage.delete_document_versions(
                storage_keys
            )

        except DocumentStorageError as exc:
            logger.exception(
                "Multi-version storage deletion failed "
                "for document %s",
                document_id,
            )

            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    "Document deletion is incomplete. "
                    "Please retry after checking storage availability."
                ),
            ) from exc

        # ====================================================
        # Phase 4 - Delete All Document Embeddings
        # ====================================================

        db.execute(
            delete(DocumentEmbedding).where(
                DocumentEmbedding.document_id == document.id
            )
        )

        db.flush()

        # ====================================================
        # Phase 3 - Delete Document Chunks
        # ====================================================

        db.execute(
            delete(DocumentChunk).where(
                DocumentChunk.document_id == document.id
            )
        )

        # ====================================================
        # Phase 3 - Delete Ingestion Jobs
        # ====================================================

        db.execute(
            delete(IngestionJob).where(
                IngestionJob.document_id == document.id
            )
        )

        db.flush()

        # ====================================================
        # Delete Document Versions
        # ====================================================

        for version in versions:
            db.delete(version)

        db.flush()

        # ====================================================
        # Delete Parent Document
        # ====================================================

        db.delete(document)

        db.commit()

    except HTTPException:
        db.rollback()
        raise

    except Exception as exc:
        db.rollback()

        logger.exception(
            "Multi-version document deletion failed: %s",
            document_id,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Document deletion could not be completed. "
                "Administrator reconciliation may be required."
            ),
        ) from exc

    logger.info(
        "Document and registered versions deleted: %s",
        document_id,
    )

    return None


# ============================================================
# View Document Metadata
# ============================================================

@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
    status_code=status.HTTP_200_OK,
)
def get_document(
    document_id: str,
    current_user: CurrentUser,
    db: Database,
):
    """Retrieve metadata for an authorized document."""

    return get_authorized_document(
        db=db,
        user_id=current_user.id,
        document_id=document_id,
        permission_name=DocumentPermission.VIEW.value,
    )