"""
Enterprise Grade Agentic RAG Platform
Phase 3.9 - Document Ingestion Persistence Service

Responsibilities:
- Create ingestion jobs
- Persist LangChain document chunks
- Update document processing status
- Record processing failures
- Support basic ingestion retries
- Preserve document version relationships
- Validate chunk integrity and ownership
- Support version-specific chunk replacement
- Delete chunk and ingestion-job metadata

Database:
    Neon PostgreSQL

ORM:
    SQLAlchemy

AI framework:
    LangChain

Agent orchestration:
    LangGraph (later phases)

Security:
- Authentication and RBAC are enforced by FastAPI
- Document ownership is verified before persistence
- Tenant metadata is checked for consistency
- Database transactions are controlled by the caller

Excluded:
- Worker leases
- Worker heartbeats
- Advanced retry scheduling
- Migration 008
- ChromaDB indexing
"""

# ============================================================
# Standard Library
# ============================================================

import hashlib
import logging
import re
import uuid

from datetime import datetime, timezone
from typing import Any


# ============================================================
# Third-Party Imports
# ============================================================

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from langchain_core.documents import (
    Document as LangChainDocument,
)


# ============================================================
# Application Imports
# ============================================================

from src.backend.documents.models.document import Document
from src.backend.documents.models.document_version import DocumentVersion
from src.backend.ingestion.models.document_chunk import DocumentChunk
from src.backend.ingestion.models.ingestion_job import IngestionJob

from src.backend.ingestion.services.document_ingestion_service import (
    DocumentIngestionResult,
)


# ============================================================
# Configuration
# ============================================================

logger = logging.getLogger(__name__)


# ============================================================
# Exceptions
# ============================================================

class IngestionPersistenceError(Exception):
    """Base exception for ingestion persistence failures."""


class IngestionVersionNotFound(IngestionPersistenceError):
    """Raised when a document version is unavailable."""


class IngestionJobNotFound(IngestionPersistenceError):
    """Raised when an ingestion job is unavailable."""


class InvalidIngestionStatus(IngestionPersistenceError):
    """Raised when an invalid status transition is requested."""


class IngestionRetryLimitExceeded(IngestionPersistenceError):
    """Raised when the configured retry limit is reached."""


# ============================================================
# Persistence Service
# ============================================================

