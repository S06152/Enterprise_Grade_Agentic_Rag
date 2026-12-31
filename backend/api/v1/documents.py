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

Document search currently supports filename/metadata search.
Content and semantic search belong to later RAG phases.
"""

import hashlib
import io
import logging
import uuid

from typing import Annotated
from urllib.parse import quote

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

from backend.core.auth_dependencies import get_current_user
from backend.core.config import get_settings
from backend.core.database import get_db
from backend.core.rbac import DocumentPermission

from backend.models import Document, DocumentVersion, User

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


logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(
    prefix="/api/v1/documents",
    tags=["Documents"],
)

CurrentUser = Annotated[User, Depends(get_current_user)]
Database = Annotated[Session, Depends(get_db)]
Storage = Annotated[
    DocumentStorageService,
    Depends(get_document_storage_service),
]


# ============================================================
# Helpers
# ============================================================

def read_pdf(file: UploadFile) -> tuple[str, bytes]:
    """Validate and read one PDF within the configured size limit."""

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
            status_code=400,
            detail="Invalid filename.",
        )

    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=415,
            detail="Only PDF files are currently supported.",
        )

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    try:
        content = file.file.read(max_bytes + 1)
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail="Unable to read uploaded file.",
        ) from exc
    finally:
        file.file.close()

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Empty files are not allowed.",
        )

    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail="File exceeds the maximum upload size.",
        )

    if not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=415,
            detail="Invalid PDF signature.",
        )

    return filename, content


def save_original(
    storage: DocumentStorageService,
    owner_id: str,
    document_id: str,
    version_number: int,
    filename: str,
    content: bytes,
):
    """Upload an original file and translate storage errors."""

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
            status_code=400,
            detail=str(exc),
        ) from exc
    except DocumentStorageError as exc:
        logger.exception("Supabase upload failed.")
        raise HTTPException(
            status_code=503,
            detail="Document storage is unavailable.",
        ) from exc


def cleanup_object(
    storage: DocumentStorageService,
    storage_key: str,
) -> None:
    """Best-effort cleanup following failed metadata persistence."""

    try:
        storage.delete_document(storage_key)
    except DocumentStorageError:
        logger.exception(
            "Storage cleanup failed; reconciliation required."
        )


# ============================================================
# List Documents
# ============================================================

@router.get(
    "",
    response_model=list[DocumentResponse],
)
def list_documents(
    current_user: CurrentUser,
    db: Database,
):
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
)
def search_documents(
    current_user: CurrentUser,
    db: Database,
    q: str = Query(
        min_length=1,
        max_length=150,
        description="Search document filenames.",
    ),
    limit: int = Query(default=50, ge=1, le=100),
):
    """
    Search accessible document filenames.

    Admin: searches authorized documents.
    Employee: searches owned documents only.
    """

    query_text = q.strip()

    if not query_text:
        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty.",
        )

    stmt = get_authorized_documents_query(
        db=db,
        user_id=current_user.id,
        permission_name=DocumentPermission.SEARCH.value,
    )

    # Escape SQL LIKE wildcard characters.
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
        .order_by(Document.created_at.desc())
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
    require_permission(
        db=db,
        user_id=current_user.id,
        permission_name=DocumentPermission.UPLOAD.value,
    )

    filename, content = read_pdf(file)

    document_id = str(uuid.uuid4())
    owner_id = str(current_user.id)

    stored = save_original(
        storage,
        owner_id,
        document_id,
        1,
        filename,
        content,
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
        logger.exception("Upload metadata persistence failed.")
        cleanup_object(storage, stored.storage_key)

        raise HTTPException(
            status_code=500,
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
    """
    Replace the current PDF while preserving historical versions.

    A PostgreSQL row lock serializes replacements of the same document.
    """

    filename, content = read_pdf(file)

    require_permission(
        db=db,
        user_id=current_user.id,
        permission_name=DocumentPermission.UPDATE.value,
    )

    stored = None

    try:
        # Lock the logical document during version allocation.
        document = get_authorized_document(
            db=db,
            user_id=current_user.id,
            document_id=document_id,
            permission_name=DocumentPermission.UPDATE.value,
        )

        stmt = (
            select(Document)
            .where(Document.id == document.id)
            .with_for_update()
        )

        document = db.scalar(stmt)

        if document is None:
            raise HTTPException(
                status_code=404,
                detail="Document not found.",
            )

        latest_version = db.scalar(
            select(func.max(DocumentVersion.version_number))
            .where(DocumentVersion.document_id == document.id)
        )

        if latest_version is None:
            raise HTTPException(
                status_code=409,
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
            cleanup_object(storage, stored.storage_key)
        raise

    except Exception as exc:
        db.rollback()

        if stored is not None:
            cleanup_object(storage, stored.storage_key)

        logger.exception("Document replacement failed.")

        raise HTTPException(
            status_code=500,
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
)
def download_document(
    document_id: str,
    current_user: CurrentUser,
    db: Database,
    storage: Storage,
):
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
            status_code=409,
            detail="Document version metadata unavailable.",
        )

    if version.storage_bucket != storage.bucket:
        raise HTTPException(
            status_code=409,
            detail="Storage bucket mismatch.",
        )

    try:
        content = storage.download_document(version.storage_key)
    except DocumentStorageError as exc:
        logger.exception("Download failed.")
        raise HTTPException(
            status_code=503,
            detail="Document storage is unavailable.",
        ) from exc

    if (
        len(content) != version.file_size_bytes
        or hashlib.sha256(content).hexdigest()
        != version.checksum_sha256
    ):
        raise HTTPException(
            status_code=409,
            detail="Document integrity verification failed.",
        )

    filename = quote(version.original_filename, safe="")

    return StreamingResponse(
        io.BytesIO(content),
        media_type=version.mime_type,
        headers={
            "Content-Disposition": (
                f"attachment; filename*=UTF-8''{filename}"
            ),
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Length": str(len(content)),
        },
    )


# ============================================================
# Delete Document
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
    Initial deletion supports exactly one version.

    Multi-version deletion remains disabled until the
    full lifecycle cleanup workflow is implemented.
    """

    document = get_authorized_document(
        db=db,
        user_id=current_user.id,
        document_id=document_id,
        permission_name=DocumentPermission.DELETE.value,
    )

    versions = db.scalars(
        select(DocumentVersion)
        .where(DocumentVersion.document_id == document.id)
    ).all()

    if len(versions) != 1:
        raise HTTPException(
            status_code=409,
            detail="Multi-version deletion is not yet supported.",
        )

    version = versions[0]

    if (
        version.storage_bucket != storage.bucket
        or version.storage_key != document.storage_key
    ):
        raise HTTPException(
            status_code=409,
            detail="Document storage metadata mismatch.",
        )

    try:
        storage.delete_document(version.storage_key)
    except DocumentStorageError as exc:
        raise HTTPException(
            status_code=503,
            detail="Unable to delete stored document.",
        ) from exc

    try:
        db.delete(version)
        db.flush()
        db.delete(document)
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.exception("Document metadata deletion failed.")
        raise HTTPException(
            status_code=500,
            detail="Document cleanup requires reconciliation.",
        ) from exc

    return None


# ============================================================
# View Document Metadata
# ============================================================

@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
)
def get_document(
    document_id: str,
    current_user: CurrentUser,
    db: Database,
):
    return get_authorized_document(
        db=db,
        user_id=current_user.id,
        document_id=document_id,
        permission_name=DocumentPermission.VIEW.value,
    )