"""
Enterprise Grade Agentic RAG Platform
Phase 3 - Background Document Ingestion

Responsibilities:
- Execute document ingestion after upload
- Use a separate SQLAlchemy session
- Invoke the existing DocumentProcessingService
- Record processing failures
- Preserve existing document metadata

Execution:
    FastAPI BackgroundTasks

Limitations:
    BackgroundTasks are not durable.
    Render restarts can interrupt processing.

Excluded:
    Worker leases
    Heartbeats
    Kafka
    Migration 008
"""

# ============================================================
# Standard Library
# ============================================================

import logging


# ============================================================
# Application Imports
# ============================================================

from src.backend.core.database.database import SessionLocal

from src.backend.documents.services.document_storage_service import (
    DocumentStorageService,
)

from src.backend.ingestion.services.processing.document_processing_service import (
    DocumentProcessingService,
)


# ============================================================
# Configuration
# ============================================================

logger = logging.getLogger(__name__)


# ============================================================
# Background Ingestion Service
# ============================================================

class DocumentIngestionBackgroundService:
    """Execute document ingestion using an isolated DB session."""

    def process(
        self,
        *,
        document_id: str,
        version_number: int,
        job_id: str,
    ) -> None:
        """Process one previously created ingestion job."""

        # ====================================================
        # Database Availability
        # ====================================================

        if SessionLocal is None:
            logger.error(
                "Ingestion cannot start: database unavailable. "
                "Document: %s, Version: %s, Job: %s",
                document_id,
                version_number,
                job_id,
            )
            return

        # ====================================================
        # Execute Background Processing
        # ====================================================

        try:

            with SessionLocal() as db:

                try:

                    # ========================================
                    # Initialize Storage
                    # ========================================

                    storage = DocumentStorageService()

                    # ========================================
                    # Initialize Processing Service
                    # ========================================

                    processor = DocumentProcessingService(
                        storage=storage
                    )

                    # ========================================
                    # Process Document Version
                    # ========================================

                    chunk_count = processor.process_version(
                        db=db,
                        document_id=document_id,
                        version_number=version_number,
                        job_id=job_id,
                    )

                    # ========================================
                    # Success Logging
                    # ========================================

                    logger.info(
                        "Background ingestion completed: "
                        "document_id=%s version=%s "
                        "job_id=%s chunks=%s",
                        document_id,
                        version_number,
                        job_id,
                        chunk_count,
                    )

                except Exception:

                    # ========================================
                    # Rollback Uncommitted Changes
                    # ========================================

                    db.rollback()

                    logger.exception(
                        "Background ingestion failed: "
                        "document_id=%s version=%s job_id=%s",
                        document_id,
                        version_number,
                        job_id,
                    )

        except Exception:

            logger.exception(
                "Background ingestion execution failed: "
                "document_id=%s version=%s job_id=%s",
                document_id,
                version_number,
                job_id,
            )


# ============================================================
# FastAPI Background Task Entry Point
# ============================================================

def execute_document_ingestion(
    document_id: str,
    version_number: int,
    job_id: str,
) -> None:
    """FastAPI background-task entry point."""

    service = DocumentIngestionBackgroundService()

    service.process(
        document_id=document_id,
        version_number=version_number,
        job_id=job_id,
    )