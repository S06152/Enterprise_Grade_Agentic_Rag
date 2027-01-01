"""
Enterprise Grade Agentic RAG Platform
Phase 3.9 - Document Processing Service

Responsibilities:
- Retrieve stored documents from Supabase
- Verify SHA-256 checksums and file sizes
- Validate document/version/job relationships
- Coordinate LangChain parsing, OCR and chunking
- Persist extracted chunks in Neon PostgreSQL
- Update ingestion processing status
- Record processing failures
- Support basic retry processing
- Prevent simultaneous processing of the same job

Security:
- FastAPI must enforce JWT and RBAC
- Document ownership is verified against Neon
- Storage keys are never treated as authorization
- Tenant context must originate from trusted backend data

AI framework:
- LangChain

Agent orchestration:
- LangGraph in later phases

Excluded:
- Worker leases
- Worker heartbeats
- Advanced retry scheduling
- Migration 008
- ChromaDB indexing

Phase 4 handles embeddings and vector indexing.
"""

# ============================================================
# Standard Library
# ============================================================

import hashlib
import logging


# ============================================================
# Third-Party Imports
# ============================================================

from sqlalchemy import select
from sqlalchemy.orm import Session


# ============================================================
# Application Imports
# ============================================================

from src.backend.documents.models.document import Document
from src.backend.documents.models.document_version import DocumentVersion
from src.backend.ingestion.models.ingestion_job import IngestionJob

from src.backend.documents.services.document_storage_service import (
    DocumentStorageService,
)

from src.backend.ingestion.services.document_ingestion_service import (
    DocumentIngestionService,
)

from src.backend.ingestion.services.lifecycle.document_ingestion_persistence_service import (
    DocumentIngestionPersistenceService,
)


# ============================================================
# Configuration
# ============================================================

logger = logging.getLogger(__name__)


# ============================================================
# Exceptions
# ============================================================

class DocumentProcessingServiceError(Exception):
    """Raised when document processing cannot complete."""


# ============================================================
# Document Processing Service
# ============================================================