class DocumentIngestionPersistenceService:
    """
    Persist document ingestion results in Neon PostgreSQL.

    This service uses db.flush() rather than db.commit().

    The calling service owns the database transaction.
    """

    # ========================================================
    # Processing Statuses
    # ========================================================

    ALLOWED_STATUSES = {
        "uploaded",
        "validating",
        "parsing",
        "extracting",
        "chunking",
        "processed",
        "failed",
        "pending_retry",
    }

    # ========================================================
    # Allowed Status Transitions
    # ========================================================

    ALLOWED_TRANSITIONS = {
        "uploaded": {
            "validating",
            "failed",
        },
        "validating": {
            "parsing",
            "failed",
        },
        "parsing": {
            "extracting",
            "chunking",
            "failed",
        },
        "extracting": {
            "chunking",
            "failed",
        },
        "chunking": {
            "processed",
            "failed",
        },
        "processed": set(),
        "failed": {
            "pending_retry",
        },
        "pending_retry": {
            "validating",
            "failed",
        },
    }

    SHA256_PATTERN = re.compile(
        r"^[0-9a-f]{64}$"
    )

    # ========================================================
    # Current UTC Timestamp
    # ========================================================

    @staticmethod
    def utc_now() -> datetime:
        """Return the current UTC timestamp."""

        return datetime.now(timezone.utc)

    # ========================================================
    # Retrieve Document Version
    # ========================================================

    @staticmethod
    def get_version(
        db: Session,
        document_id: str,
        version_number: int,
    ) -> DocumentVersion:
        """Retrieve and lock one document version."""

        version = db.scalar(
            select(DocumentVersion)
            .where(
                DocumentVersion.document_id == document_id,
                DocumentVersion.version_number == version_number,
            )
            .with_for_update()
        )

        if version is None:
            raise IngestionVersionNotFound(
                "Document version metadata was not found."
            )

        return version

    # ========================================================
    # Retrieve Ingestion Job
    # ========================================================

    @staticmethod
    def get_job(
        db: Session,
        job_id: str,
    ) -> IngestionJob:
        """Retrieve and lock an ingestion job."""

        job = db.scalar(
            select(IngestionJob)
            .where(
                IngestionJob.id == job_id
            )
            .with_for_update()
        )

        if job is None:
            raise IngestionJobNotFound(
                "Ingestion job was not found."
            )

        return job

    # ========================================================
    # Create Ingestion Job
    # ========================================================

    def create_job(
        self,
        db: Session,
        document_id: str,
        version_number: int,
        max_retries: int = 3,
    ) -> IngestionJob:
        """Create an ingestion job for one document version."""

        if (
            not isinstance(max_retries, int)
            or isinstance(max_retries, bool)
            or max_retries < 0
        ):
            raise IngestionPersistenceError(
                "Maximum retries must be a non-negative integer."
            )

        if (
            not isinstance(version_number, int)
            or isinstance(version_number, bool)
            or version_number < 1
        ):
            raise IngestionPersistenceError(
                "Invalid document version number."
            )

        version = self.get_version(
            db=db,
            document_id=document_id,
            version_number=version_number,
        )

        document = db.get(
            Document,
            document_id,
        )

        if document is None:
            raise IngestionPersistenceError(
                "Parent document was not found."
            )

        if str(version.document_id) != str(document.id):
            raise IngestionPersistenceError(
                "Document version relationship mismatch."
            )

        # ====================================================
        # Prevent Duplicate Active Jobs
        # ====================================================

        existing_job = db.scalar(
            select(IngestionJob)
            .where(
                IngestionJob.document_version_id == version.id,
                IngestionJob.status.in_(
                    [
                        "uploaded",
                        "validating",
                        "parsing",
                        "extracting",
                        "chunking",
                        "pending_retry",
                    ]
                ),
            )
            .limit(1)
        )

        if existing_job is not None:
            raise IngestionPersistenceError(
                "An active ingestion job already exists "
                "for this document version."
            )

        # ====================================================
        # Create Job
        # ====================================================

        job = IngestionJob(
            id=str(uuid.uuid4()),
            document_id=document_id,
            document_version_id=version.id,
            status="uploaded",
            retry_count=0,
            max_retries=max_retries,
        )

        db.add(job)

        db.flush()

        logger.info(
            "Ingestion job created: "
            "document_id=%s version=%s job_id=%s",
            document_id,
            version_number,
            job.id,
        )

        return job

    # ========================================================
    # Update Processing Status
    # ========================================================

    def update_status(
        self,
        db: Session,
        job_id: str,
        new_status: str,
        error_message: str | None = None,
    ) -> IngestionJob:
        """
        Update ingestion-job and document-version status.

        Validate allowed state transitions.

        The caller must commit the transaction.
        """

        if new_status not in self.ALLOWED_STATUSES:
            raise InvalidIngestionStatus(
                "Unsupported ingestion processing status."
            )

        job = self.get_job(
            db=db,
            job_id=job_id,
        )

        version = db.scalar(
            select(DocumentVersion)
            .where(
                DocumentVersion.id == job.document_version_id
            )
            .with_for_update()
        )

        if version is None:
            raise IngestionVersionNotFound(
                "Document version metadata was not found."
            )

        if str(version.document_id) != str(job.document_id):
            raise IngestionPersistenceError(
                "Ingestion job and document version mismatch."
            )

        current_status = job.status

        # ====================================================
        # Validate Status Transition
        # ====================================================

        if current_status != new_status:

            allowed = self.ALLOWED_TRANSITIONS.get(
                current_status,
                set(),
            )

            if new_status not in allowed:
                raise InvalidIngestionStatus(
                    f"Invalid ingestion transition: "
                    f"{current_status} -> {new_status}"
                )

        now = self.utc_now()

        job.status = new_status
        job.updated_at = now

        version.processing_status = new_status

        # ====================================================
        # Processing Started
        # ====================================================

        if new_status == "validating":

            job.started_at = now

            job.completed_at = None

            job.error_message = None

            version.processing_error = None

        # ====================================================
        # Processing Failed
        # ====================================================

        elif new_status == "failed":

            safe_error = (
                str(error_message)
                if error_message
                else "Document processing failed."
            )[:2000]

            job.error_message = safe_error

            version.processing_error = safe_error

            job.completed_at = None

        # ====================================================
        # Retry Pending
        # ====================================================

        elif new_status == "pending_retry":

            job.completed_at = None

            job.error_message = None

            version.processing_error = None

        # ====================================================
        # Processing Completed
        # ====================================================

        elif new_status == "processed":

            job.completed_at = now

            job.error_message = None

            version.processing_error = None

        db.flush()

        return job

    # ========================================================
    # Basic Retry Management
    # ========================================================

    def schedule_retry(
        self,
        db: Session,
        job_id: str,
    ) -> IngestionJob:
        """
        Mark a failed ingestion job for retry.

        Does not implement delayed retry scheduling.
        """

        job = self.get_job(
            db=db,
            job_id=job_id,
        )

        # ====================================================
        # Validate Retry Eligibility
        # ====================================================

        if job.status != "failed":
            raise InvalidIngestionStatus(
                "Only failed ingestion jobs can be retried."
            )

        if job.retry_count >= job.max_retries:
            raise IngestionRetryLimitExceeded(
                "Maximum ingestion retry attempts exceeded."
            )

        # ====================================================
        # Increment Retry Count
        # ====================================================

        job.retry_count += 1

        # ====================================================
        # Update Processing Status
        # ====================================================

        self.update_status(
            db=db,
            job_id=job_id,
            new_status="pending_retry",
        )

        db.flush()

        logger.info(
            "Ingestion retry recorded: "
            "job_id=%s attempt=%s max_retries=%s",
            job_id,
            job.retry_count,
            job.max_retries,
        )

        return job

    # ========================================================
    # Validate Chunk Integrity
    # ========================================================

    @classmethod
    def validate_chunk(
        cls,
        chunk: LangChainDocument,
        *,
        document_id: str,
        version_number: int,
        owner_user_id: str,
        expected_index: int,
    ) -> tuple[str, str, dict[str, Any]]:
        """
        Validate chunk identity, checksum and metadata.

        Returns:
            chunk_id
            checksum
            metadata
        """

        if not isinstance(chunk, LangChainDocument):
            raise IngestionPersistenceError(
                "Invalid LangChain chunk object."
            )

        if not isinstance(chunk.page_content, str):
            raise IngestionPersistenceError(
                "Chunk content must be text."
            )

        text = chunk.page_content.strip()

        if not text:
            raise IngestionPersistenceError(
                "Empty document chunks cannot be persisted."
            )

        # ====================================================
        # Validate Metadata
        # ====================================================

        if not isinstance(chunk.metadata, dict):
            raise IngestionPersistenceError(
                "Chunk metadata must be a dictionary."
            )

        metadata = dict(chunk.metadata)

        # ====================================================
        # Validate Document Identity
        # ====================================================

        if str(metadata.get("document_id")) != str(document_id):
            raise IngestionPersistenceError(
                "Chunk document identifier mismatch."
            )

        # ====================================================
        # Validate Version
        # ====================================================

        if metadata.get("version_number") != version_number:
            raise IngestionPersistenceError(
                "Chunk version number mismatch."
            )

        # ====================================================
        # Validate Ownership
        # ====================================================

        if str(metadata.get("owner_user_id")) != str(owner_user_id):
            raise IngestionPersistenceError(
                "Chunk ownership identifier mismatch."
            )

        # ====================================================
        # Validate Chunk Index
        # ====================================================

        if metadata.get("chunk_index") != expected_index:
            raise IngestionPersistenceError(
                "Chunk index mismatch."
            )

        # ====================================================
        # Validate Chunk ID
        # ====================================================

        chunk_id = metadata.get("chunk_id")

        if (
            not isinstance(chunk_id, str)
            or cls.SHA256_PATTERN.fullmatch(chunk_id) is None
        ):
            raise IngestionPersistenceError(
                "Invalid chunk identifier."
            )

        # ====================================================
        # Validate Checksum
        # ====================================================

        checksum = metadata.get(
            "chunk_checksum_sha256"
        )

        if (
            not isinstance(checksum, str)
            or cls.SHA256_PATTERN.fullmatch(checksum) is None
        ):
            raise IngestionPersistenceError(
                "Invalid chunk checksum."
            )

        actual_checksum = hashlib.sha256(
            text.encode("utf-8")
        ).hexdigest()

        if checksum != actual_checksum:
            raise IngestionPersistenceError(
                "Chunk integrity verification failed."
            )

        # ====================================================
        # Validate Tenant Metadata
        # ====================================================

        tenant_id = metadata.get("tenant_id")

        if tenant_id is not None:

            if (
                not isinstance(tenant_id, str)
                or not tenant_id
                or len(tenant_id) > 36
            ):
                raise IngestionPersistenceError(
                    "Invalid chunk tenant identifier."
                )

        # ====================================================
        # Validate Chunking Strategy
        # ====================================================

        strategy_version = metadata.get(
            "chunking_strategy_version",
            "1.0",
        )

        if (
            not isinstance(strategy_version, str)
            or not strategy_version
            or len(strategy_version) > 50
        ):
            raise IngestionPersistenceError(
                "Invalid chunking strategy version."
            )

        return chunk_id, checksum, metadata

    # ========================================================
    # Persist Extracted Chunks
    # ========================================================

    def save_chunks(
        self,
        db: Session,
        result: DocumentIngestionResult,
        job_id: str,
        finalize_processing: bool = True,
    ) -> int:
        """
        Persist chunks for one document version.

        Existing chunks for the same version are replaced.

        The caller controls the database transaction.
        """

        # ====================================================
        # Validate Processing Result
        # ====================================================

        if result.processing_status != "extracted_and_chunked":
            raise IngestionPersistenceError(
                "Document extraction and chunking are incomplete."
            )

        if not result.chunks:
            raise IngestionPersistenceError(
                "No document chunks supplied."
            )

        if not isinstance(result.metadata, dict):
            raise IngestionPersistenceError(
                "Ingestion result metadata must be a dictionary."
            )

        # ====================================================
        # Retrieve Job
        # ====================================================

        job = self.get_job(
            db=db,
            job_id=job_id,
        )

        if job.status != "chunking":
            raise InvalidIngestionStatus(
                "Ingestion job must be in chunking state "
                "before chunks can be persisted."
            )

        # ====================================================
        # Retrieve Version
        # ====================================================

        version = self.get_version(
            db=db,
            document_id=result.document_id,
            version_number=result.version_number,
        )

        if (
            str(job.document_id) != str(result.document_id)
            or str(job.document_version_id) != str(version.id)
        ):
            raise IngestionPersistenceError(
                "Ingestion job does not match the document version."
            )

        # ====================================================
        # Verify Document Ownership
        # ====================================================

        document = db.get(
            Document,
            result.document_id,
        )

        if document is None:
            raise IngestionPersistenceError(
                "Parent document was not found."
            )

        if str(document.owner_user_id) != str(result.owner_user_id):
            raise IngestionPersistenceError(
                "Document ownership metadata mismatch."
            )

        # ====================================================
        # Expected Tenant
        # ====================================================

        expected_tenant_id = result.metadata.get(
            "tenant_id"
        )

        if expected_tenant_id is not None:

            if (
                not isinstance(expected_tenant_id, str)
                or not expected_tenant_id
                or len(expected_tenant_id) > 36
            ):
                raise IngestionPersistenceError(
                    "Invalid ingestion tenant identifier."
                )

        # ====================================================
        # Validate All Chunks Before Replacement
        # ====================================================

        validated_chunks = []

        seen_chunk_ids = set()

        for index, chunk in enumerate(
            result.chunks,
            start=1,
        ):

            chunk_id, checksum, metadata = self.validate_chunk(
                chunk,
                document_id=result.document_id,
                version_number=result.version_number,
                owner_user_id=result.owner_user_id,
                expected_index=index,
            )

            if chunk_id in seen_chunk_ids:
                raise IngestionPersistenceError(
                    "Duplicate chunk identifier detected."
                )

            seen_chunk_ids.add(chunk_id)

            chunk_tenant_id = metadata.get(
                "tenant_id"
            )

            if chunk_tenant_id != expected_tenant_id:
                raise IngestionPersistenceError(
                    "Chunk tenant metadata mismatch."
                )

            validated_chunks.append(
                (
                    index,
                    chunk,
                    chunk_id,
                    checksum,
                    metadata,
                )
            )

        # ====================================================
        # Replace Existing Version Chunks
        # ====================================================

        db.execute(
            delete(DocumentChunk)
            .where(
                DocumentChunk.document_version_id == version.id
            )
        )

        # ====================================================
        # Insert New Chunks
        # ====================================================

        for (
            index,
            chunk,
            chunk_id,
            checksum,
            metadata,
        ) in validated_chunks:

            record = DocumentChunk(
                id=str(uuid.uuid4()),
                chunk_id=chunk_id,
                document_id=result.document_id,
                document_version_id=version.id,
                chunk_index=index,
                content=chunk.page_content.strip(),
                content_checksum_sha256=checksum,
                chunk_metadata=metadata,
                owner_user_id=result.owner_user_id,
                tenant_id=metadata.get("tenant_id"),
                chunking_strategy_version=metadata.get(
                    "chunking_strategy_version",
                    "1.0",
                ),
            )

            db.add(record)

        db.flush()

        # ====================================================
        # Mark Processing Completed
        # ====================================================

        if finalize_processing:
            self.update_status(
                db=db,
                job_id=job_id,
                new_status="processed",
            )

        logger.info(
            "Document chunks persisted: "
            "document_id=%s version=%s chunks=%s",
            result.document_id,
            result.version_number,
            len(validated_chunks),
        )

        return len(validated_chunks)

    # ========================================================
    # Record Processing Failure
    # ========================================================

    def mark_failed(
        self,
        db: Session,
        job_id: str,
        error_message: str,
    ) -> IngestionJob:
        """Persist an ingestion processing failure."""

        return self.update_status(
            db=db,
            job_id=job_id,
            new_status="failed",
            error_message=error_message,
        )

    # ========================================================
    # Delete Version Chunks
    # ========================================================

    @staticmethod
    def delete_version_chunks(
        db: Session,
        document_version_id: str,
    ) -> None:
        """Delete chunks belonging to one document version."""

        db.execute(
            delete(DocumentChunk)
            .where(
                DocumentChunk.document_version_id
                == document_version_id
            )
        )

        db.flush()

    # ========================================================
    # Delete Version Ingestion Jobs
    # ========================================================

    @staticmethod
    def delete_version_jobs(
        db: Session,
        document_version_id: str,
    ) -> None:
        """Delete ingestion jobs belonging to one version."""

        db.execute(
            delete(IngestionJob)
            .where(
                IngestionJob.document_version_id
                == document_version_id
            )
        )

        db.flush()


# ============================================================
# Dependency Provider
# ============================================================

def get_document_ingestion_persistence_service(
) -> DocumentIngestionPersistenceService:
    """Provide the configured ingestion persistence service."""

    return DocumentIngestionPersistenceService()