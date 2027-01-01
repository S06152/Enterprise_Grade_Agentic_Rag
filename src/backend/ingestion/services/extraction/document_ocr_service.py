"""
Enterprise Grade Agentic RAG Platform
Phase 3.6 - Document OCR Service

Capabilities:
- PNG/JPG/JPEG OCR
- Scanned PDF OCR
- DOCX embedded-image OCR
- XLSX embedded-image OCR
- PPTX embedded-image OCR

Output:
- LangChain Document objects
- Source and image-location metadata

OCR engine:
- Tesseract through pytesseract

PDF rendering:
- PyMuPDF

AI orchestration:
- LangChain and LangGraph only

This service does not:
- Authenticate users
- Grant document permissions
- Modify Supabase Storage
- Modify Neon PostgreSQL
- Generate embeddings
- Write to ChromaDB
"""

import io
import logging
import zipfile

from pathlib import Path

import fitz
import pytesseract

from langchain_core.documents import Document
from PIL import (
    Image,
    UnidentifiedImageError,
)


logger = logging.getLogger(__name__)


# ============================================================
# Exceptions
# ============================================================

class DocumentOCRError(Exception):
    """Raised when OCR processing fails."""


class OCRUnavailableError(DocumentOCRError):
    """Raised when the OCR engine is unavailable."""


# ============================================================
# OCR Service
# ============================================================