class DocumentProcessingService:
    """
    Coordinate document extraction, chunking and persistence.

    This service processes an existing document version.

    It does not create new documents or versions.

    The calling endpoint or trusted backend execution path
    must enforce document permissions.
    """

    ELIGIBLE_STATUSES = {
        "uploaded",
        "pending_retry",
    }

    # ========================================================
    # Initialization
    # ========================================================

    def __init__(
        self,
        storage: DocumentStorageService,
        ingestion: DocumentIngestionService | None = None,
        persistence: DocumentIngestionPersistenceService | None = None,
    ) -> None:

        self.storage = storage

        self.ingestion = (
            ingestion
            if ingestion is not None
            else DocumentIngestionService()
        )

        self.persistence = (
            persistence
            if persistence is not None
            else DocumentIngestionPersistenceService()
        )

    # ========================================================
    # Validate Document, Version and Job
    # ========================================================

    def validate_processing_context(
        self,
        *,
        db: Session,
        document_id: str,
        version_number: int,
        job_id: str,
    ) -> tuple[Document, DocumentVersion, IngestionJob]:
        """
        Validate document, version and ingestion-job relationships.

        Lock order:
            1. Document
            2. DocumentVersion
            3. IngestionJob

        The job must belong to the requested document version.
        """

        # ====================================================
        # Lock Parent Document
        # ====================================================

        document = db.scalar(
            select(Document)
            .where(
                Document.id == document_id
            )
            .with_for_update()
        )

        if document is None:
            raise DocumentProcessingServiceError(
                "Parent document was not found."
            )

        # ====================================================
        # Lock Document Version
        # ====================================================

        version = db.scalar(
            select(DocumentVersion)
            .where(
                DocumentVersion.document_id == document_id,
                DocumentVersion.version_number == version_number,
            )
            .with_for_update()
        )

        if version is None:
            raise DocumentProcessingServiceError(
                "Document version was not found."
            )

        # ====================================================
        # Lock Ingestion Job
        # ====================================================

        job = db.scalar(
            select(IngestionJob)
            .where(
                IngestionJob.id == job_id
            )
            .with_for_update()
        )

        if job is None:
            raise DocumentProcessingServiceError(
                "Ingestion job was not found."
            )

        # ====================================================
        # Verify Relationships
        # ====================================================

        if (
            str(job.document_id) != str(document.id)
            or str(job.document_version_id) != str(version.id)
        ):
            raise DocumentProcessingServiceError(
                "Ingestion job does not match the document version."
            )

        # ====================================================
        # Verify Storage Bucket
        # ====================================================

        if version.storage_bucket != self.storage.bucket:
            raise DocumentProcessingServiceError(
                "Document storage bucket mismatch."
            )

        # ====================================================
        # Verify Storage Key
        # ====================================================

        if not version.storage_key:
            raise DocumentProcessingServiceError(
                "Document storage key is missing."
            )

        # ====================================================
        # Verify Ownership
        # ====================================================

        if not document.owner_user_id:
            raise DocumentProcessingServiceError(
                "Document ownership metadata is missing."
            )

        # ====================================================
        # Verify File Metadata
        # ====================================================

        if (
            version.file_size_bytes is None
            or version.file_size_bytes <= 0
        ):
            raise DocumentProcessingServiceError(
                "Invalid stored document file size."
            )

        if (
            not isinstance(version.checksum_sha256, str)
            or len(version.checksum_sha256) != 64
        ):
            raise DocumentProcessingServiceError(
                "Invalid stored document checksum metadata."
            )

        return document, version, job

    # ========================================================
    # Claim Processing Job
    # ========================================================

    def claim_processing_job(
        self,
        *,
        db: Session,
        document_id: str,
        version_number: int,
        job_id: str,
    ) -> tuple[str, str, str, int, str]:
        """
        Claim one eligible ingestion job.

        PostgreSQL row locking prevents two transactions
        from claiming the same job simultaneously.

        The claim is committed before document processing.

        Returns:
            owner_user_id
            storage_key
            original_filename
            expected_file_size
            expected_checksum
        """

        document, version, job = (
            self.validate_processing_context(
                db=db,
                document_id=document_id,
                version_number=version_number,
                job_id=job_id,
            )
        )

        # ====================================================
        # Validate Job Eligibility
        # ====================================================

        if job.status not in self.ELIGIBLE_STATUSES:
            raise DocumentProcessingServiceError(
                "Ingestion job is not eligible for processing."
            )

        # ====================================================
        # Capture Processing Metadata
        # ====================================================

        owner_user_id = str(document.owner_user_id)

        storage_key = str(version.storage_key)

        original_filename = str(version.original_filename)

        expected_file_size = int(version.file_size_bytes)

        expected_checksum = str(version.checksum_sha256)

        # ====================================================
        # Claim Job
        # ====================================================

        self.persistence.update_status(
            db=db,
            job_id=job_id,
            new_status="validating",
        )

        # ====================================================
        # Commit Claim
        # ====================================================

        db.commit()

        logger.info(
            "Document ingestion job claimed: "
            "document_id=%s version=%s job_id=%s",
            document_id,
            version_number,
            job_id,
        )

        return (
            owner_user_id,
            storage_key,
            original_filename,
            expected_file_size,
            expected_checksum,
        )

    # ========================================================
    # Update Processing Status
    # ========================================================

    def set_processing_status(
        self,
        *,
        db: Session,
        job_id: str,
        new_status: str,
    ) -> None:
        """
        Persist one processing-state transition.

        Each transition is committed so Streamlit can
        retrieve the latest processing status.
        """

        self.persistence.update_status(
            db=db,
            job_id=job_id,
            new_status=new_status,
        )

        db.commit()

        logger.debug(
            "Document ingestion status updated: "
            "job_id=%s status=%s",
            job_id,
            new_status,
        )

    # ========================================================
    # Process Document Version
    # ========================================================

    def process_version(
        self,
        *,
        db: Session,
        document_id: str,
        version_number: int,
        job_id: str,
        tenant_id: str | None = None,
    ) -> int:
        """
        Process one stored document version.

        Steps:
        1. Claim eligible ingestion job.
        2. Download original document.
        3. Verify SHA-256 and file size.
        4. Update processing status.
        5. Execute LangChain parsing and OCR.
        6. Generate LangChain chunks.
        7. Persist chunks in Neon.
        8. Mark processing completed.

        Returns:
            Number of persisted document chunks.

        Note:
            tenant_id must come from trusted backend context.
        """

        # ====================================================
        # Validate Tenant Context
        # ====================================================

        if tenant_id is not None:

            if (
                not isinstance(tenant_id, str)
                or not tenant_id
                or len(tenant_id) > 36
            ):
                raise DocumentProcessingServiceError(
                    "Invalid trusted tenant identifier."
                )

        # ====================================================
        # Step 1: Claim Job
        # ====================================================

        try:

            (
                owner_user_id,
                storage_key,
                original_filename,
                expected_file_size,
                expected_checksum,
            ) = self.claim_processing_job(
                db=db,
                document_id=document_id,
                version_number=version_number,
                job_id=job_id,
            )

        except Exception as exc:

            db.rollback()

            logger.exception(
                "Unable to claim ingestion job %s.",
                job_id,
            )

            raise DocumentProcessingServiceError(
                "Unable to claim document ingestion job."
            ) from exc

        # ====================================================
        # Step 2: Execute Processing
        # ====================================================

        try:

            # =================================================
            # Download Original Document
            # =================================================

            content = self.storage.download_document(
                storage_key
            )

            # =================================================
            # Verify Stored Content Integrity
            # =================================================

            actual_checksum = hashlib.sha256(
                content
            ).hexdigest()

            if actual_checksum != expected_checksum:
                raise DocumentProcessingServiceError(
                    "Stored document checksum verification failed."
                )

            if len(content) != expected_file_size:
                raise DocumentProcessingServiceError(
                    "Stored document file-size verification failed."
                )

            # =================================================
            # Parsing Status
            # =================================================

            self.set_processing_status(
                db=db,
                job_id=job_id,
                new_status="parsing",
            )

            # =================================================
            # Extraction Status
            # =================================================

            self.set_processing_status(
                db=db,
                job_id=job_id,
                new_status="extracting",
            )

            # =================================================
            # Execute LangChain Parsing, OCR and Chunking
            # =================================================

            result = self.ingestion.process_document(
                document_id=str(document_id),
                version_number=version_number,
                owner_user_id=owner_user_id,
                filename=original_filename,
                content=content,
                tenant_id=tenant_id,
            )

            if result.processing_status != "extracted_and_chunked":
                raise DocumentProcessingServiceError(
                    "Document extraction and chunking are incomplete."
                )

            if not result.chunks:
                raise DocumentProcessingServiceError(
                    "No document chunks were generated."
                )

            # =================================================
            # Chunking Status
            # =================================================

            self.set_processing_status(
                db=db,
                job_id=job_id,
                new_status="chunking",
            )

            # =================================================
            # Persist Chunks
            # =================================================

            chunk_count = self.persistence.save_chunks(
                db=db,
                result=result,
                job_id=job_id,
            )

            # save_chunks() updates the job and version
            # status to "processed".
            #
            # Commit chunks and completed status together.

            db.commit()

            logger.info(
                "Document processing completed: "
                "document_id=%s version=%s chunks=%s",
                document_id,
                version_number,
                chunk_count,
            )

            return chunk_count

        # ====================================================
        # Step 3: Handle Processing Failure
        # ====================================================

        except Exception as exc:

            db.rollback()

            logger.exception(
                "Document processing failed: "
                "document_id=%s version=%s job_id=%s",
                document_id,
                version_number,
                job_id,
            )

            # =================================================
            # Persist Failure Status
            # =================================================

            try:

                self.persistence.mark_failed(
                    db=db,
                    job_id=job_id,
                    error_message=(
                        "Document extraction or processing failed."
                    ),
                )

                db.commit()

                logger.warning(
                    "Document ingestion failure recorded: "
                    "document_id=%s version=%s job_id=%s",
                    document_id,
                    version_number,
                    job_id,
                )

            except Exception:

                db.rollback()

                logger.exception(
                    "Unable to persist document processing failure."
                )

            raise DocumentProcessingServiceError(
                "Document processing could not be completed."
            ) from exc


# ============================================================
# Dependency Provider
# ============================================================

def get_document_processing_service(
    storage: DocumentStorageService,
) -> DocumentProcessingService:
    """Construct the document processing service."""

    return DocumentProcessingService(
        storage=storage
    )