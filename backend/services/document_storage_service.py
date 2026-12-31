"""
Supabase Document Storage Service.

Enterprise Grade Agentic RAG Platform
Phase 3 - Document Ingestion

Responsibilities:
- Connect to Supabase Storage
- Verify bucket connectivity
- Upload documents
- Download documents
- Delete documents
- Generate unique storage keys
- Validate file size
- Calculate SHA-256 checksums

Security:
- Backend-only Supabase credentials
- Private storage bucket
- No public object URLs
- Authentication and RBAC must be enforced
  before invoking storage operations.
"""

import hashlib
import logging
import mimetypes
import uuid

from dataclasses import dataclass
from typing import Optional

from supabase import Client, create_client

from backend.core.config import get_settings


logger = logging.getLogger(__name__)


# ============================================================
# Exceptions
# ============================================================

class DocumentStorageError(Exception):
    """Base exception for document storage failures."""


class StorageConfigurationError(DocumentStorageError):
    """Raised when storage configuration is missing."""


class StorageUploadError(DocumentStorageError):
    """Raised when document upload fails."""


class StorageDownloadError(DocumentStorageError):
    """Raised when document download fails."""


class StorageDeletionError(DocumentStorageError):
    """Raised when document deletion fails."""


class StorageValidationError(DocumentStorageError):
    """Raised when document validation fails."""


# ============================================================
# Storage Result
# ============================================================

@dataclass(frozen=True)
class StoredDocument:
    """Metadata returned after successful object upload."""

    storage_key: str
    bucket: str
    checksum_sha256: str
    file_size_bytes: int
    content_type: str


# ============================================================
# Document Storage Service
# ============================================================

