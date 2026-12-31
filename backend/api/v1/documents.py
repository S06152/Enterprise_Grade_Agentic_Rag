"""
Enterprise Grade Agentic RAG Platform
Phase 3 - Document Management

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
    - PDF upload
    - Filename search
    - Document replacement
    - Version history preservation
    - Current-version download
    - Multi-version deletion
    - SHA-256 integrity verification

Storage:
    Original documents: Supabase Storage
    Document metadata: Neon PostgreSQL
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
# Third-Party Imports
# ============================================================

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    UploadFile,
    status,
)

from fastapi.responses import StreamingResponse

from sqlalchemy import func, select
from sqlalchemy.orm import Session


# ============================================================
# Application Imports
# ============================================================

from backend.core.auth_dependencies import get_current_user
from backend.core.config import get_settings
from backend.core.database import get_db
from backend.core.rbac import DocumentPermission

from backend.models import (
    Document,
    DocumentVersion,
    User,
)

from backend.schemas.document import DocumentResponse

from backend.services.document_access import (
    get_authorized_document,
    get_authorized_documents_query,
    require_permission,
)

from backend.services.document_storage_service import (
    DocumentStorageError,
    DocumentStorageService,
    StorageValidationError,
    get_document_storage_service,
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
# PDF Validation
# ============================================================

def read_pdf(
    file: UploadFile,
) -> tuple[str, bytes]:
    """Validate and read a PDF within the configured size limit."""

    filename = file.filename or ""

    if (
        not filename
        or len(filename) > 255
        or "/" in filename
        or "\\" in filename
        or "\r" in filename
        or "\n" in filename
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid filename.",
        )

    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only PDF files are currently supported.",
        )

    max_bytes = (
        settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    )

    try:
        content = file.file.read(max_bytes + 1)

    except Exception as exc:
        logger.exception(
            "Unable to read uploaded PDF."
        )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to read uploaded file.",
        ) from exc

    finally:
        file.file.close()

    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Empty files are not allowed.",
        )

    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File exceeds the maximum upload size.",
        )

    if not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Invalid PDF signature.",
        )

    return filename, content


# ============================================================
# Storage Upload Helper
# ============================================================

def save_original(
    storage: DocumentStorageService,
    owner_id: str,
    document_id: str,
    version_number: int,
    filename: str,
    content: bytes,
):
    """Upload a document to private Supabase Storage."""

    try:
        return storage.upload_document(
            owner_user_id=owner_id,
            document_id=document_id,
            version_number=version_number,
            filename=filename,
            content=content,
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
# Storage Cleanup Helper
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
# List Authorized Documents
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
    """List documents authorized for the current user."""

    stmt = get_authorized_documents_query(
        db=db,
        user_id=current_user.id,
        permission_name=DocumentPermission.LIST.value,
    )

    return db.scalars(stmt).all()


# ============================================================
# Search Authorized Documents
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
    """Search accessible document filenames."""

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
# Upload New Document
# ============================================================

@router.post(
    "/upload",
    status_code=status.HTTP_201_CREATED,
)
def upload_document(
    current_user: CurrentUser,
    db: Database,
    storage: Storage,
    file: UploadFile = File(...),
):
    """Upload a new authorized PDF document."""

    require_permission(
        db=db,
        user_id=current_user.id,
        permission_name=DocumentPermission.UPLOAD.value,
    )

    filename, content = read_pdf(file)

    document_id = str(uuid.uuid4())
    owner_id = str(current_user.id)

    stored = save_original(
        storage=storage,
        owner_id=owner_id,
        document_id=document_id,
        version_number=1,
        filename=filename,
        content=content,
    )

    try:
        document = Document(
            id=document_id,
            owner_user_id=owner_id,
            filename=filename,
            file_type="application/pdf",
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
            original_filename=filename,
            mime_type=stored.content_type,
            file_size_bytes=stored.file_size_bytes,
            checksum_sha256=stored.checksum_sha256,
            processing_status="uploaded",
        )

        db.add(document)
        db.flush()

        db.add(version)
        db.commit()

    except Exception as exc:
        db.rollback()

        logger.exception(
            "Document upload metadata persistence failed."
        )

        cleanup_object(
            storage,
            stored.storage_key,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to save document metadata.",
        ) from exc

    return {
        "document_id": document_id,
        "version_number": 1,
        "filename": filename,
        "file_size_bytes": stored.file_size_bytes,
        "checksum_sha256": stored.checksum_sha256,
        "processing_status": "uploaded",
        "message": "Document uploaded successfully.",
    }


# ============================================================
# Replace Existing Document
# ============================================================

@router.put(
    "/{document_id}/replace",
    status_code=status.HTTP_200_OK,
)
def replace_document(
    document_id: str,
    current_user: CurrentUser,
    db: Database,
    storage: Storage,
    file: UploadFile = File(...),
):
    """Replace the current PDF while preserving previous versions."""

    require_permission(
        db=db,
        user_id=current_user.id,
        permission_name=DocumentPermission.UPDATE.value,
    )

    filename, content = read_pdf(file)

    stored = None

    try:
        # Authorization must happen before storage operations.

        authorized_document = get_authorized_document(
            db=db,
            user_id=current_user.id,
            document_id=document_id,
            permission_name=DocumentPermission.UPDATE.value,
        )

        # Lock the logical document during version allocation.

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

        latest_version = db.scalar(
            select(
                func.max(DocumentVersion.version_number)
            ).where(
                DocumentVersion.document_id == document.id
            )
        )

        if latest_version is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Document version history is missing.",
            )

        new_version_number = latest_version + 1

        stored = save_original(
            storage=storage,
            owner_id=str(document.owner_user_id),
            document_id=str(document.id),
            version_number=new_version_number,
            filename=filename,
            content=content,
        )

        new_version = DocumentVersion(
            id=str(uuid.uuid4()),
            document_id=document.id,
            version_number=new_version_number,
            storage_bucket=stored.bucket,
            storage_key=stored.storage_key,
            original_filename=filename,
            mime_type=stored.content_type,
            file_size_bytes=stored.file_size_bytes,
            checksum_sha256=stored.checksum_sha256,
            processing_status="uploaded",
        )

        document.filename = filename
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
        db.commit()

    except HTTPException:
        db.rollback()

        if stored is not None:
            cleanup_object(
                storage,
                stored.storage_key,
            )

        raise

    except Exception as exc:
        db.rollback()

        if stored is not None:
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

    return {
        "document_id": document_id,
        "version_number": new_version_number,
        "filename": filename,
        "processing_status": "uploaded",
        "message": "Document replaced successfully.",
    }


# ============================================================
# Download Current Document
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
# Delete Authorized Document and All Versions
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
    """
    Delete an authorized document and all registered versions.

    This implementation:
    - Enforces JWT/RBAC/ownership.
    - Locks the logical document.
    - Deletes all registered Supabase objects.
    - Verifies deletion through the storage service.
    - Removes version and document metadata.
    - Supports retry after ordinary storage failures.

    Note:
    This is not a distributed atomic transaction.
    Crash recovery and reconciliation remain future hardening.
    """

    # ========================================================
    # Step 1: Verify Authorization
    # ========================================================

    authorized_document = get_authorized_document(
        db=db,
        user_id=current_user.id,
        document_id=document_id,
        permission_name=DocumentPermission.DELETE.value,
    )

    # ========================================================
    # Step 2: Lock Logical Document
    # ========================================================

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
            db.rollback()

            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )

        # ====================================================
        # Step 3: Retrieve All Versions
        # ====================================================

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
            db.rollback()

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Document version metadata is missing.",
            )

        # ====================================================
        # Step 4: Validate Storage Metadata
        # ====================================================

        storage_keys = []

        for version in versions:

            if version.storage_bucket != storage.bucket:
                db.rollback()

                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Document storage bucket mismatch.",
                )

            if not version.storage_key:
                db.rollback()

                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Invalid document version storage key.",
                )

            storage_keys.append(version.storage_key)

        if document.storage_key not in storage_keys:
            db.rollback()

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Current document version is inconsistent.",
            )

        # ====================================================
        # Step 5: Delete All Supabase Objects
        # ====================================================

        try:
            storage.delete_document_versions(
                storage_keys
            )

        except DocumentStorageError as exc:
            db.rollback()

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
        # Step 6: Delete Version Metadata
        # ====================================================

        for version in versions:
            db.delete(version)

        db.flush()

        # ====================================================
        # Step 7: Delete Parent Document
        # ====================================================

        db.delete(document)

        # ====================================================
        # Step 8: Commit
        # ====================================================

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