class DocumentOCRService:
    """Extract OCR text from supported image-based content."""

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

    MAX_IMAGE_PIXELS = 40_000_000

    MAX_IMAGE_BYTES = 50 * 1024 * 1024

    MAX_PDF_PAGES = 500

    PDF_RENDER_SCALE = 2.0

    MAX_OFFICE_IMAGES = 200

    MAX_OFFICE_IMAGE_BYTES = 50 * 1024 * 1024

    MAX_OFFICE_ZIP_ENTRIES = 10000

    MAX_OFFICE_UNCOMPRESSED_BYTES = 200 * 1024 * 1024

    MAX_ZIP_COMPRESSION_RATIO = 100

    OCR_TIMEOUT_SECONDS = 30

    # ========================================================
    # Validate Image Content
    # ========================================================

    def _validate_image_bytes(
        self,
        content: bytes,
    ) -> None:
        """Validate image size and dimensions before OCR."""

        if not isinstance(content, bytes) or not content:
            raise DocumentOCRError(
                "Image content must be non-empty bytes."
            )

        if len(content) > self.MAX_IMAGE_BYTES:
            raise DocumentOCRError(
                "Image exceeds the OCR byte limit."
            )

        try:
            with Image.open(io.BytesIO(content)) as image:

                if image.width <= 0 or image.height <= 0:
                    raise DocumentOCRError(
                        "Invalid image dimensions."
                    )

                pixel_count = image.width * image.height

                if pixel_count > self.MAX_IMAGE_PIXELS:
                    raise DocumentOCRError(
                        "Image exceeds the OCR pixel limit."
                    )

                image.verify()

        except DocumentOCRError:
            raise

        except UnidentifiedImageError as exc:
            raise DocumentOCRError(
                "Invalid image content."
            ) from exc

        except Exception as exc:
            raise DocumentOCRError(
                "Unable to validate image content."
            ) from exc

    # ========================================================
    # OCR Single Image
    # ========================================================

    def _ocr_image_bytes(
        self,
        content: bytes,
    ) -> str:
        """Extract OCR text from one image."""

        self._validate_image_bytes(content)

        try:
            with Image.open(io.BytesIO(content)) as image:

                image.load()

                rgb_image = image.convert("RGB")

                try:
                    text = pytesseract.image_to_string(
                        rgb_image,
                        lang="eng",
                        config="--psm 3",
                        timeout=self.OCR_TIMEOUT_SECONDS,
                    )

                finally:
                    rgb_image.close()

                return text.strip()

        except pytesseract.TesseractNotFoundError as exc:
            raise OCRUnavailableError(
                "Tesseract OCR executable is unavailable."
            ) from exc

        except pytesseract.TesseractError as exc:
            logger.warning(
                "Tesseract OCR execution failed."
            )

            raise DocumentOCRError(
                "Tesseract OCR processing failed."
            ) from exc

        except RuntimeError as exc:
            raise DocumentOCRError(
                "OCR processing timed out or failed."
            ) from exc

        except DocumentOCRError:
            raise

        except Exception as exc:
            logger.exception(
                "Unexpected image OCR failure."
            )

            raise DocumentOCRError(
                "Unable to process image OCR."
            ) from exc

    # ========================================================
    # Direct PNG/JPG/JPEG OCR
    # ========================================================

    def extract_image_text(
        self,
        *,
        filename: str,
        content: bytes,
        document_id: str | None = None,
        version_number: int | None = None,
        owner_user_id: str | None = None,
        tenant_id: str | None = None,
    ) -> list[Document]:
        """Extract OCR text from a direct image upload."""

        if not isinstance(filename, str) or not filename:
            raise DocumentOCRError(
                "A valid filename is required."
            )

        extension = (
            Path(filename).suffix.lower().lstrip(".")
        )

        if extension not in self.IMAGE_EXTENSIONS:
            raise DocumentOCRError(
                "Unsupported image OCR format."
            )

        text = self._ocr_image_bytes(content)

        # A valid image may contain no readable text.
        # Return an empty result instead of reporting corruption.

        if not text:
            return []

        metadata = {
            "source": filename,
            "file_type": extension,
            "content_type": "ocr_text",
            "ocr_engine": "tesseract",
            "ocr_language": "eng",
        }

        if document_id is not None:
            metadata["document_id"] = str(document_id)

        if version_number is not None:
            metadata["version_number"] = version_number

        if owner_user_id is not None:
            metadata["owner_user_id"] = str(owner_user_id)

        if tenant_id is not None:
            metadata["tenant_id"] = str(tenant_id)

        return [
            Document(
                page_content=text,
                metadata=metadata,
            )
        ]

    # ========================================================
    # Scanned PDF OCR
    # ========================================================

    def extract_scanned_pdf_text(
        self,
        *,
        filename: str,
        content: bytes,
    ) -> list[Document]:
        """OCR PDF pages without native extractable text."""

        if not isinstance(filename, str) or not filename:
            raise DocumentOCRError(
                "A valid PDF filename is required."
            )

        if not isinstance(content, bytes) or not content:
            raise DocumentOCRError(
                "PDF content must be non-empty bytes."
            )

        documents: list[Document] = []

        try:
            with fitz.open(
                stream=content,
                filetype="pdf",
            ) as pdf:

                if pdf.needs_pass:
                    raise DocumentOCRError(
                        "Encrypted PDFs are not supported."
                    )

                if pdf.page_count > self.MAX_PDF_PAGES:
                    raise DocumentOCRError(
                        "PDF exceeds the OCR page limit."
                    )

                for page_index in range(pdf.page_count):

                    page = pdf.load_page(page_index)

                    existing_text = (
                        page.get_text("text").strip()
                    )

                    # Native text is handled by the parser.
                    if existing_text:
                        continue

                    estimated_width = (
                        page.rect.width
                        * self.PDF_RENDER_SCALE
                    )

                    estimated_height = (
                        page.rect.height
                        * self.PDF_RENDER_SCALE
                    )

                    if (
                        estimated_width <= 0
                        or estimated_height <= 0
                    ):
                        raise DocumentOCRError(
                            "Invalid PDF page dimensions."
                        )

                    if (
                        estimated_width * estimated_height
                        > self.MAX_IMAGE_PIXELS
                    ):
                        raise DocumentOCRError(
                            "Rendered PDF page exceeds "
                            "the OCR pixel limit."
                        )

                    pixmap = page.get_pixmap(
                        matrix=fitz.Matrix(
                            self.PDF_RENDER_SCALE,
                            self.PDF_RENDER_SCALE,
                        ),
                        alpha=False,
                    )

                    if (
                        pixmap.width * pixmap.height
                        > self.MAX_IMAGE_PIXELS
                    ):
                        raise DocumentOCRError(
                            "Rendered PDF image exceeds "
                            "the OCR pixel limit."
                        )

                    image_bytes = pixmap.tobytes("png")

                    del pixmap

                    text = self._ocr_image_bytes(
                        image_bytes
                    )

                    if not text:
                        continue

                    documents.append(
                        Document(
                            page_content=text,
                            metadata={
                                "source": filename,
                                "file_type": "pdf",
                                "page_number": page_index + 1,
                                "content_type": "ocr_text",
                                "ocr_engine": "tesseract",
                                "ocr_language": "eng",
                            },
                        )
                    )

        except DocumentOCRError:
            raise

        except Exception as exc:
            logger.exception(
                "Scanned PDF OCR failed."
            )

            raise DocumentOCRError(
                "Unable to perform scanned PDF OCR."
            ) from exc

        return documents

    # ========================================================
    # Office ZIP Validation
    # ========================================================

    def _validate_office_archive(
        self,
        archive: zipfile.ZipFile,
    ) -> None:
        """Validate Office archive limits before reading images."""

        entries = archive.infolist()

        if len(entries) > self.MAX_OFFICE_ZIP_ENTRIES:
            raise DocumentOCRError(
                "Office document contains too many ZIP entries."
            )

        total_uncompressed = 0

        for entry in entries:

            total_uncompressed += entry.file_size

            if (
                total_uncompressed
                > self.MAX_OFFICE_UNCOMPRESSED_BYTES
            ):
                raise DocumentOCRError(
                    "Office document exceeds safe extraction limits."
                )

            if entry.file_size > 0:

                if entry.compress_size <= 0:
                    raise DocumentOCRError(
                        "Invalid Office ZIP compression metadata."
                    )

                ratio = (
                    entry.file_size / entry.compress_size
                )

                if ratio > self.MAX_ZIP_COMPRESSION_RATIO:
                    raise DocumentOCRError(
                        "Office ZIP compression ratio "
                        "exceeds the allowed limit."
                    )

    # ========================================================
    # Office Embedded Image OCR
    # ========================================================

    def extract_office_image_text(
        self,
        *,
        filename: str,
        content: bytes,
    ) -> list[Document]:
        """OCR supported images embedded in Office documents."""

        if not isinstance(filename, str) or not filename:
            raise DocumentOCRError(
                "A valid Office filename is required."
            )

        if not isinstance(content, bytes) or not content:
            raise DocumentOCRError(
                "Office document content must be non-empty bytes."
            )

        extension = (
            Path(filename).suffix.lower().lstrip(".")
        )

        if extension not in self.OFFICE_EXTENSIONS:
            raise DocumentOCRError(
                "Unsupported Office image extraction format."
            )

        media_prefix = {
            "docx": "word/media/",
            "xlsx": "xl/media/",
            "pptx": "ppt/media/",
        }[extension]

        documents: list[Document] = []

        try:
            with zipfile.ZipFile(
                io.BytesIO(content)
            ) as archive:

                self._validate_office_archive(archive)

                image_count = 0
                total_image_bytes = 0

                for item in archive.infolist():

                    if item.is_dir():
                        continue

                    if not item.filename.startswith(
                        media_prefix
                    ):
                        continue

                    image_extension = (
                        Path(item.filename)
                        .suffix.lower().lstrip(".")
                    )

                    if image_extension not in self.IMAGE_EXTENSIONS:
                        continue

                    image_count += 1

                    if image_count > self.MAX_OFFICE_IMAGES:
                        raise DocumentOCRError(
                            "Office document contains too many images."
                        )

                    total_image_bytes += item.file_size

                    if (
                        total_image_bytes
                        > self.MAX_OFFICE_IMAGE_BYTES
                    ):
                        raise DocumentOCRError(
                            "Embedded images exceed the OCR size limit."
                        )

                    if item.file_size > self.MAX_IMAGE_BYTES:
                        raise DocumentOCRError(
                            "Embedded image exceeds the byte limit."
                        )

                    image_bytes = archive.read(
                        item.filename
                    )

                    text = self._ocr_image_bytes(
                        image_bytes
                    )

                    if not text:
                        continue

                    documents.append(
                        Document(
                            page_content=text,
                            metadata={
                                "source": filename,
                                "file_type": extension,
                                "embedded_image": item.filename,
                                "content_type": "embedded_image_ocr",
                                "ocr_engine": "tesseract",
                                "ocr_language": "eng",
                            },
                        )
                    )

        except DocumentOCRError:
            raise

        except Exception as exc:
            logger.exception(
                "Office embedded-image OCR failed."
            )

            raise DocumentOCRError(
                "Unable to extract embedded-image text."
            ) from exc

        return documents


# ============================================================
# Dependency Provider
# ============================================================

def get_document_ocr_service() -> DocumentOCRService:
    """Provide the configured OCR service."""

    return DocumentOCRService()