class DocumentStorageService:
    """
    Manage original documents in Supabase Storage.

    This service does not grant document permissions.

    FastAPI must authenticate the caller and enforce
    document ownership and RBAC before invoking it.
    """

    def __init__(
        self,
        client: Optional[Client] = None,
    ) -> None:

        self.settings = get_settings()

        if self.settings.DOCUMENT_STORAGE_PROVIDER != "supabase":
            raise StorageConfigurationError(
                "Supabase is not the configured storage provider."
            )

        if not self.settings.SUPABASE_URL:
            raise StorageConfigurationError(
                "SUPABASE_URL is not configured."
            )

        if not self.settings.SUPABASE_SECRET_KEY:
            raise StorageConfigurationError(
                "SUPABASE_SECRET_KEY is not configured."
            )

        self.bucket = self.settings.DOCUMENT_STORAGE_BUCKET

        self.max_file_size_bytes = (
            self.settings.MAX_UPLOAD_SIZE_MB
            * 1024
            * 1024
        )

        self.allowed_extensions = {
            extension.strip().lower()
            for extension in (
                self.settings.DOCUMENT_ALLOWED_EXTENSIONS.split(",")
            )
            if extension.strip()
        }

        self.client = client or create_client(
            self.settings.SUPABASE_URL,
            self.settings.SUPABASE_SECRET_KEY,
        )

    # ========================================================
    # Bucket Connectivity
    # ========================================================

    def check_bucket_connection(self) -> bool:
        """
        Verify the configured bucket is accessible.

        Returns False when the bucket is unavailable.
        """

        try:
            bucket = self.client.storage.get_bucket(
                self.bucket
            )

            if bucket is None:
                return False

            bucket_name = getattr(
                bucket,
                "name",
                None,
            )

            bucket_public = getattr(
                bucket,
                "public",
                None,
            )

            if bucket_name != self.bucket:
                return False

            if bucket_public is True:
                logger.error(
                    "Document storage bucket is public."
                )
                return False

            return True

        except Exception:
            logger.exception(
                "Supabase bucket connectivity check failed."
            )
            return False

    # ========================================================
    # File Validation
    # ========================================================

    def validate_file(
        self,
        filename: str,
        content: bytes,
    ) -> None:
        """
        Validate filename, extension and file size.

        Full MIME, content-signature and malware
        validation must be enforced by the ingestion
        validation layer before production uploads.
        """

        if not filename:
            raise StorageValidationError(
                "Filename is required."
            )

        if not isinstance(content, bytes):
            raise StorageValidationError(
                "File content must be bytes."
            )

        if not content:
            raise StorageValidationError(
                "Empty files are not allowed."
            )

        if len(content) > self.max_file_size_bytes:
            raise StorageValidationError(
                "File exceeds the configured size limit."
            )

        if "." not in filename:
            raise StorageValidationError(
                "File extension is required."
            )

        extension = filename.rsplit(
            ".",
            1,
        )[-1].lower()

        if extension not in self.allowed_extensions:
            raise StorageValidationError(
                "Unsupported document file type."
            )

    # ========================================================
    # Checksum
    # ========================================================

    @staticmethod
    def calculate_checksum(
        content: bytes,
    ) -> str:
        """Calculate SHA-256 checksum."""

        return hashlib.sha256(
            content
        ).hexdigest()

    # ========================================================
    # Storage Key
    # ========================================================

    @staticmethod
    def generate_storage_key(
        owner_user_id: str,
        document_id: str,
        version_number: int,
        filename: str,
    ) -> str:
        """
        Generate a unique object key.

        Original filenames are not used directly
        as storage paths.
        """

        if not owner_user_id or not document_id:
            raise StorageValidationError(
                "Document ownership identifiers are required."
            )

        if version_number < 1:
            raise StorageValidationError(
                "Version number must be positive."
            )

        extension = filename.rsplit(
            ".",
            1,
        )[-1].lower()

        object_id = uuid.uuid4().hex

        return (
            f"users/{owner_user_id}/"
            f"documents/{document_id}/"
            f"versions/{version_number}/"
            f"{object_id}.{extension}"
        )

    # ========================================================
    # Upload Document
    # ========================================================

    def upload_document(
        self,
        *,
        owner_user_id: str,
        document_id: str,
        version_number: int,
        filename: str,
        content: bytes,
    ) -> StoredDocument:
        """
        Upload a validated document to Supabase.

        Caller must already be authorized.
        """

        self.validate_file(
            filename,
            content,
        )

        storage_key = self.generate_storage_key(
            owner_user_id=owner_user_id,
            document_id=document_id,
            version_number=version_number,
            filename=filename,
        )

        checksum = self.calculate_checksum(
            content
        )

        content_type = (
            mimetypes.guess_type(filename)[0]
            or "application/octet-stream"
        )

        try:
            self.client.storage.from_(
                self.bucket
            ).upload(
                path=storage_key,
                file=content,
                file_options={
                    "content-type": content_type,
                    "upsert": "false",
                },
            )

            logger.info(
                "Document object uploaded successfully."
            )

            return StoredDocument(
                storage_key=storage_key,
                bucket=self.bucket,
                checksum_sha256=checksum,
                file_size_bytes=len(content),
                content_type=content_type,
            )

        except Exception as exc:
            logger.exception(
                "Supabase document upload failed."
            )

            raise StorageUploadError(
                "Unable to upload document."
            ) from exc

    # ========================================================
    # Download Document
    # ========================================================

    def download_document(
        self,
        storage_key: str,
    ) -> bytes:
        """
        Download a private object.

        Caller must already be authorized.
        """

        if not storage_key:
            raise StorageValidationError(
                "Storage key is required."
            )

        try:
            content = self.client.storage.from_(
                self.bucket
            ).download(
                storage_key
            )

            if not isinstance(content, bytes):
                raise StorageDownloadError(
                    "Invalid document response."
                )

            return content

        except Exception as exc:
            logger.exception(
                "Supabase document download failed."
            )

            raise StorageDownloadError(
                "Unable to download document."
            ) from exc

    # ========================================================
    # Delete Document
    # ========================================================

    def delete_document(
        self,
        storage_key: str,
    ) -> None:
        """
        Delete a private object.

        Caller must already be authorized.
        """

        if not storage_key:
            raise StorageValidationError(
                "Storage key is required."
            )

        try:
            self.client.storage.from_(
                self.bucket
            ).remove(
                [storage_key]
            )

            logger.info(
                "Document object deletion requested."
            )

        except Exception as exc:
            logger.exception(
                "Supabase document deletion failed."
            )

            raise StorageDeletionError(
                "Unable to delete document."
            ) from exc


# ============================================================
# Dependency Provider
# ============================================================

def get_document_storage_service() -> DocumentStorageService:
    """Provide the configured document storage service."""

    return DocumentStorageService()