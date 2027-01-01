"""
Enterprise Grade Agentic RAG Platform
Phase 3.4 - Supabase Document Storage Service

Responsibilities:
- Connect to Supabase Storage
- Verify private bucket connectivity
- Upload validated documents
- Download private documents
- Delete individual document objects
- Delete all registered document versions
- Verify object deletion
- Generate unique storage keys
- Validate storage keys
- Validate file size and extension
- Calculate SHA-256 checksums

Security:
- Supabase credentials remain on the backend
- Private storage bucket
- No public object URLs
- FastAPI must enforce JWT, RBAC and ownership
  before invoking storage operations

Full document validation and malware scanning
are separate ingestion-layer responsibilities.
"""

import hashlib
import logging
import re
import uuid

from dataclasses import dataclass
from typing import Optional

from supabase import Client, create_client

from src.backend.core.config import get_settings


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

    MIME_TYPES = {
        "pdf": "application/pdf",
        "docx": (
            "application/vnd.openxmlformats-officedocument."
            "wordprocessingml.document"
        ),
        "txt": "text/plain",
        "csv": "text/csv",
        "xlsx": (
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
        "pptx": (
            "application/vnd.openxmlformats-officedocument."
            "presentationml.presentation"
        ),
        "json": "application/json",
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
    }

    # ========================================================
    # Initialization
    # ========================================================

    def __init__(
        self,
        client: Optional[Client] = None,
    ) -> None:

        self.settings = get_settings()

        if self.settings.DOCUMENT_STORAGE_PROVIDER != "supabase":
            raise StorageConfigurationError(
                "Supabase is not the configured storage provider."
            )

        if not self.settings.DOCUMENT_STORAGE_BUCKET:
            raise StorageConfigurationError(
                "DOCUMENT_STORAGE_BUCKET is not configured."
            )

        if client is None:

            if not self.settings.SUPABASE_URL:
                raise StorageConfigurationError(
                    "SUPABASE_URL is not configured."
                )

            if not self.settings.SUPABASE_SECRET_KEY:
                raise StorageConfigurationError(
                    "SUPABASE_SECRET_KEY is not configured."
                )

            client = create_client(
                self.settings.SUPABASE_URL,
                self.settings.SUPABASE_SECRET_KEY,
            )

        self.client = client

        self.bucket = self.settings.DOCUMENT_STORAGE_BUCKET

        self.max_file_size_bytes = (
            self.settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        )

        configured_extensions = {
            extension.strip().lower().lstrip(".")
            for extension in (
                self.settings.DOCUMENT_ALLOWED_EXTENSIONS.split(",")
            )
            if extension.strip()
        }

        self.allowed_extensions = (
            configured_extensions & set(self.MIME_TYPES)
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
        content_type: str | None = None,
    ) -> str:
        """
        Validate storage-level requirements.

        Full content validation must already have been
        performed by DocumentValidationService.

        Returns the expected MIME type.
        """

        if not isinstance(filename, str) or not filename:
            raise StorageValidationError(
                "Filename is required."
            )

        if (
            len(filename) > 255
            or "/" in filename
            or "\\" in filename
            or "\r" in filename
            or "\n" in filename
            or "\x00" in filename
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

        expected_mime = self.MIME_TYPES[extension]

        if content_type is not None:
            if content_type != expected_mime:
                raise StorageValidationError(
                    "Validated MIME type does not match "
                    "the document extension."
                )

        return expected_mime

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
        """
        Validate the generated Supabase storage key.

        Expected format:

        users/{owner}/documents/{document}/
        versions/{version}/{object_uuid}.{extension}
        """

        if not isinstance(storage_key, str) or not storage_key:
            raise StorageValidationError(
                "Storage key is required."
            )

        if len(storage_key) > 1024:
            raise StorageValidationError(
                "Storage key is too long."
            )

        if "\\" in storage_key:
            raise StorageValidationError(
                "Invalid storage key."
            )

        parts = storage_key.split("/")

        if len(parts) != 7:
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

        object_filename = parts[6]

        if not re.fullmatch(
            r"[0-9a-fA-F]{32}\.[a-zA-Z0-9]+",
            object_filename,
        ):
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

        try:
            owner_id = str(
                uuid.UUID(str(owner_user_id))
            )

            doc_id = str(
                uuid.UUID(str(document_id))
            )

        except (ValueError, TypeError, AttributeError) as exc:
            raise StorageValidationError(
                "Invalid document ownership identifiers."
            ) from exc

        if (
            not isinstance(version_number, int)
            or isinstance(version_number, bool)
            or version_number < 1
        ):
            raise StorageValidationError(
                "Version number must be positive."
            )

        if "." not in filename:
            raise StorageValidationError(
                "File extension is required."
            )

        extension = filename.rsplit(".", 1)[-1].lower()

        if not re.fullmatch(
            r"[a-z0-9]+",
            extension,
        ):
            raise StorageValidationError(
                "Invalid file extension."
            )

        object_id = uuid.uuid4().hex

        return (
            f"users/{owner_id}/"
            f"documents/{doc_id}/"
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
        content_type: str | None = None,
    ) -> StoredDocument:
        """Upload a validated document to Supabase Storage."""

        validated_mime = self.validate_file(
            filename=filename,
            content=content,
            content_type=content_type,
        )

        storage_key = self.generate_storage_key(
            owner_user_id=owner_user_id,
            document_id=document_id,
            version_number=version_number,
            filename=filename,
        )

        self.validate_storage_key(storage_key)

        checksum = self.calculate_checksum(content)

        try:
            self.client.storage.from_(
                self.bucket
            ).upload(
                path=storage_key,
                file=content,
                file_options={
                    "content-type": validated_mime,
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
                content_type=validated_mime,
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
        Verify whether an object is absent.

        Uses paginated folder listing.

        Storage failures are not treated as successful deletion.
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

        Already-absent objects are accepted to support retries.
        """

        self.validate_storage_key(storage_key)

        try:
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
        Delete all registered document version objects.

        All storage keys are validated before deletion.
        """

        if not storage_keys:
            raise StorageValidationError(
                "No document versions supplied."
            )

        unique_keys = list(
            dict.fromkeys(storage_keys)
        )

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