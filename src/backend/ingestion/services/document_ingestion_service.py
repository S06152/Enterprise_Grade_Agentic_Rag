"""
Enterprise Grade Agentic RAG Platform
Phase 3.9 - Document Ingestion Coordinator

Responsibilities:
- Coordinate native document parsing
- Integrate scanned-PDF OCR
- Integrate embedded Office-image OCR
- Support direct PNG/JPG/JPEG OCR
- Combine extracted LangChain Documents
- Preserve trusted ownership metadata
- Generate LangChain document chunks
- Return structured ingestion results

AI framework:
    LangChain

Agent orchestration:
    LangGraph (later phases)

This service does not:
- Authenticate users
- Grant document permissions
- Upload or delete Supabase objects
- Commit database transactions
- Generate embeddings
- Write to ChromaDB
"""

# ============================================================
# Standard Library
# ============================================================

import hashlib
import logging

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


# ============================================================
# Third-Party Imports
# ============================================================

from langchain_core.documents import Document


# ============================================================
# Application Imports
# ============================================================

from src.backend.ingestion.services.parsing.document_parser_service import (
    DocumentParserService,
    DocumentParsingError,
)

from src.backend.ingestion.services.chunking.document_chunking_service import (
    DocumentChunkingService,
    DocumentChunkingError,
)

from src.backend.ingestion.services.extraction.document_ocr_service import (
    DocumentOCRService,
    DocumentOCRError,
)


# ============================================================
# Configuration
# ============================================================

logger = logging.getLogger(__name__)


# ============================================================
# Exceptions
# ============================================================

class DocumentIngestionError(Exception):
    """Base exception for document ingestion failures."""


class DocumentExtractionError(DocumentIngestionError):
    """Raised when document extraction fails."""


class DocumentProcessingError(DocumentIngestionError):
    """Raised when document chunking fails."""


# ============================================================
# Processing Result
# ============================================================

@dataclass
class DocumentIngestionResult:
    """Structured result after extraction and chunking."""

    document_id: str
    version_number: int
    owner_user_id: str
    filename: str
    processing_status: str
    extracted_document_count: int
    chunk_count: int
    extracted_documents: list[Document]
    chunks: list[Document]
    metadata: dict[str, Any] = field(default_factory=dict)


# ============================================================
# Document Ingestion Service
# ============================================================

