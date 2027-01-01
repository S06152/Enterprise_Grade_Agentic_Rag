"""
Enterprise Grade Agentic RAG Platform
Phase 3.4 - Multi-format Document Validation

Supported formats:
- PDF
- DOCX
- TXT
- CSV
- XLSX
- PPTX
- JSON
- PNG
- JPG
- JPEG

Responsibilities:
- Validate filenames and extensions
- Validate file size
- Validate declared MIME type
- Validate actual document structure
- Reject corrupted or encrypted documents
- Protect against oversized Office ZIP packages
- Reject macro-enabled Office content
- Validate image dimensions and decoding
- Calculate SHA-256 checksums

This service does not perform:
- Malware scanning
- OCR
- Text extraction
- Database duplicate detection

Framework:
- LangChain for downstream document processing
- LangGraph for later agent orchestration
"""

import csv
import hashlib
import io
import json
import logging
import zipfile

from dataclasses import dataclass
from pathlib import Path

from PIL import Image, UnidentifiedImageError
from docx import Document as WordDocument
from openpyxl import load_workbook
from pptx import Presentation
from pypdf import PdfReader

from src.backend.core.config import get_settings


logger = logging.getLogger(__name__)


# ============================================================
# Exceptions
# ============================================================

class DocumentValidationError(Exception):
    """Raised when document validation fails."""

    def __init__(
        self,
        message: str,
        status_code: int = 400,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code


# ============================================================
# Validation Result
# ============================================================

@dataclass(frozen=True)
class ValidatedDocument:
    """Trusted metadata returned after document validation."""

    filename: str
    content: bytes
    content_type: str
    file_size_bytes: int
    checksum_sha256: str
    extension: str


# ============================================================
# Document Validation Service
# ============================================================

class DocumentValidationService:
    """Validate uploaded documents before Supabase Storage."""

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

    MAX_ZIP_UNCOMPRESSED_BYTES = 200 * 1024 * 1024
    MAX_ZIP_ENTRIES = 10000
    MAX_ZIP_COMPRESSION_RATIO = 100

    MAX_IMAGE_PIXELS = 40_000_000

    MAX_PDF_PAGES = 500

    def __init__(self) -> None:
        self.settings = get_settings()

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
    # Public Validation
    # ========================================================

    def validate(
        self,
        filename: str,
        content: bytes,
        declared_content_type: str | None = None,
    ) -> ValidatedDocument:
        """Validate document content and return trusted metadata."""

        # ====================================================
        # Filename Validation
        # ====================================================

        if (
            not isinstance(filename, str)
            or not filename
            or len(filename) > 255
            or "/" in filename
            or "\\" in filename
            or "\r" in filename
            or "\n" in filename
            or "\x00" in filename
        ):
            raise DocumentValidationError(
                "Invalid filename."
            )

        extension = Path(filename).suffix.lower().lstrip(".")

        if extension not in self.allowed_extensions:
            raise DocumentValidationError(
                "Unsupported document format.",
                status_code=415,
            )

        # ====================================================
        # Content Validation
        # ====================================================

        if not isinstance(content, bytes) or not content:
            raise DocumentValidationError(
                "Empty or invalid document content."
            )

        if len(content) > self.max_file_size_bytes:
            raise DocumentValidationError(
                "File exceeds the maximum upload size.",
                status_code=413,
            )

        expected_mime = self.MIME_TYPES[extension]

        # ====================================================
        # Declared MIME Validation
        # ====================================================

        if declared_content_type:

            declared_mime = (
                declared_content_type
                .split(";", 1)[0]
                .strip()
                .lower()
            )

            allowed_declared = {
                expected_mime,
                "application/octet-stream",
            }

            if extension in {"csv", "json"}:
                allowed_declared.add("text/plain")

            if extension == "csv":
                allowed_declared.add(
                    "application/vnd.ms-excel"
                )

            if extension == "jpg" or extension == "jpeg":
                allowed_declared.add("image/jpg")

            if declared_mime not in allowed_declared:
                raise DocumentValidationError(
                    "Declared MIME type does not match the file.",
                    status_code=415,
                )

        # ====================================================
        # Format-Specific Validators
        # ====================================================

        validators = {
            "pdf": self._validate_pdf,
            "docx": self._validate_docx,
            "txt": self._validate_text,
            "csv": self._validate_csv,
            "xlsx": self._validate_xlsx,
            "pptx": self._validate_pptx,
            "json": self._validate_json,
            "png": self._validate_image,
            "jpg": self._validate_image,
            "jpeg": self._validate_image,
        }

        try:
            validators[extension](content, extension)

        except DocumentValidationError:
            raise

        except Exception as exc:
            logger.warning(
                "Document validation failed. "
                "Extension: %s, Error type: %s",
                extension,
                type(exc).__name__,
            )

            raise DocumentValidationError(
                "Document is corrupted or unreadable.",
                status_code=422,
            ) from exc

        # ====================================================
        # SHA-256
        # ====================================================

        checksum = hashlib.sha256(content).hexdigest()

        return ValidatedDocument(
            filename=filename,
            content=content,
            content_type=expected_mime,
            file_size_bytes=len(content),
            checksum_sha256=checksum,
            extension=extension,
        )

    # ========================================================
    # PDF Validation
    # ========================================================

    def _validate_pdf(
        self,
        content: bytes,
        extension: str,
    ) -> None:
        """Validate PDF signature and basic structure."""

        if not content.startswith(b"%PDF-"):
            raise DocumentValidationError(
                "Invalid PDF signature.",
                status_code=415,
            )

        reader = PdfReader(
            io.BytesIO(content),
            strict=True,
        )

        if reader.is_encrypted:
            raise DocumentValidationError(
                "Encrypted PDFs are not supported.",
                status_code=422,
            )

        page_count = len(reader.pages)

        if page_count == 0:
            raise DocumentValidationError(
                "PDF contains no pages.",
                status_code=422,
            )

        if page_count > self.MAX_PDF_PAGES:
            raise DocumentValidationError(
                "PDF exceeds the maximum supported page count.",
                status_code=413,
            )

        for page in reader.pages:
            _ = page.mediabox

    # ========================================================
    # Office ZIP Validation
    # ========================================================

    def _validate_office_zip(
        self,
        content: bytes,
        extension: str,
    ) -> None:
        """Validate Office package structure and extraction limits."""

        if not zipfile.is_zipfile(io.BytesIO(content)):
            raise DocumentValidationError(
                "Invalid Office document package.",
                status_code=415,
            )

        required_parts = {
            "docx": "word/document.xml",
            "xlsx": "xl/workbook.xml",
            "pptx": "ppt/presentation.xml",
        }

        with zipfile.ZipFile(io.BytesIO(content)) as archive:

            entries = archive.infolist()

            if len(entries) > self.MAX_ZIP_ENTRIES:
                raise DocumentValidationError(
                    "Office document contains too many entries.",
                    status_code=422,
                )

            names = {
                entry.filename
                for entry in entries
            }

            if "[Content_Types].xml" not in names:
                raise DocumentValidationError(
       "Office document package metadata is missing.",
                    status_code=422,
                )

            if required_parts[extension] not in names:
                raise DocumentValidationError(
                    "Office document structure does not match its format.",
                    status_code=415,
                )

            total_uncompressed = 0

            for entry in entries:

                total_uncompressed += entry.file_size

                if (
                    total_uncompressed
                    > self.MAX_ZIP_UNCOMPRESSED_BYTES
                ):
                    raise DocumentValidationError(
                        "Office document exceeds safe extraction limits.",
                        status_code=422,
                    )

                if entry.file_size > 0:

                    if entry.compress_size == 0:
                        raise DocumentValidationError(
                            "Invalid Office ZIP compression metadata.",
                            status_code=422,
                        )

                    ratio = (
                        entry.file_size / entry.compress_size
                    )

                    if ratio > self.MAX_ZIP_COMPRESSION_RATIO:
                        raise DocumentValidationError(
                            "Office document compression ratio "
                            "exceeds the allowed limit.",
                            status_code=422,
                        )

                lower_name = entry.filename.lower()

                if (
                    "vbaproject.bin" in lower_name
                    or "macros/" in lower_name
                    or "activex/" in lower_name
                ):
                    raise DocumentValidationError(
                        "Active or macro-enabled Office content "
                        "is not supported.",
                        status_code=415,
                    )

            if archive.testzip() is not None:
                raise DocumentValidationError(
                    "Office document contains corrupted entries.",
                    status_code=422,
                )

    # ========================================================
    # DOCX Validation
    # ========================================================

    def _validate_docx(
        self,
        content: bytes,
        extension: str,
    ) -> None:
        """Validate DOCX package and document structure."""

        self._validate_office_zip(
            content,
            extension,
        )

        WordDocument(
            io.BytesIO(content)
        )

    # ========================================================
    # XLSX Validation
    # ========================================================

    def _validate_xlsx(
        self,
        content: bytes,
        extension: str,
    ) -> None:
        """Validate XLSX workbook structure."""

        self._validate_office_zip(
            content,
            extension,
        )

        workbook = load_workbook(
            io.BytesIO(content),
            read_only=True,
            data_only=True,
            keep_links=False,
        )

        try:
            if not workbook.sheetnames:
                raise DocumentValidationError(
                    "Excel workbook contains no worksheets.",
                    status_code=422,
                )

        finally:
            workbook.close()

    # ========================================================
    # PPTX Validation
    # ========================================================

    def _validate_pptx(
        self,
        content: bytes,
        extension: str,
    ) -> None:
        """Validate PowerPoint presentation structure."""

        self._validate_office_zip(
            content,
            extension,
        )

        presentation = Presentation(
            io.BytesIO(content)
        )

        if len(presentation.slides) == 0:
            raise DocumentValidationError(
                "PowerPoint presentation contains no slides.",
                status_code=422,
            )

    # ========================================================
    # TXT Validation
    # ========================================================

    @staticmethod
    def _validate_text(
        content: bytes,
        extension: str,
    ) -> None:
        """Validate UTF-8 text content."""

        text = content.decode("utf-8-sig")

        if not text.strip():
            raise DocumentValidationError(
                "Text document contains no content.",
                status_code=422,
            )

        if "\x00" in text:
            raise DocumentValidationError(
                "Text document contains invalid binary content.",
                status_code=415,
            )

    # ========================================================
    # CSV Validation
    # ========================================================

    @staticmethod
    def _validate_csv(
        content: bytes,
        extension: str,
    ) -> None:
        """Validate CSV encoding and readable rows."""

        text = content.decode("utf-8-sig")

        if "\x00" in text:
            raise DocumentValidationError(
                "CSV contains invalid binary content.",
                status_code=415,
            )

        reader = csv.reader(
            io.StringIO(text),
            strict=True,
        )

        has_content = False

        for row in reader:
            if any(cell.strip() for cell in row):
                has_content = True

        if not has_content:
            raise DocumentValidationError(
                "CSV document contains no readable rows.",
                status_code=422,
            )

    # ========================================================
    # JSON Validation
    # ========================================================

    @staticmethod
    def _validate_json(
        content: bytes,
        extension: str,
    ) -> None:
        """Validate JSON syntax and UTF-8 encoding."""

        try:
            json.loads(
                content.decode("utf-8-sig")
            )

        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise DocumentValidationError(
                "Invalid JSON document.",
                status_code=422,
            ) from exc

    # ========================================================
    # Image Validation
    # ========================================================

    def _validate_image(
        self,
        content: bytes,
        extension: str,
    ) -> None:
        """Validate PNG/JPEG structure, dimensions and decoding."""

        expected_format = (
            "PNG" if extension == "png" else "JPEG"
        )

        try:
            with Image.open(io.BytesIO(content)) as image:

                if image.format != expected_format:
                    raise DocumentValidationError(
                        "Image format does not match its extension.",
                        status_code=415,
                    )

                pixel_count = image.width * image.height

                if pixel_count > self.MAX_IMAGE_PIXELS:
                    raise DocumentValidationError(
                        "Image exceeds the maximum pixel limit.",
                        status_code=413,
                    )

                image.verify()

            # Reopen and fully decode to detect truncated data.

            with Image.open(io.BytesIO(content)) as image:
                image.load()

        except DocumentValidationError:
            raise

        except UnidentifiedImageError as exc:
            raise DocumentValidationError(
                "Invalid image content.",
                status_code=415,
            ) from exc


# ============================================================
# Dependency Provider
# ============================================================

def get_document_validation_service() -> DocumentValidationService:
    """Provide the configured document validation service."""

    return DocumentValidationService()