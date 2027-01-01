"""
Streamlit Document Upload Page.

Enterprise Grade Agentic RAG Platform
Phase 3 - Document Ingestion

Supports:
- Admin and Employee uploads
- Multiple PDF selection
- 50 MB maximum per file
- JWT-authenticated FastAPI requests
- Individual upload results
- Document ownership through FastAPI
- Error handling

Important:
- Backend remains responsible for RBAC.
- Supabase credentials are never exposed here.
- Only PDF uploads are currently supported.
"""

import logging

import requests
import streamlit as st


logger = logging.getLogger(__name__)

MAX_FILE_SIZE_MB = 50
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

UPLOAD_TIMEOUT_SECONDS = 180


def _upload_one_document(
    backend_url: str,
    access_token: str,
    uploaded_file,
) -> dict:
    """Upload one PDF through the authenticated FastAPI endpoint."""

    filename = uploaded_file.name

    if not filename.lower().endswith(".pdf"):
        return {
            "success": False,
            "filename": filename,
            "message": "Only PDF files are currently supported.",
        }

    if uploaded_file.size == 0:
        return {
            "success": False,
            "filename": filename,
            "message": "Empty files are not allowed.",
        }

    if uploaded_file.size > MAX_FILE_SIZE_BYTES:
        return {
            "success": False,
            "filename": filename,
            "message": "File exceeds the 50 MB limit.",
        }

    try:
        uploaded_file.seek(0)

        response = requests.post(
            f"{backend_url.rstrip('/')}/api/v1/documents/upload",
            headers={
                "Authorization": f"Bearer {access_token}",
            },
            files={
                "file": (
                    filename,
                    uploaded_file,
                    "application/pdf",
                ),
            },
            timeout=UPLOAD_TIMEOUT_SECONDS,
        )

    except requests.exceptions.Timeout:
        return {
            "success": False,
            "filename": filename,
            "message": "Upload timed out. Please check document status before retrying.",
        }

    except requests.exceptions.RequestException:
        logger.exception("Document upload request failed.")

        return {
            "success": False,
            "filename": filename,
            "message": "Unable to connect to the document upload service.",
        }

    if response.status_code == 401:
        return {
            "success": False,
            "filename": filename,
            "message": "Your session has expired. Please log in again.",
        }

    if response.status_code == 403:
        return {
            "success": False,
            "filename": filename,
            "message": "You do not have permission to upload documents.",
        }

    if response.status_code == 413:
        return {
            "success": False,
            "filename": filename,
            "message": "File exceeds the allowed upload size.",
        }

    if response.status_code == 415:
        return {
            "success": False,
            "filename": filename,
            "message": "The server rejected the PDF format.",
        }

    if response.status_code != 201:
        return {
            "success": False,
            "filename": filename,
            "message": (
                f"Upload failed. Server returned HTTP "
                f"{response.status_code}."
            ),
        }

    try:
        data = response.json()

    except ValueError:
        return {
            "success": False,
            "filename": filename,
            "message": "The server returned an invalid response.",
        }

    if not isinstance(data, dict) or not data.get("document_id"):
        return {
            "success": False,
            "filename": filename,
            "message": "The upload response is missing the document ID.",
        }

    return {
        "success": True,
        "filename": filename,
        "document_id": data["document_id"],
        "version_number": data.get("version_number", 1),
        "file_size_bytes": data.get(
            "file_size_bytes",
            uploaded_file.size,
        ),
        "processing_status": data.get(
            "processing_status",
            "uploaded",
        ),
        "message": data.get(
            "message",
            "Document uploaded successfully.",
        ),
    }


def show_document_upload(
    backend_url: str,
    access_token: str,
    current_user: dict,
) -> None:
    """Render the document upload page for Admin and Employee."""

    role = current_user.get("role")

    if role not in ("Admin", "Employee"):
        st.error("Invalid account role.")
        st.stop()

    st.subheader("📤 Upload Documents")

    st.caption(
        "Upload PDF documents securely to your private document storage."
    )

    with st.container(border=True):

        st.markdown("#### Select documents")

        uploaded_files = st.file_uploader(
            "Choose PDF files",
            type=["pdf"],
            accept_multiple_files=True,
            key="phase3_document_uploader",
            help="Maximum 50 MB per file.",
        )

        st.info(
            "Supported format: PDF | Maximum size: 50 MB per file"
        )

        if uploaded_files:

            st.markdown("#### Selected files")

            for uploaded_file in uploaded_files:

                size_mb = uploaded_file.size / (1024 * 1024)

                st.write(
                    f"📄 {uploaded_file.name} "
                    f"({size_mb:.2f} MB)"
                )

        upload_clicked = st.button(
            "📤 Upload Documents",
            type="primary",
            use_container_width=True,
            disabled=not bool(uploaded_files),
            key="phase3_upload_button",
        )

    if not upload_clicked:
        return

    results = []

    progress = st.progress(0)

    total_files = len(uploaded_files)

    with st.spinner("Uploading documents..."):

        for index, uploaded_file in enumerate(uploaded_files):

            result = _upload_one_document(
                backend_url=backend_url,
                access_token=access_token,
                uploaded_file=uploaded_file,
            )

            results.append(result)

            progress.progress(
                (index + 1) / total_files
            )

    st.markdown("### Upload Results")

    success_count = sum(
        1 for result in results if result["success"]
    )

    failure_count = total_files - success_count

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Successful",
            success_count,
        )

    with col2:
        st.metric(
            "Failed",
            failure_count,
        )

    for result in results:

        if result["success"]:

            st.success(
                f"✅ {result['filename']} uploaded successfully."
            )

            st.write(
                "**Document ID:**",
                result["document_id"],
            )

            st.write(
                "**Version:**",
                result["version_number"],
            )

            st.write(
                "**Processing status:**",
                result["processing_status"],
            )

        else:

            st.error(
                f"❌ {result['filename']}: "
                f"{result['message']}"
            )

    st.caption(
        "An uploaded status confirms that the original file "
        "was stored. Parsing, chunking and indexing are "
        "separate processing stages."
    )