class DocumentIngestionService:
    """Coordinate document parsing, OCR and chunking."""

    IMAGE_EXTENSIONS = {
        "png",
        "jpg",
        "jpeg",
    }

    OFFICE_EXTENSIONS = {
        "docx",
        "xlsx",
        "pptx",
    }

    PARSER_EXTENSIONS = {
        "pdf",
        "docx",
        "txt",
        "csv",
        "xlsx",
        "pptx",
        "json",
    }

    # ========================================================
    # Initialization
    # ========================================================

    def __init__(
        self,
        parser: DocumentParserService | None = None,
        ocr: DocumentOCRService | None = None,
        chunker: DocumentChunkingService | None = None,
    ) -> None:

        self.parser = (
            parser
            if parser is not None
            else DocumentParserService()
        )

        self.ocr = (
            ocr
            if ocr is not None
            else DocumentOCRService()
        )

        self.chunker = (
            chunker
            if chunker is not None
            else DocumentChunkingService()
        )

    # ========================================================
    # Validate Processing Input
    # ========================================================

    @staticmethod
    def validate_input(
        document_id: str,
        version_number: int,
        owner_user_id: str,
        filename: str,
        content: bytes,
    ) -> None:
        """Validate document-processing input."""

        if (
            not isinstance(document_id, str)
            or not document_id.strip()
        ):
            raise DocumentIngestionError(
                "Document ID is required."
            )

        if (
            not isinstance(owner_user_id, str)
            or not owner_user_id.strip()
        ):
            raise DocumentIngestionError(
                "Document owner ID is required."
            )

        if (
            not isinstance(version_number, int)
            or isinstance(version_number, bool)
            or version_number < 1
        ):
            raise DocumentIngestionError(
                "Invalid document version number."
            )

        if (
            not isinstance(filename, str)
            or not filename.strip()
        ):
            raise DocumentIngestionError(
                "Filename is required."
            )

        if (
            not isinstance(content, bytes)
            or not content
        ):
            raise DocumentIngestionError(
                "Document content must be non-empty bytes."
            )

    # ========================================================
    # Apply Trusted Metadata
    # ========================================================

    @staticmethod
    def apply_metadata(
        documents: list[Document],
        *,
        document_id: str,
        version_number: int,
        owner_user_id: str,
        tenant_id: str | None,
        filename: str,
        extension: str,
    ) -> list[Document]:
        """
        Apply trusted metadata to extracted LangChain Documents.

        Ownership and tenant identifiers must originate
        from authenticated backend/database context.
        """

        result: list[Document] = []

        for document in documents:

            if not isinstance(document, Document):
                raise DocumentExtractionError(
                    "Invalid extracted document structure."
                )

            if not isinstance(document.page_content, str):
                raise DocumentExtractionError(
                    "Extracted document content must be text."
                )

            text = document.page_content.strip()

            if not text:
                continue

            metadata: dict[str, Any] = {
                **document.metadata,
                "document_id": document_id,
                "version_number": version_number,
                "owner_user_id": owner_user_id,
                "source": filename,
                "file_type": extension,
            }

            if tenant_id is not None:
                metadata["tenant_id"] = str(tenant_id)
            else:
                metadata.pop("tenant_id", None)

            result.append(
                Document(
                    page_content=text,
                    metadata=metadata,
                )
            )

        return result

    # ========================================================
    # Deduplicate Extracted Sections
    # ========================================================

    @staticmethod
    def deduplicate_documents(
        documents: list[Document],
    ) -> list[Document]:
        """
        Remove exact duplicate extracted sections only when
        both their content and structural location match.

        Preserve repeated content appearing in different
        pages, slides, rows or document sections.
        """

        result: list[Document] = []
        seen: set[tuple] = set()

        for document in documents:

            if not isinstance(document, Document):
                raise DocumentExtractionError(
                    "Invalid extracted document structure."
                )

            text = document.page_content.strip()

            if not text:
                continue

            checksum = hashlib.sha256(
                text.encode("utf-8")
            ).hexdigest()

            location = (
                document.metadata.get("source"),
                document.metadata.get("page_number"),
                document.metadata.get("slide_number"),
                document.metadata.get("sheet_name"),
                document.metadata.get("table_number"),
                document.metadata.get("row_number"),
                document.metadata.get("paragraph_number"),
                document.metadata.get("shape_number"),
                document.metadata.get("section_number"),
                document.metadata.get("embedded_image"),
                document.metadata.get("content_type"),
            )

            key = (
                checksum,
                location,
            )

            if key in seen:
                continue

            seen.add(key)

            result.append(document)

        return result

    # ========================================================
    # Extract Document Content
    # ========================================================

    def extract_content(
        self,
        *,
        filename: str,
        content: bytes,
        document_id: str,
        version_number: int,
        owner_user_id: str,
        tenant_id: str | None,
    ) -> list[Document]:
        """
        Extract native text and OCR content.

        PDF:
            Native text plus OCR for pages without text.

        Office:
            Native text/tables plus embedded-image OCR.

        Images:
            Direct OCR.
        """

        extension = (
            Path(filename).suffix.lower().lstrip(".")
        )

        # ====================================================
        # Validate Supported Format
        # ====================================================

        supported_extensions = (
            self.IMAGE_EXTENSIONS
            | self.PARSER_EXTENSIONS
        )

        if extension not in supported_extensions:
            raise DocumentExtractionError(
                "Unsupported document format."
            )

        try:

            # =================================================
            # Direct Image OCR
            # =================================================

            if extension in self.IMAGE_EXTENSIONS:

                extracted = self.ocr.extract_image_text(
                    filename=filename,
                    content=content,
                    document_id=document_id,
                    version_number=version_number,
                    owner_user_id=owner_user_id,
                    tenant_id=tenant_id,
                )

            # =================================================
            # Native Document Parsing
            # =================================================

            else:

                extracted = self.parser.parse(
                    filename=filename,
                    content=content,
                    document_id=document_id,
                    version_number=version_number,
                    owner_user_id=owner_user_id,
                    tenant_id=tenant_id,
                )

                # =============================================
                # Scanned PDF OCR
                # =============================================

                if extension == "pdf":

                    scanned_documents = (
                        self.ocr.extract_scanned_pdf_text(
                            filename=filename,
                            content=content,
                        )
                    )

                    extracted.extend(scanned_documents)

                # =============================================
                # Embedded Office Image OCR
                # =============================================

                if extension in self.OFFICE_EXTENSIONS:

                    image_documents = (
                        self.ocr.extract_office_image_text(
                            filename=filename,
                            content=content,
                        )
                    )

                    extracted.extend(image_documents)

        except (
            DocumentParsingError,
            DocumentOCRError,
        ) as exc:

            logger.exception(
                "Document extraction failed. "
                "Document ID: %s, Version: %s",
                document_id,
                version_number,
            )

            raise DocumentExtractionError(
                "Unable to extract document content."
            ) from exc

        except DocumentIngestionError:
            raise

        except Exception as exc:

            logger.exception(
                "Unexpected document extraction failure."
            )

            raise DocumentExtractionError(
                "Document extraction failed."
            ) from exc

        # ====================================================
        # Apply Trusted Metadata
        # ====================================================

        extracted_documents = self.apply_metadata(
            extracted,
            document_id=document_id,
            version_number=version_number,
            owner_user_id=owner_user_id,
            tenant_id=tenant_id,
            filename=filename,
            extension=extension,
        )

        # ====================================================
        # Deduplicate Extracted Sections
        # ====================================================

        return self.deduplicate_documents(
            extracted_documents
        )

    # ========================================================
    # Process Document
    # ========================================================

    def process_document(
        self,
        *,
        document_id: str,
        version_number: int,
        owner_user_id: str,
        filename: str,
        content: bytes,
        tenant_id: str | None = None,
    ) -> DocumentIngestionResult:
        """
        Extract and chunk an authorized document.

        Persistence is handled by the separate
        ingestion persistence service.
        """

        # ====================================================
        # Step 1: Validate Input
        # ====================================================

        self.validate_input(
            document_id=document_id,
            version_number=version_number,
            owner_user_id=owner_user_id,
            filename=filename,
            content=content,
        )

        # ====================================================
        # Step 2: Extract Content
        # ====================================================

        extracted_documents = self.extract_content(
            filename=filename,
            content=content,
            document_id=document_id,
            version_number=version_number,
            owner_user_id=owner_user_id,
            tenant_id=tenant_id,
        )

        # ====================================================
        # Step 3: Handle Empty Extraction
        # ====================================================

        if not extracted_documents:

            extension = (
                Path(filename).suffix.lower().lstrip(".")
            )

            if extension in self.IMAGE_EXTENSIONS:
                raise DocumentExtractionError(
                    "Image is valid but contains no OCR-readable text."
                )

            raise DocumentExtractionError(
                "No extractable document content was found."
            )

        # ====================================================
        # Step 4: LangChain Chunking
        # ====================================================

        try:
            chunks = self.chunker.chunk_documents(
                documents=extracted_documents,
                document_id=document_id,
                version_number=version_number,
                owner_user_id=owner_user_id,
                tenant_id=tenant_id,
            )

        except DocumentChunkingError as exc:

            logger.exception(
                "Document chunking failed. "
                "Document ID: %s, Version: %s",
                document_id,
                version_number,
            )

            raise DocumentProcessingError(
                "Unable to generate document chunks."
            ) from exc

        except Exception as exc:

            logger.exception(
                "Unexpected document chunking failure."
            )

            raise DocumentProcessingError(
                "Document chunking failed."
            ) from exc

        if not chunks:
            raise DocumentProcessingError(
                "No document chunks were generated."
            )

        # ====================================================
        # Step 5: Return Processing Result
        # ====================================================

        result = DocumentIngestionResult(
            document_id=document_id,
            version_number=version_number,
            owner_user_id=owner_user_id,
            filename=filename,
            processing_status="extracted_and_chunked",
            extracted_document_count=len(extracted_documents),
            chunk_count=len(chunks),
            extracted_documents=extracted_documents,
            chunks=chunks,
            metadata={
                "file_type": (
                    Path(filename).suffix.lower().lstrip(".")
                ),
                "tenant_id": tenant_id,
                "extraction_completed": True,
                "chunking_completed": True,
                "persistence_completed": False,
            },
        )

        logger.info(
            "Document extraction and chunking completed. "
            "Document ID: %s, Version: %s, Chunks: %s",
            document_id,
            version_number,
            len(chunks),
        )

        return result


# ============================================================
# Dependency Provider
# ============================================================

def get_document_ingestion_service() -> DocumentIngestionService:
    """Provide the configured document ingestion coordinator."""

    return DocumentIngestionService()