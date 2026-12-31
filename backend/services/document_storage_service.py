"""
Supabase Document Storage Service.

Enterprise Grade Agentic RAG Platform
Phase 3 - Document Ingestion

Responsibilities:
- Connect to Supabase Storage
- Verify private bucket connectivity
- Upload original documents
- Download original documents
- Delete individual documents
- Delete all document versions
- Verify object deletion
- Generate unique storage keys
- Validate file size and extension
- Calculate SHA-256 checksums

Security:
- Supabase credentials remain on the backend
- Private document storage
- No public object URLs
- FastAPI must enforce JWT, RBAC and ownership
  before invoking storage operations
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
    """Raised when storage configuration is invalid."""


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

    JWT authentication, RBAC and document ownership
    must be enforced by the calling FastAPI endpoint.
    """

    def __init__(
        self,
        client: Optional[Client] = None,
    ) -> None:

        self.settings = get_settings()

        # ====================================================
        # Validate Configuration
        # ====================================================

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

        if not self.settings.DOCUMENT_STORAGE_BUCKET:
            raise StorageConfigurationError(
                "DOCUMENT_STORAGE_BUCKET is not configured."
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

        # ====================================================
        # Initialize Supabase Client
        # ====================================================

        self.client = client or create_client(
            self.settings.SUPABASE_URL,
            self.settings.SUPABASE_SECRET_KEY,
        )

    # ========================================================
    # Bucket Connectivity
    # ========================================================

    def check_bucket_connection(self) -> bool:
        """Verify that the configured bucket exists and is private."""

        try:
            bucket = self.client.storage.get_bucket(
                self.bucket
            )

            if bucket is None:
                return False

            if isinstance(bucket, dict):
                bucket_name = bucket.get("name")
                bucket_public = bucket.get("public")
            else:
                bucket_name = getattr(bucket, "name", None)
                bucket_public = getattr(bucket, "public", None)

            if bucket_name != self.bucket:
                return False

            # Require an explicitly private bucket.
            if bucket_public is not False:
                logger.error(
                    "Document storage bucket privacy "
                    "could not be confirmed."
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

        Full content validation and malware scanning
        remain responsibilities of the ingestion layer.
        """

        if not filename:
            raise StorageValidationError(
                "Filename is required."
            )

        if (
            len(filename) > 255
            or "/" in filename
            or "\\" in filename
            or "\r" in filename
            or "\n" in filename
        ):
            raise StorageValidationError(
                "Invalid filename."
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

        extension = filename.rsplit(".", 1)[-1].lower()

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

        return hashlib.sha256(content).hexdigest()

    # ========================================================
    # Storage Key Validation
    # ========================================================

    @staticmethod
    def validate_storage_key(
        storage_key: str,
    ) -> None:
        """Validate the structure of an internal object key."""

        if not isinstance(storage_key, str):
            raise StorageValidationError(
                "Storage key must be a string."
            )

        if not storage_key:
            raise StorageValidationError(
                "Storage key is required."
            )

        if len(storage_key) > 1024:
            raise StorageValidationError(
                "Storage key is too long."
            )

        if not storage_key.startswith("users/"):
            raise StorageValidationError(
                "Invalid document storage prefix."
            )

        if "\\" in storage_key:
            raise StorageValidationError(
                "Invalid storage key."
            )

        parts = storage_key.split("/")

        # Expected structure:
        # users/{owner}/documents/{document}/
        # versions/{version}/{object}.pdf

        if len(parts) != 8:
            raise StorageValidationError(
                "Invalid document storage key structure."
            )

        if (
            parts[0] != "users"
            or parts[2] != "documents"
            or parts[4] != "versions"
        ):
            raise StorageValidationError(
                "Invalid document storage key structure."
            )

        try:
            uuid.UUID(parts[1])
            uuid.UUID(parts[3])

            version_number = int(parts[5])

            if version_number < 1:
                raise ValueError("Invalid version number.")

        except (ValueError, AttributeError) as exc:
            raise StorageValidationError(
                "Invalid document storage identifiers."
            ) from exc

        # The generated object name is a UUID hex value
        # followed by the validated file extension.

        object_filename = parts[6] if len(parts) == 7 else parts[7]

        if not object_filename or "." not in object_filename:
            raise StorageValidationError(
                "Invalid stored object filename."
            )

    # ========================================================
    # Generate Storage Key
    # ========================================================

    @staticmethod
    def generate_storage_key(
        owner_user_id: str,
        document_id: str,
        version_number: int,
        filename: str,
    ) -> str:
        """Generate a unique object key for a document version."""

        if not owner_user_id or not document_id:
            raise StorageValidationError(
                "Document ownership identifiers are required."
            )

        if version_number < 1:
            raise StorageValidationError(
                "Version number must be positive."
            )

        extension = filename.rsplit(".", 1)[-1].lower()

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
        """Upload an authorized document to Supabase Storage."""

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

        checksum = self.calculate_checksum(content)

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
        """Download an authorized private object."""

        self.validate_storage_key(storage_key)

        try:
            content = self.client.storage.from_(
                self.bucket
            ).download(storage_key)

            if not isinstance(content, bytes):
                raise StorageDownloadError(
                    "Invalid document response."
                )

            return content

        except DocumentStorageError:
            raise

        except Exception as exc:
            logger.exception(
                "Supabase document download failed."
            )

            raise StorageDownloadError(
                "Unable to download document."
            ) from exc

    # ========================================================
    # Verify Object Absence
    # ========================================================

    def object_is_absent(
        self,
        storage_key: str,
    ) -> bool:
        """
        Check whether an object is absent.

        Returns True only after checking the complete
        folder listing.

        Storage errors are not treated as successful deletion.
        """

        self.validate_storage_key(storage_key)

        folder, filename = storage_key.rsplit("/", 1)

        storage_bucket = self.client.storage.from_(
            self.bucket
        )

        limit = 100
        offset = 0

        try:
            while True:

                objects = storage_bucket.list(
                    folder,
                    {
                        "limit": limit,
                        "offset": offset,
                    },
                )

                if not isinstance(objects, list):
                    raise StorageDeletionError(
                        "Unexpected storage listing response."
                    )

                for obj in objects:

                    if isinstance(obj, dict):
                        object_name = obj.get("name")
                    else:
                        object_name = getattr(
                            obj,
                            "name",
                            None,
                        )

                    if object_name == filename:
                        return False

                # End of pagination.
                if len(objects) < limit:
                    return True

                offset += limit

        except DocumentStorageError:
            raise

        except Exception as exc:
            logger.exception(
                "Unable to verify storage object absence."
            )

            raise StorageDeletionError(
                "Unable to verify object deletion."
            ) from exc

    # ========================================================
    # Delete Single Object
    # ========================================================

    def delete_document(
        self,
        storage_key: str,
    ) -> None:
        """
        Delete one object and verify its absence.

        This method is used by:
        - Single-version deletion
        - Multi-version deletion
        - Failed upload cleanup
        """

        self.validate_storage_key(storage_key)

        try:
            # Support retries when the object is already absent.
            if self.object_is_absent(storage_key):
                return

            self.client.storage.from_(
                self.bucket
            ).remove([storage_key])

            if not self.object_is_absent(storage_key):
                raise StorageDeletionError(
                    "Object still exists after deletion."
                )

            logger.info(
                "Document object deleted and verified."
            )

        except DocumentStorageError:
            raise

        except Exception as exc:
            logger.exception(
                "Supabase document deletion failed."
            )

            raise StorageDeletionError(
                "Unable to delete document."
            ) from exc

    # ========================================================
    # Delete All Document Versions
    # ========================================================

    def delete_document_versions(
        self,
        storage_keys: list[str],
    ) -> None:
        """
        Delete every registered version object.

        An already-absent object is accepted as deleted,
        allowing ordinary retries after partial failure.

        The caller must enforce JWT, RBAC and ownership.
        """

        if not storage_keys:
            raise StorageValidationError(
                "No document versions supplied."
            )

        unique_keys = list(
            dict.fromkeys(storage_keys)
        )

        # Validate all keys before deleting any object.
        for storage_key in unique_keys:
            self.validate_storage_key(storage_key)

        for storage_key in unique_keys:

            try:
                self.delete_document(storage_key)

            except DocumentStorageError as exc:
                logger.exception(
                    "Multi-version document deletion failed."
                )

                raise StorageDeletionError(
                    "Unable to delete all document versions."
                ) from exc

        logger.info(
            "All registered document version objects "
            "deleted and verified."
        )


# ============================================================
# Dependency Provider
# ============================================================

def get_document_storage_service() -> DocumentStorageService:
    """Provide the configured document storage service."""

    return DocumentStorageService()