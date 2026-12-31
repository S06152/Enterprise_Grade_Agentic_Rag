"""
Document API.

Enterprise Grade Agentic RAG Platform
Phase 3 - Secure Document Ingestion

Existing:
- List authorized documents
- Retrieve authorized document metadata

New:
- Authenticated PDF upload
- RBAC permission enforcement
- Document ownership
- Supabase Storage integration
- PostgreSQL metadata persistence
- Document version creation
"""

import uuid
import logging

from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)

from sqlalchemy.orm import Session

from backend.core.database import get_db

from backend.core.auth_dependencies import (
    get_current_user,
)

from backend.core.rbac import (
    DocumentPermission,
)

from backend.models import (
    Document,
    DocumentVersion,
    User,
)

from backend.schemas.document import (
    DocumentResponse,
)

from backend.services.document_access import (
    get_authorized_document,
    get_authorized_documents_query,
    require_permission,
)

from backend.services.document_storage_service import (
    DocumentStorageService,
    DocumentStorageError,
    StorageValidationError,
    get_document_storage_service,
)

from backend.core.config import get_settings


logger = logging.getLogger(__name__)

settings = get_settings()


# ============================================================
# Document Router
# ============================================================

router = APIRouter(
    prefix="/api/v1/documents",
    tags=["Documents"],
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
    current_user: Annotated[
        User,
        Depends(get_current_user),
    ],
    db: Annotated[
        Session,
        Depends(get_db),
    ],
):
    """List documents accessible to the authenticated user."""

    stmt = get_authorized_documents_query(
        db=db,
        user_id=current_user.id,
        permission_name=DocumentPermission.LIST.value,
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
    current_user: Annotated[
        User,
        Depends(get_current_user),
    ],
    db: Annotated[
        Session,
        Depends(get_db),
    ],
    storage: Annotated[
        DocumentStorageService,
        Depends(get_document_storage_service),
    ],
    file: UploadFile = File(...),
):
    """
    Upload a PDF document.

    Admin and Employee:
        Must have document.upload permission.

    Security:
        - JWT required
        - RBAC enforced
        - Owner derived from JWT
        - PDF signature validated
        - File size restricted
        - Unique object key
        - Metadata persisted in PostgreSQL
    """

    # ========================================================
    # Authorization
    # ========================================================

    require_permission(
        db=db,
        user_id=current_user.id,
        permission_name=DocumentPermission.UPLOAD.value,
    )

    # ========================================================
    # Filename Validation
    # ========================================================

    filename = file.filename or ""

    if not filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required.",
        )

    if len(filename) > 255:
        raise HTTPException(
            status_code=400,
            detail="Filename is too long.",
        )

    # Initial verified format: PDF only.

    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=415,
            detail="Only PDF uploads are supported at this stage.",
        )

    # ========================================================
    # Read File With Size Limit
    # ========================================================

    max_bytes = (
        settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    )

    try:
        content = file.file.read(max_bytes + 1)

    except Exception as exc:
        logger.exception("Unable to read uploaded file.")

        raise HTTPException(
            status_code=400,
            detail="Unable to read uploaded document.",
        ) from exc

    finally:
        file.file.close()

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Empty documents are not allowed.",
        )

    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail="Document exceeds maximum upload size.",
        )

    # ========================================================
    # PDF Content Validation
    # ========================================================

    if not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=415,
            detail="Invalid PDF file signature.",
        )

    # This is basic signature validation.
    # Full PDF parsing and malware checks are still pending.

    # ========================================================
    # Generate Document Identity
    # ========================================================

    document_id = str(uuid.uuid4())

    owner_user_id = str(current_user.id)

    version_number = 1

    stored_object = None

    # ========================================================
    # Supabase Upload
    # ========================================================

    try:
        stored_object = storage.upload_document(
            owner_user_id=owner_user_id,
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
        logger.exception("Document storage failed.")

        raise HTTPException(
            status_code=503,
            detail="Document storage is unavailable.",
        ) from exc

    # ========================================================
    # PostgreSQL Metadata
    # ========================================================

    try:
        document = Document(
            id=document_id,
            owner_user_id=owner_user_id,
            filename=filename,
            file_type="application/pdf",
            storage_key=stored_object.storage_key,
            document_metadata={
                "storage_provider": "supabase",
                "storage_bucket": stored_object.bucket,
                "checksum_sha256": (
                    stored_object.checksum_sha256
                ),
                "file_size_bytes": (
                    stored_object.file_size_bytes
                ),
            },
        )

        version = DocumentVersion(
            id=str(uuid.uuid4()),
            document_id=document_id,
            version_number=version_number,
            storage_bucket=stored_object.bucket,
            storage_key=stored_object.storage_key,
            original_filename=filename,
            mime_type=stored_object.content_type,
            file_size_bytes=stored_object.file_size_bytes,
            checksum_sha256=stored_object.checksum_sha256,
            processing_status="uploaded",
        )

        db.add(document)

        db.flush()

        db.add(version)

        db.commit()

    except Exception as exc:

        db.rollback()

        logger.exception(
            "Document metadata persistence failed."
        )

        # Best-effort cleanup of uploaded object.

        if stored_object is not None:
            try:
                storage.delete_document(
                    stored_object.storage_key
                )
            except DocumentStorageError:
                logger.exception(
                    "Orphaned storage object cleanup failed."
                )

        raise HTTPException(
            status_code=500,
            detail="Unable to save document metadata.",
        ) from exc

    # ========================================================
    # Upload Response
    # ========================================================

    return {
        "document_id": document_id,
        "version_number": version_number,
        "filename": filename,
        "file_size_bytes": stored_object.file_size_bytes,
        "checksum_sha256": stored_object.checksum_sha256,
        "processing_status": "uploaded",
        "message": "Document uploaded successfully.",
    }


# ============================================================
# View Authorized Document Metadata
# ============================================================

@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
    status_code=status.HTTP_200_OK,
)
def get_document(
    document_id: str,
    current_user: Annotated[
        User,
        Depends(get_current_user),
    ],
    db: Annotated[
        Session,
        Depends(get_db),
    ],
):
    """Retrieve document metadata only when authorized."""

    return get_authorized_document(
        db=db,
        user_id=current_user.id,
        document_id=document_id,
        permission_name=DocumentPermission.VIEW.value,
    )