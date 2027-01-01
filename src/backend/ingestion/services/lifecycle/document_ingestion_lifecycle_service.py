"""
Enterprise Grade Agentic RAG Platform
Phase 3.8 - Document Ingestion Lifecycle Service

Responsibilities:
- Track ingestion processing states
- Validate processing state transitions
- Track retry attempts
- Record processing failures
- Maintain processing timestamps
- Provide structured lifecycle information

This service does not:
- Upload files
- Parse documents
- Generate embeddings
- Write to ChromaDB
- Make authorization decisions
"""

import logging

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


logger = logging.getLogger(__name__)


# ============================================================
# Exceptions
# ============================================================

class IngestionLifecycleError(Exception):
    """Base exception for ingestion lifecycle failures."""


class InvalidStateTransition(IngestionLifecycleError):
    """Raised when an invalid state transition is attempted."""


class IngestionRetryLimitExceeded(IngestionLifecycleError):
    """Raised when retry attempts exceed the configured limit."""


# ============================================================
# Processing Status
# ============================================================

class IngestionStatus(str, Enum):

    UPLOADED = "uploaded"

    VALIDATING = "validating"

    PARSING = "parsing"

    EXTRACTING = "extracting"

    CHUNKING = "chunking"

    PROCESSED = "processed"

    FAILED = "failed"

    PENDING_RETRY = "pending_retry"


# ============================================================
# Allowed State Transitions
# ============================================================

ALLOWED_TRANSITIONS = {

    IngestionStatus.UPLOADED: {
        IngestionStatus.VALIDATING,
        IngestionStatus.FAILED,
    },

    IngestionStatus.VALIDATING: {
        IngestionStatus.PARSING,
        IngestionStatus.FAILED,
    },

    IngestionStatus.PARSING: {
        IngestionStatus.EXTRACTING,
        IngestionStatus.FAILED,
    },

    IngestionStatus.EXTRACTING: {
        IngestionStatus.CHUNKING,
        IngestionStatus.FAILED,
    },

    IngestionStatus.CHUNKING: {
        IngestionStatus.PROCESSED,
        IngestionStatus.FAILED,
    },

    IngestionStatus.PROCESSED: set(),

    IngestionStatus.FAILED: {
        IngestionStatus.PENDING_RETRY,
    },

    IngestionStatus.PENDING_RETRY: {
        IngestionStatus.VALIDATING,
        IngestionStatus.FAILED,
    },
}


# ============================================================
# Lifecycle Record
# ============================================================

@dataclass
class IngestionLifecycleRecord:

    document_id: str

    version_number: int

    status: IngestionStatus = IngestionStatus.UPLOADED

    retry_count: int = 0

    max_retries: int = 3

    error_message: str | None = None

    started_at: datetime | None = None

    completed_at: datetime | None = None

    updated_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    metadata: dict[str, Any] = field(
        default_factory=dict
    )


# ============================================================
# Lifecycle Service
# ============================================================

class DocumentIngestionLifecycleService:
    """Manage document ingestion state transitions."""

    @staticmethod
    def transition(
        record: IngestionLifecycleRecord,
        new_status: IngestionStatus,
    ) -> IngestionLifecycleRecord:

        allowed = ALLOWED_TRANSITIONS.get(
            record.status,
            set(),
        )

        if new_status not in allowed:
            raise InvalidStateTransition(
                f"Invalid ingestion transition: "
                f"{record.status.value} -> {new_status.value}"
            )

        now = datetime.now(timezone.utc)

        record.status = new_status
        record.updated_at = now

        if new_status == IngestionStatus.VALIDATING:
            if record.started_at is None:
                record.started_at = now

            record.error_message = None

        if new_status == IngestionStatus.PROCESSED:
            record.completed_at = now
            record.error_message = None

        if new_status == IngestionStatus.FAILED:
            record.completed_at = None

        logger.info(
            "Document ingestion status changed. "
            "Document ID: %s, Version: %s, Status: %s",
            record.document_id,
            record.version_number,
            record.status.value,
        )

        return record

    @staticmethod
    def mark_failed(
        record: IngestionLifecycleRecord,
        error_message: str,
    ) -> IngestionLifecycleRecord:

        if record.status == IngestionStatus.PROCESSED:
            raise InvalidStateTransition(
                "A processed document cannot be marked failed."
            )

        if record.status != IngestionStatus.FAILED:
            DocumentIngestionLifecycleService.transition(
                record,
                IngestionStatus.FAILED,
            )

        record.error_message = error_message
        record.updated_at = datetime.now(timezone.utc)

        return record

    @staticmethod
    def schedule_retry(
        record: IngestionLifecycleRecord,
    ) -> IngestionLifecycleRecord:

        if record.status != IngestionStatus.FAILED:
            raise InvalidStateTransition(
                "Only failed ingestion jobs can be retried."
            )

        if record.retry_count >= record.max_retries:
            raise IngestionRetryLimitExceeded(
                "Maximum ingestion retry attempts exceeded."
            )

        record.retry_count += 1

        DocumentIngestionLifecycleService.transition(
            record,
            IngestionStatus.PENDING_RETRY,
        )

        logger.info(
            "Document ingestion retry scheduled. "
            "Document ID: %s, Attempt: %s",
            record.document_id,
            record.retry_count,
        )

        return record


# ============================================================
# Dependency Provider
# ============================================================

def get_document_ingestion_lifecycle_service(
) -> DocumentIngestionLifecycleService:
    """Provide the ingestion lifecycle service."""

    return DocumentIngestionLifecycleService()