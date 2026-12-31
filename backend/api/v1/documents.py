"""
Document API.

Enterprise Grade Agentic RAG Platform
Phase 3 - Secure Document Ingestion

Endpoints:
    GET  /api/v1/documents
    POST /api/v1/documents/upload
    GET  /api/v1/documents/{document_id}/download
    GET  /api/v1/documents/{document_id}

Security:
    - JWT authentication
    - Backend-enforced RBAC
    - Document ownership isolation
    - Private Supabase Storage
    - SHA-256 integrity verification
"""

# ============================================================
# Standard Library Imports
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
    UploadFile,
    status,
)

from fastapi.responses import StreamingResponse

from sqlalchemy import select
from sqlalchemy.orm import Session


# ============================================================
# Application Imports
# ============================================================

from backend.core.config import get_settings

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
    """
    List documents accessible to the authenticated user.

    Admin:
        Can list documents authorized by Admin RBAC.

    Employee:
        Can list only their own documents.
    """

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
    Upload a PDF document to private Supabase Storage.

    Both Admin and Employee users may upload documents
    when assigned the document.upload permission.

    The authenticated user is always the document owner.
    """

    # ========================================================
    # Step 1: Verify Upload Permission
    # ========================================================

    require_permission(
        db=db,
        user_id=current_user.id,
        permission_name=DocumentPermission.UPLOAD.value,
    )

    # ========================================================
    # Step 2: Validate Filename
    # ========================================================

    filename = file.filename or ""

    if not filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename is required.",
        )

    if len(filename) > 255:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename is too long.",
        )

    # Only PDF is supported in the initial upload stage.

    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only PDF uploads are supported at this stage.",
        )

    # ========================================================
    # Step 3: Read File With Size Limit
    # ========================================================

    max_bytes = (
        settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    )

    try:
        content = file.file.read(max_bytes + 1)

    except Exception as exc:
        logger.exception(
            "Unable to read uploaded document."
        )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to read uploaded document.",
        ) from exc

    finally:
        file.file.close()

    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Empty documents are not allowed.",
        )

    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Document exceeds maximum upload size.",
        )

    # ========================================================
    # Step 4: Validate PDF Signature
    # ========================================================

    if not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Invalid PDF file signature.",
        )

    # Full PDF parsing and malware scanning will be
    # implemented during subsequent ingestion hardening.

    # ========================================================
    # Step 5: Generate Document Identity
    # ========================================================

    document_id = str(uuid.uuid4())

    owner_user_id = str(current_user.id)

    version_number = 1

    stored_object = None

    # ========================================================
    # Step 6: Upload Original File to Supabase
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
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except DocumentStorageError as exc:
        logger.exception(
            "Document storage upload failed."
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Document storage is unavailable.",
        ) from exc

    # ========================================================
    # Step 7: Persist Document Metadata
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

        # Best-effort cleanup of the uploaded object.
        # Reconciliation of failed cleanup will be added
        # during document lifecycle hardening.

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
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to save document metadata.",
        ) from exc

    # ========================================================
    # Step 8: Return Upload Result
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
# Download Authorized Document
# ============================================================

@router.get(
    "/{document_id}/download",
    status_code=status.HTTP_200_OK,
    response_class=StreamingResponse,
)
def download_document(
    document_id: str,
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
):
    """
    Download an authorized original document.

    Admin:
        Can download documents allowed by Admin RBAC.

    Employee:
        Can download only their own documents.

    Security:
        - JWT required
        - document.view permission required
        - Ownership enforced
        - Private Supabase Storage
        - File-size verification
        - SHA-256 checksum verification
    """

    # ========================================================
    # Step 1: Verify Document Authorization
    # ========================================================

    document = get_authorized_document(
        db=db,
        user_id=current_user.id,
        document_id=document_id,
        permission_name=DocumentPermission.VIEW.value,
    )

    # ========================================================
    # Step 2: Retrieve Current Document Version
    # ========================================================

    stmt = (
        select(DocumentVersion)
        .where(
            DocumentVersion.document_id == document.id,
            DocumentVersion.storage_key == document.storage_key,
        )
        .order_by(
            DocumentVersion.version_number.desc()
        )
        .limit(1)
    )

    version = db.scalar(stmt)

    if version is None:
        logger.error(
            "Document version metadata missing: %s",
            document.id,
        )

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Document version metadata is unavailable.",
        )

    # ========================================================
    # Step 3: Verify Storage Bucket
    # ========================================================

    if version.storage_bucket != storage.bucket:
        logger.error(
            "Storage bucket mismatch for document %s",
            document.id,
        )

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Document storage configuration mismatch.",
        )

    # ========================================================
    # Step 4: Download Original File
    # ========================================================

    try:
        content = storage.download_document(
            version.storage_key
        )

    except DocumentStorageError as exc:
        logger.exception(
            "Document download failed: %s",
            document.id,
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Document storage is unavailable.",
        ) from exc

    # ========================================================
    # Step 5: Verify File Size
    # ========================================================

    if len(content) != version.file_size_bytes:
        logger.error(
            "Document size mismatch: %s",
            document.id,
        )

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Document integrity verification failed.",
        )

    # ========================================================
    # Step 6: Verify SHA-256 Checksum
    # ========================================================

    actual_checksum = hashlib.sha256(
        content
    ).hexdigest()

    if actual_checksum != version.checksum_sha256:
        logger.error(
            "Document checksum mismatch: %s",
            document.id,
        )

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Document integrity verification failed.",
        )

    # ========================================================
    # Step 7: Prepare Secure Download Headers
    # ========================================================

    filename = version.original_filename

    encoded_filename = quote(
        filename,
        safe="",
    )

    headers = {
        "Content-Disposition": (
            f"attachment; filename*=UTF-8''{encoded_filename}"
        ),
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
        "Content-Length": str(len(content)),
    }

    # ========================================================
    # Step 8: Return Original Document
    # ========================================================

    return StreamingResponse(
        io.BytesIO(content),
        media_type=version.mime_type,
        headers=headers,
    )


# ============================================================
# Delete Authorized Document
# ============================================================

@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_document(
    document_id: str,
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
):
    """
    Delete an authorized single-version document.

    Security:
    - JWT required
    - document.delete permission required
    - Employee ownership enforced
    - Admin permissions enforced
    - Multiple-version deletion deferred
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
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Deletion requires exactly one stored document version."
            ),
        )

    version = versions[0]

    if (
        version.storage_bucket != storage.bucket
        or version.storage_key != document.storage_key
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Document storage metadata is inconsistent.",
        )

    # Storage deletion must succeed before removing metadata.

    try:
        storage.delete_document(
            version.storage_key
        )

    except DocumentStorageError as exc:
        logger.exception(
            "Storage deletion failed for document %s",
            document.id,
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Document storage deletion failed.",
        ) from exc

    # Remove version metadata before the parent document.

    try:
        db.delete(version)
        db.flush()

        db.delete(document)
        db.commit()

    except Exception as exc:
        db.rollback()

        logger.exception(
            "Metadata deletion failed for document %s",
            document_id,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Storage deletion completed, but metadata cleanup "
                "failed. Administrator reconciliation is required."
            ),
        ) from exc

    return None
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
    """
    Retrieve authorized document metadata.

    Admin:
        Can view documents permitted by Admin RBAC.

    Employee:
        Can view only their own documents.
    """

    return get_authorized_document(
        db=db,
        user_id=current_user.id,
        document_id=document_id,
        permission_name=DocumentPermission.VIEW.value,
    )