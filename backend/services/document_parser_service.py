"""
Enterprise Grade Agentic RAG Platform
Phase 3.5 - LangChain Document Parser

Supported formats:
- PDF
- DOCX
- TXT
- CSV
- XLSX
- PPTX
- JSON

Responsibilities:
- Extract native document text
- Extract structured table content
- Preserve source metadata
- Preserve page, paragraph, row, sheet and slide information
- Return LangChain Document objects
- Handle parsing failures safely

OCR:
- Scanned PDF OCR is handled by DocumentOCRService
- Embedded-image OCR is handled by DocumentOCRService
- Direct PNG/JPG/JPEG OCR is handled by DocumentOCRService

This service does not:
- Authenticate users
- Grant document permissions
- Modify Supabase Storage
- Modify Neon PostgreSQL
- Generate embeddings
- Write to ChromaDB

AI framework:
- LangChain

Agent orchestration:
- LangGraph (later phases)
"""

import csv
import io
import json
import logging

from pathlib import Path
from typing import Any

from docx import Document as WordDocument
from langchain_core.documents import Document
from openpyxl import load_workbook
from pptx import Presentation
from pypdf import PdfReader


logger = logging.getLogger(__name__)


# ============================================================
# Exceptions
# ============================================================

class DocumentParsingError(Exception):
    """Raised when document parsing fails."""


class UnsupportedDocumentFormat(DocumentParsingError):
    """Raised when a document format is unsupported."""


# ============================================================
# Document Parser Service
# ============================================================

