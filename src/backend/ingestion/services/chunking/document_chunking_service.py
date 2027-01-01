"""
Enterprise Grade Agentic RAG Platform
Phase 3.7 - LangChain Document Chunking Service

Responsibilities:
- Split LangChain Documents into chunks
- Preserve source and structural metadata
- Generate deterministic chunk IDs
- Calculate SHA-256 checksums
- Track document versions
- Track chunking strategy versions
- Support configurable chunk size and overlap
- Preserve legitimate repeated content
- Preserve ownership and tenant metadata

Framework:
    LangChain

This service does not:
- Modify Supabase Storage
- Modify Neon PostgreSQL
- Generate embeddings
- Write to ChromaDB
- Grant document permissions
"""

import hashlib
import logging

from dataclasses import dataclass
from typing import Any

from langchain_core.documents import Document
from langchain_text_splitters import (
    RecursiveCharacterTextSplitter,
)


logger = logging.getLogger(__name__)


# ============================================================
# Exceptions
# ============================================================

class DocumentChunkingError(Exception):
    """Raised when document chunking fails."""


# ============================================================
# Chunking Configuration
# ============================================================

@dataclass(frozen=True)
class ChunkingConfig:
    """Configuration for LangChain document splitting."""

    chunk_size: int = 1000
    chunk_overlap: int = 200

    strategy_name: str = "recursive_character"
    strategy_version: str = "1.0"


# ============================================================
# Document Chunking Service
# ============================================================

class DocumentChunkingService:
    """Split parsed LangChain Documents into metadata-rich chunks."""

    def __init__(
        self,
        config: ChunkingConfig | None = None,
    ) -> None:

        self.config = config or ChunkingConfig()

        if (
            not isinstance(self.config.chunk_size, int)
            or isinstance(self.config.chunk_size, bool)
            or self.config.chunk_size <= 0
        ):
            raise DocumentChunkingError(
                "Chunk size must be a positive integer."
            )

        if (
            not isinstance(self.config.chunk_overlap, int)
            or isinstance(self.config.chunk_overlap, bool)
            or self.config.chunk_overlap < 0
        ):
            raise DocumentChunkingError(
                "Chunk overlap must be a non-negative integer."
            )

        if (
            self.config.chunk_overlap
            >= self.config.chunk_size
        ):
            raise DocumentChunkingError(
                "Chunk overlap must be smaller than chunk size."
            )

        if not self.config.strategy_version:
            raise DocumentChunkingError(
                "Chunking strategy version is required."
            )

        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.config.chunk_size,
            chunk_overlap=self.config.chunk_overlap,
            length_function=len,
            separators=[
                "\n\n",
                "\n",
                ". ",
                " ",
                "",
            ],
        )

    # ========================================================
    # Calculate Checksum
    # ========================================================

    @staticmethod
    def calculate_checksum(
        text: str,
    ) -> str:
        """Calculate SHA-256 checksum for chunk text."""

        return hashlib.sha256(
            text.encode("utf-8")
        ).hexdigest()

    # ========================================================
    # Generate Chunk ID
    # ========================================================

    @staticmethod
    def generate_chunk_id(
        document_id: str,
        version_number: int,
        chunk_index: int,
        checksum: str,
        strategy_version: str,
    ) -> str:
        """Generate a deterministic chunk identifier."""

        value = (
            f"{document_id}:"
            f"{version_number}:"
            f"{chunk_index}:"
            f"{checksum}:"
            f"{strategy_version}"
        )

        return hashlib.sha256(
            value.encode("utf-8")
        ).hexdigest()

    # ========================================================
    # Chunk Documents
    # ========================================================

    def chunk_documents(
        self,
        *,
        documents: list[Document],
        document_id: str,
        version_number: int,
        owner_user_id: str,
        tenant_id: str | None = None,
    ) -> list[Document]:
        """
        Split parsed documents and propagate trusted metadata.

        Document IDs and ownership must originate from
        authenticated backend/database context.
        """

        if not isinstance(documents, list) or not documents:
            raise DocumentChunkingError(
                "No parsed documents supplied."
            )

        if not isinstance(document_id, str) or not document_id:
            raise DocumentChunkingError(
                "Document ID is required."
            )

        if not isinstance(owner_user_id, str) or not owner_user_id:
            raise DocumentChunkingError(
                "Document owner ID is required."
            )

        if (
            not isinstance(version_number, int)
            or isinstance(version_number, bool)
            or version_number < 1
        ):
            raise DocumentChunkingError(
                "Version number must be positive."
            )

        for document in documents:
            if not isinstance(document, Document):
                raise DocumentChunkingError(
                    "All inputs must be LangChain Documents."
                )

        try:
            split_documents = self.splitter.split_documents(
                documents
            )

        except Exception as exc:
            logger.exception(
                "LangChain document splitting failed."
            )

            raise DocumentChunkingError(
                "Unable to split document content."
            ) from exc

        result: list[Document] = []

        for chunk in split_documents:

            text = chunk.page_content.strip()

            if not text:
                continue

            checksum = self.calculate_checksum(text)

            chunk_index = len(result) + 1

            chunk_id = self.generate_chunk_id(
                document_id=document_id,
                version_number=version_number,
                chunk_index=chunk_index,
                checksum=checksum,
                strategy_version=(
                    self.config.strategy_version
                ),
            )

            metadata: dict[str, Any] = {
                **chunk.metadata,
                "document_id": document_id,
                "version_number": version_number,
                "owner_user_id": owner_user_id,
                "chunk_id": chunk_id,
                "chunk_index": chunk_index,
                "chunk_checksum_sha256": checksum,
                "chunk_size": self.config.chunk_size,
                "chunk_overlap": self.config.chunk_overlap,
                "chunking_strategy": (
                    self.config.strategy_name
                ),
                "chunking_strategy_version": (
                    self.config.strategy_version
                ),
            }

            if tenant_id is not None:
                metadata["tenant_id"] = tenant_id
            else:
                metadata.pop("tenant_id", None)

            result.append(
                Document(
                    page_content=text,
                    metadata=metadata,
                )
            )

        if not result:
            raise DocumentChunkingError(
                "No valid document chunks generated."
            )

        logger.info(
            "Document chunking completed. "
            "Document ID: %s, Version: %s, Chunks: %s",
            document_id,
            version_number,
            len(result),
        )

        return result


# ============================================================
# Dependency Provider
# ============================================================

def get_document_chunking_service() -> DocumentChunkingService:
    """Provide the configured document chunking service."""

    return DocumentChunkingService()