class DocumentParserService:
    """
    Convert validated document bytes into LangChain Documents.

    Input:
        filename
        content
        trusted document metadata

    Output:
        list[Document]

    Each Document contains:
        page_content
        metadata
    """

    PARSER_VERSION = "1.3"

    SUPPORTED_EXTENSIONS = {
        "pdf",
        "docx",
        "txt",
        "csv",
        "xlsx",
        "pptx",
        "json",
    }

    # ========================================================
    # Public Parse Method
    # ========================================================

    def parse(
        self,
        *,
        filename: str,
        content: bytes,
        document_id: str | None = None,
        version_number: int | None = None,
        owner_user_id: str | None = None,
        tenant_id: str | None = None,
    ) -> list[Document]:
        """
        Parse validated document content.

        Return LangChain Documents with source metadata.

        A fully scanned PDF may return an empty list.
        The ingestion coordinator must then invoke OCR.
        """

        if not isinstance(filename, str) or not filename:
            raise DocumentParsingError(
                "A valid filename is required."
            )

        if not isinstance(content, bytes) or not content:
            raise DocumentParsingError(
                "Document content must be non-empty bytes."
            )

        extension = (
            Path(filename).suffix.lower().lstrip(".")
        )

        parsers = {
            "pdf": self._parse_pdf,
            "docx": self._parse_docx,
            "txt": self._parse_text,
            "csv": self._parse_csv,
            "xlsx": self._parse_xlsx,
            "pptx": self._parse_pptx,
            "json": self._parse_json,
        }

        if extension not in parsers:
            raise UnsupportedDocumentFormat(
                f"Unsupported parser format: .{extension}"
            )

        try:
            parsed_documents = parsers[extension](content)

        except DocumentParsingError:
            raise

        except Exception as exc:
            logger.exception(
                "Document parsing failed for format %s",
                extension,
            )

            raise DocumentParsingError(
                "Unable to parse document content."
            ) from exc

        results: list[Document] = []

        for section_number, parsed_document in enumerate(
            parsed_documents,
            start=1,
        ):

            if not isinstance(parsed_document, Document):
                raise DocumentParsingError(
                    "Parser returned an invalid document object."
                )

            text = parsed_document.page_content.strip()

            if not text:
                continue

            metadata: dict[str, Any] = {
                **parsed_document.metadata,
                "source": filename,
                "file_type": extension,
                "parser_version": self.PARSER_VERSION,
                "section_number": section_number,
            }

            if document_id is not None:
                metadata["document_id"] = str(document_id)

            if version_number is not None:
                metadata["version_number"] = version_number

            if owner_user_id is not None:
                metadata["owner_user_id"] = str(owner_user_id)

            if tenant_id is not None:
                metadata["tenant_id"] = str(tenant_id)

            results.append(
                Document(
                    page_content=text,
                    metadata=metadata,
                )
            )

        # A fully scanned PDF can legitimately contain
        # no native extractable text.
        #
        # Return an empty list so the ingestion coordinator
        # can invoke scanned-PDF OCR.

        if not results and extension == "pdf":
            logger.info(
                "PDF contains no native extractable text. "
                "OCR processing is required."
            )

            return []

        if not results:
            raise DocumentParsingError(
                "No extractable text was found."
            )

        logger.info(
            "Document parsing completed. "
            "Format: %s, Sections: %s",
            extension,
            len(results),
        )

        return results

    # ========================================================
    # PDF
    # ========================================================

    @staticmethod
    def _parse_pdf(
        content: bytes,
    ) -> list[Document]:
        """Extract native PDF text with page numbers."""

        reader = PdfReader(
            io.BytesIO(content),
            strict=True,
        )

        if reader.is_encrypted:
            raise DocumentParsingError(
                "Encrypted PDFs are not supported."
            )

        documents: list[Document] = []

        for page_number, page in enumerate(
            reader.pages,
            start=1,
        ):

            text = page.extract_text() or ""

            if not text.strip():
                continue

            documents.append(
                Document(
                    page_content=text.strip(),
                    metadata={
                        "page_number": page_number,
                        "content_type": "text",
                    },
                )
            )

        return documents

    # ========================================================
    # DOCX
    # ========================================================

    @staticmethod
    def _parse_docx(
        content: bytes,
    ) -> list[Document]:
        """Extract Word paragraphs and tables."""

        word_document = WordDocument(
            io.BytesIO(content)
        )

        documents: list[Document] = []

        # ====================================================
        # Paragraph Extraction
        # ====================================================

        for paragraph_number, paragraph in enumerate(
            word_document.paragraphs,
            start=1,
        ):

            text = paragraph.text.strip()

            if not text:
                continue

            style_name = (
                paragraph.style.name
                if paragraph.style is not None
                else "Unknown"
            )
            documents.append(
                Document(
                    page_content=text,
                    metadata={
                        "paragraph_number": paragraph_number,
                        "content_type": "paragraph",
                        "style": style_name,
                    },
                )
            )

        # ====================================================
        # Table Extraction
        # ====================================================

        for table_number, table in enumerate(
            word_document.tables,
            start=1,
        ):

            for row_number, row in enumerate(
                table.rows,
                start=1,
            ):

                values = [
                    cell.text.strip()
                    for cell in row.cells
                ]

                if not any(values):
                    continue

                documents.append(
                    Document(
                        page_content=" | ".join(values),
                        metadata={
                            "table_number": table_number,
                            "row_number": row_number,
                            "column_count": len(values),
                            "content_type": "table_row",
                        },
                    )
                )

        return documents

    # ========================================================
    # TXT
    # ========================================================

    @staticmethod
    def _parse_text(
        content: bytes,
    ) -> list[Document]:
        """Extract UTF-8 text."""

        text = content.decode(
            "utf-8-sig"
        ).strip()

        if not text:
            return []

        return [
            Document(
                page_content=text,
                metadata={
                    "content_type": "text",
                },
            )
        ]

    # ========================================================
    # CSV
    # ========================================================

    @staticmethod
    def _parse_csv(
        content: bytes,
    ) -> list[Document]:
        """Extract CSV rows with row and column metadata."""

        text = content.decode(
            "utf-8-sig"
        )

        stream = io.StringIO(text)

        reader = csv.reader(
            stream,
            strict=True,
        )

        documents: list[Document] = []

        for row_number, row in enumerate(
            reader,
            start=1,
        ):

            values = [
                str(value).strip()
                for value in row
            ]

            if not any(values):
                continue

            documents.append(
                Document(
                    page_content=" | ".join(values),
                    metadata={
                        "row_number": row_number,
                        "column_count": len(values),
                        "content_type": "table_row",
                    },
                )
            )

        return documents

    # ========================================================
    # XLSX
    # ========================================================

    @staticmethod
    def _parse_xlsx(
        content: bytes,
    ) -> list[Document]:
        """Extract Excel worksheet data."""

        workbook = load_workbook(
            io.BytesIO(content),
            read_only=True,
            data_only=True,
            keep_links=False,
        )

        documents: list[Document] = []

        try:

            for sheet in workbook.worksheets:

                for row_number, row in enumerate(
                    sheet.iter_rows(
                        values_only=True
                    ),
                    start=1,
                ):

                    values = [
                        str(value)
                        if value is not None
                        else ""
                        for value in row
                    ]

                    if not any(
                        value.strip()
                        for value in values
                    ):
                        continue

                    documents.append(
                        Document(
                            page_content=" | ".join(values),
                            metadata={
                                "sheet_name": sheet.title,
                                "row_number": row_number,
                                "column_count": len(values),
                                "content_type": "table_row",
                            },
                        )
                    )

        finally:
            workbook.close()

        return documents

    # ========================================================
    # PPTX
    # ========================================================

    @staticmethod
    def _parse_pptx(
        content: bytes,
    ) -> list[Document]:
        """Extract PowerPoint slide text and tables."""

        presentation = Presentation(
            io.BytesIO(content)
        )

        documents: list[Document] = []

        for slide_number, slide in enumerate(
            presentation.slides,
            start=1,
        ):

            # =================================================
            # Slide Text
            # =================================================

            for shape_number, shape in enumerate(
                slide.shapes,
                start=1,
            ):

                if shape.has_text_frame:

                    text = shape.text.strip()

                    if text:
                        documents.append(
                            Document(
                                page_content=text,
                                metadata={
                                    "slide_number": slide_number,
                                    "shape_number": shape_number,
                                    "content_type": "slide_text",
                                },
                            )
                        )

                # =============================================
                # Slide Tables
                # =============================================

                if shape.has_table:

                    for row_number, row in enumerate(
                        shape.table.rows,
                        start=1,
                    ):

                        values = [
                            cell.text.strip()
                            for cell in row.cells
                        ]

                        if not any(values):
                            continue

                        documents.append(
                            Document(
                                page_content=" | ".join(values),
                                metadata={
                                    "slide_number": slide_number,
                                    "shape_number": shape_number,
                                    "row_number": row_number,
                                    "column_count": len(values),
                                    "content_type": "table_row",
                                },
                            )
                        )

        return documents

    # ========================================================
    # JSON
    # ========================================================

    @staticmethod
    def _parse_json(
        content: bytes,
    ) -> list[Document]:
        """Extract structured JSON content."""

        data = json.loads(
            content.decode("utf-8-sig")
        )

        text = json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
        )

        return [
            Document(
                page_content=text,
                metadata={
                    "content_type": "json",
                },
            )
        ]


# ============================================================
# Dependency Provider
# ============================================================

def get_document_parser_service() -> DocumentParserService:
    """Provide the configured document parser service."""

    return DocumentParserService()