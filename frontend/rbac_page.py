"""
Enterprise Grade Agentic RAG Platform
Phase 3.9 - Document Management Frontend

Features:
- List authorized documents
- Search documents by filename
- Replace documents in supported formats
- Download authorized documents
- Delete documents and all registered versions
- Display document processing status
- Retry failed ingestion
- Display ingestion retry information
- Display processing errors
- Preserve operation confirmation messages
- JWT authentication
- Backend-enforced RBAC

Storage:
- Original documents: Supabase Storage
- Metadata and ingestion status: Neon PostgreSQL

Important:
- FastAPI enforces permissions and ownership.
- Uploaded does not mean processed.
- ChromaDB indexing belongs to Phase 4.
"""

# ============================================================
# Standard Library
# ============================================================

import hashlib
import logging


# ============================================================
# Third-Party Imports
# ============================================================

import requests
import streamlit as st


# ============================================================
# Configuration
# ============================================================

logger = logging.getLogger(__name__)

REQUEST_TIMEOUT = 90
FILE_TIMEOUT = 180

MAX_FILE_SIZE_MB = 50
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

SUCCESS_MESSAGE_KEY = "document_operation_success"

SUPPORTED_EXTENSIONS = [
    "pdf",
    "docx",
    "txt",
    "csv",
    "xlsx",
    "pptx",
    "json",
    "png",
    "jpg",
    "jpeg",
]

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

STATUS_LABELS = {
    "uploaded": "Uploaded, awaiting processing",
    "pending": "Waiting for processing",
    "validating": "Validating document",
    "parsing": "Parsing document",
    "extracting": "Extracting document content",
    "chunking": "Generating document chunks",
    "processed": "Processing completed",
    "pending_retry": "Waiting for retry",
    "failed": "Processing failed",
}

ACTIVE_STATUSES = {
    "pending",
    "validating",
    "parsing",
    "extracting",
    "chunking",
    "pending_retry",
}


# ============================================================
# Authentication Headers
# ============================================================

def auth_headers(access_token: str) -> dict:
    """Build authenticated FastAPI request headers."""

    return {
        "Authorization": f"Bearer {access_token}",
    }


# ============================================================
# Session Isolation
# ============================================================

def ensure_document_session(
    backend_url: str,
    access_token: str,
) -> None:
    """
    Isolate cached document data between authenticated sessions.

    A token fingerprint is used only for detecting changes.
    The access token itself is not stored in this marker.
    """

    fingerprint = hashlib.sha256(
        (
            backend_url.rstrip("/")
            + ":"
            + access_token
        ).encode("utf-8")
    ).hexdigest()

    marker_key = "_document_session_fingerprint"

    previous = st.session_state.get(marker_key)

    if previous == fingerprint:
        return

    for key in list(st.session_state.keys()):
        if (
            key.startswith("document_download_")
            or key.startswith("document_status_")
            or key.startswith("document_confirm_delete_")
        ):
            st.session_state.pop(key, None)

    st.session_state.pop(
        SUCCESS_MESSAGE_KEY,
        None,
    )

    st.session_state[marker_key] = fingerprint


# ============================================================
# API Request Helper
# ============================================================

def api_request(
    method: str,
    url: str,
    access_token: str,
    **kwargs,
):
    """Send an authenticated request to FastAPI."""

    timeout = kwargs.pop(
        "timeout",
        REQUEST_TIMEOUT,
    )

    try:
        return requests.request(
            method=method,
            url=url,
            headers=auth_headers(access_token),
            timeout=timeout,
            **kwargs,
        )

    except requests.exceptions.Timeout:
        logger.warning(
            "Document API request timed out."
        )

        st.error(
            "The request timed out. "
            "Please refresh the document list before retrying."
        )

        return None

    except requests.exceptions.RequestException:
        logger.exception(
            "Document API request failed."
        )

        st.error(
            "Unable to connect to the document service."
        )

        return None


# ============================================================
# API Error Detail
# ============================================================

def get_api_error_detail(response) -> str:
    """Extract a backend validation message."""

    try:
        payload = response.json()

        if isinstance(payload, dict):
            detail = payload.get("detail")

            if isinstance(detail, str):
                return detail

    except ValueError:
        pass

    return f"HTTP {response.status_code}."


# ============================================================
# Document Listing and Search
# ============================================================

def get_documents(
    backend_url: str,
    access_token: str,
    search_text: str,
):
    """Retrieve authorized documents or search by filename."""

    base_url = backend_url.rstrip("/")

    search_text = search_text.strip()

    if search_text:

        response = api_request(
            method="GET",
            url=f"{base_url}/api/v1/documents/search",
            access_token=access_token,
            params={
                "q": search_text,
            },
        )

    else:

        response = api_request(
            method="GET",
            url=f"{base_url}/api/v1/documents",
            access_token=access_token,
        )

    if response is None:
        return None

    if response.status_code == 401:
        st.warning(
            "Your session has expired. Please log in again."
        )
        return None

    if response.status_code == 403:
        st.error(
            "You do not have permission to access these documents."
        )
        return None

    if response.status_code != 200:
        st.error(
            "Unable to retrieve documents. "
            f"HTTP {response.status_code}."
        )
        return None

    try:
        documents = response.json()

    except ValueError:
        st.error(
            "The document service returned invalid JSON."
        )
        return None

    if not isinstance(documents, list):
        st.error(
            "The document service returned an unexpected response."
        )
        return None

    return documents


# ============================================================
# Document Processing Status API
# ============================================================

def get_document_processing_status(
    backend_url: str,
    access_token: str,
    document_id: str,
):
    """Retrieve authorized document processing status."""

    response = api_request(
        method="GET",
        url=(
            f"{backend_url.rstrip('/')}"
            f"/api/v1/documents/{document_id}/processing-status"
        ),
        access_token=access_token,
    )

    if response is None:
        return None

    if response.status_code == 401:
        st.warning(
            "Your session has expired. Please log in again."
        )
        return None

    if response.status_code in (403, 404):
        st.warning(
            "Processing status is unavailable for this document."
        )
        return None

    if response.status_code != 200:
        st.warning(
            "Unable to retrieve processing status. "
            f"HTTP {response.status_code}."
        )
        return None

    try:
        result = response.json()

    except ValueError:
        st.warning(
            "The processing service returned invalid JSON."
        )
        return None

    if not isinstance(result, dict):
        st.warning(
            "Unexpected processing-status response."
        )
        return None

    return result


# ============================================================
# Retry Failed Ingestion
# ============================================================

def retry_document_ingestion(
    backend_url: str,
    access_token: str,
    document_id: str,
):
    """
    Request ingestion retry through FastAPI.

    FastAPI performs:
    - Authorization
    - Failed-job eligibility checks
    - Retry-limit enforcement
    - Database updates
    - Background task scheduling
    """

    response = api_request(
        method="POST",
        url=(
            f"{backend_url.rstrip('/')}"
            f"/api/v1/documents/{document_id}/retry-ingestion"
        ),
        access_token=access_token,
    )

    if response is None:
        return None

    if response.status_code == 401:
        st.warning(
            "Your session has expired. Please log in again."
        )
        return None

    if response.status_code in (403, 404):
        st.error(
            "Document not found or ingestion retry permission denied."
        )
        return None

    if response.status_code == 409:
        st.error(
            get_api_error_detail(response)
        )
        return None

    if response.status_code != 202:
        st.error(
            "Unable to schedule ingestion retry. "
            f"HTTP {response.status_code}."
        )
        return None

    try:
        result = response.json()

    except ValueError:
        st.error(
            "The backend returned an invalid retry response."
        )
        return None

    if not isinstance(result, dict):
        st.error(
            "Unexpected ingestion retry response."
        )
        return None

    if not result.get("ingestion_job_id"):
        st.error(
            "Retry response does not contain an ingestion job ID."
        )
        return None

    return result


# ============================================================
# Processing Status Display
# ============================================================

def display_processing_status(
    processing_data: dict,
) -> None:
    """Display compact ingestion information."""

    processing_status = str(
        processing_data.get(
            "processing_status",
            "unknown",
        )
    ).lower()

    version_number = processing_data.get(
        "version_number",
        "Unknown",
    )

    chunk_count = processing_data.get(
        "chunk_count",
        0,
    )

    retry_count = processing_data.get(
        "retry_count",
        0,
    )

    max_retries = processing_data.get(
        "max_retries",
        0,
    )

    error_message = processing_data.get(
        "error_message"
    )

    label = STATUS_LABELS.get(
        processing_status,
        "Processing status unavailable",
    )

    st.caption(
        f"Version: {version_number} | "
        f"Processing: {label}"
    )

    if processing_status == "processed":

        st.success(
            "Document processed successfully. "
            f"Chunks generated: {chunk_count}"
        )

    elif processing_status == "failed":

        st.error(
            "Document processing failed."
        )

        if error_message:
            st.caption(
                f"Error: {error_message}"
            )

        st.caption(
            f"Retry attempts: {retry_count}/{max_retries}"
        )

    elif processing_status == "pending_retry":

        st.warning(
            "Processing retry pending. "
            f"Attempts: {retry_count}/{max_retries}"
        )

    elif processing_status in ACTIVE_STATUSES:

        st.info(
            "Document processing is in progress."
        )

    elif processing_status == "uploaded":

        st.info(
            "The document has been uploaded. "
            "Processing has not completed yet."
        )


# ============================================================
# Prepare Document Download
# ============================================================

def prepare_download(
    backend_url: str,
    access_token: str,
    document_id: str,
):
    """Retrieve an authorized document through FastAPI."""

    response = api_request(
        method="GET",
        url=(
            f"{backend_url.rstrip('/')}"
            f"/api/v1/documents/{document_id}/download"
        ),
        access_token=access_token,
        timeout=FILE_TIMEOUT,
    )

    if response is None:
        return None

    if response.status_code == 401:
        st.warning(
            "Your session has expired. Please log in again."
        )
        return None

    if response.status_code in (403, 404):
        st.error(
            "Document not found or download permission denied."
        )
        return None

    if response.status_code == 409:
        st.error(
            "Document integrity or version verification failed."
        )
        return None

    if response.status_code != 200:
        st.error(
            "Document download failed. "
            f"HTTP {response.status_code}."
        )
        return None

    if not response.content:
        st.error(
            "The downloaded document is empty."
        )
        return None

    return response.content


# ============================================================
# Validate Replacement File
# ============================================================

def validate_replacement_file(
    uploaded_file,
) -> bool:
    """Perform basic frontend validation before upload."""

    if uploaded_file is None:
        st.error(
            "Please select a replacement document."
        )
        return False

    if uploaded_file.size == 0:
        st.error(
            "Empty files are not allowed."
        )
        return False

    if uploaded_file.size > MAX_FILE_SIZE_BYTES:
        st.error(
            "The replacement file exceeds the 50 MB limit."
        )
        return False

    filename = uploaded_file.name

    if "." not in filename:
        st.error(
            "The replacement file must have an extension."
        )
        return False

    extension = filename.rsplit(".", 1)[-1].lower()

    if extension not in SUPPORTED_EXTENSIONS:
        st.error(
            "Unsupported document format."
        )
        return False

    return True


# ============================================================
# Replace Document
# ============================================================

def replace_pdf(
    backend_url: str,
    access_token: str,
    document_id: str,
    uploaded_file,
):
    """
    Replace an authorized document.

    Function name retained for backward compatibility.
    Supports all configured document formats.
    """

    if not validate_replacement_file(uploaded_file):
        return None

    extension = uploaded_file.name.rsplit(
        ".",
        1,
    )[-1].lower()

    content_type = MIME_TYPES.get(
        extension,
        "application/octet-stream",
    )

    uploaded_file.seek(0)

    response = api_request(
        method="PUT",
        url=(
            f"{backend_url.rstrip('/')}"
            f"/api/v1/documents/{document_id}/replace"
        ),
        access_token=access_token,
        files={
            "file": (
                uploaded_file.name,
                uploaded_file,
                content_type,
            ),
        },
        timeout=FILE_TIMEOUT,
    )

    if response is None:
        return None

    if response.status_code == 401:
        st.warning(
            "Your session has expired. Please log in again."
        )
        return None

    if response.status_code in (403, 404):
        st.error(
            "Document not found or replacement permission denied."
        )
        return None

    if response.status_code in (400, 409, 413, 415, 422):
        st.error(
            get_api_error_detail(response)
        )
        return None

    if response.status_code != 200:
        st.error(
            "Document replacement failed. "
            f"HTTP {response.status_code}."
        )
        return None

    try:
        result = response.json()

    except ValueError:
        st.error(
            "The backend returned an invalid replacement response."
        )
        return None

    if not isinstance(result, dict):
        st.error(
            "Unexpected replacement response."
        )
        return None

    if not result.get("document_id"):
        st.error(
            "Replacement response does not contain a document ID."
        )
        return None

    return result


# ============================================================
# Delete Document
# ============================================================

def delete_document(
    backend_url: str,
    access_token: str,
    document_id: str,
) -> bool:
    """Delete an authorized document and its registered versions."""

    response = api_request(
        method="DELETE",
        url=(
            f"{backend_url.rstrip('/')}"
            f"/api/v1/documents/{document_id}"
        ),
        access_token=access_token,
    )

    if response is None:
        return False

    if response.status_code == 401:
        st.warning(
            "Your session has expired. Please log in again."
        )
        return False

    if response.status_code in (403, 404):
        st.error(
            "Document not found or deletion permission denied."
        )
        return False

    if response.status_code == 409:
        st.error(
            get_api_error_detail(response)
        )
        return False

    if response.status_code != 204:
        st.error(
            "Document deletion failed. "
            f"HTTP {response.status_code}."
        )
        return False

    return True


# ============================================================
# Success Message Helper
# ============================================================

def show_operation_success() -> None:
    """Display an operation message after Streamlit rerun."""

    message = st.session_state.pop(
        SUCCESS_MESSAGE_KEY,
        None,
    )

    if message:
        st.success(message)


# ============================================================
# Main Document Management Page
# ============================================================

def show_authorized_documents(
    backend_url: str,
    access_token: str,
) -> None:
    """Display authorized documents and document actions."""

    ensure_document_session(
        backend_url=backend_url,
        access_token=access_token,
    )

    st.subheader("My Documents")

    show_operation_success()

    # ========================================================
    # Search
    # ========================================================

    search_text = st.text_input(
        "Search Documents",
        placeholder="Search by filename...",
        key="document_search_text",
    )

    documents = get_documents(
        backend_url=backend_url,
        access_token=access_token,
        search_text=search_text,
    )

    if documents is None:
        return

    if not documents:
        st.info(
            "No matching documents found."
        )
        return

    st.caption(
        f"Documents displayed: {len(documents)}"
    )

    # ========================================================
    # Document Cards
    # ========================================================

    for document in documents:

        if not isinstance(document, dict):
            continue

        document_id = str(
            document.get("id", "")
        )

        filename = str(
            document.get(
                "filename",
                "Unknown",
            )
        )

        file_type = str(
            document.get(
                "file_type",
                "application/octet-stream",
            )
        )

        created_at = str(
            document.get(
                "created_at",
                "Unknown",
            )
        )

        if not document_id:
            continue

        download_state_key = (
            f"document_download_{document_id}"
        )

        status_state_key = (
            f"document_status_{document_id}"
        )

        delete_confirmation_key = (
            f"document_confirm_delete_{document_id}"
        )

        # ====================================================
        # Document Card
        # ====================================================

        with st.container(border=True):

            st.write(
                f"**Filename:** {filename}"
            )

            st.write(
                f"**File type:** {file_type}"
            )

            st.write(
                f"**Created:** {created_at}"
            )

            # =================================================
            # Processing Status
            # =================================================

            with st.expander(
                "📊 Processing Status",
                expanded=False,
            ):

                if st.button(
                    "Refresh Status",
                    key=f"refresh_status_{document_id}",
                    use_container_width=True,
                ):

                    with st.spinner(
                        "Checking document processing status..."
                    ):

                        processing_data = (
                            get_document_processing_status(
                                backend_url=backend_url,
                                access_token=access_token,
                                document_id=document_id,
                            )
                        )

                    if processing_data is not None:

                        st.session_state[
                            status_state_key
                        ] = processing_data

                processing_data = st.session_state.get(
                    status_state_key
                )

                if isinstance(processing_data, dict):

                    display_processing_status(
                        processing_data
                    )

                    processing_status = str(
                        processing_data.get(
                            "processing_status",
                            "",
                        )
                    ).lower()

                    retry_count = processing_data.get(
                        "retry_count",
                        0,
                    )

                    max_retries = processing_data.get(
                        "max_retries",
                        0,
                    )

                    ingestion_job_id = processing_data.get(
                        "ingestion_job_id"
                    )

                    # =========================================
                    # Retry Failed Ingestion
                    # =========================================

                    if (
                        processing_status == "failed"
                        and ingestion_job_id
                    ):

                        retries_available = (
                            retry_count < max_retries
                        )

                        if not retries_available:

                            st.warning(
                                "Maximum ingestion retry "
                                "attempts have been reached."
                            )

                        if st.button(
                            "🔄 Retry Ingestion",
                            key=f"retry_ingestion_{document_id}",
                            disabled=not retries_available,
                            use_container_width=True,
                        ):

                            with st.spinner(
                                "Scheduling ingestion retry..."
                            ):

                                result = retry_document_ingestion(
                                    backend_url=backend_url,
                                    access_token=access_token,
                                    document_id=document_id,
                                )

                            if result is not None:

                                st.session_state.pop(
                                    status_state_key,
                                    None,
                                )

                                st.session_state[
                                    SUCCESS_MESSAGE_KEY
                                ] = (
                                    "Document ingestion retry "
                                    "scheduled successfully."
                                )

                                st.rerun()

            # =================================================
            # Actions
            # =================================================

            download_col, replace_col, delete_col = (
                st.columns(3)
            )

            # =================================================
            # Download
            # =================================================

            with download_col:

                if st.button(
                    "⬇️ Prepare Download",
                    key=f"prepare_{document_id}",
                    use_container_width=True,
                ):

                    with st.spinner(
                        "Preparing document download..."
                    ):

                        content = prepare_download(
                            backend_url=backend_url,
                            access_token=access_token,
                            document_id=document_id,
                        )

                    if content is not None:

                        st.session_state[
                            download_state_key
                        ] = content

                if download_state_key in st.session_state:

                    st.download_button(
                        "⬇️ Save Document",
                        data=st.session_state[
                            download_state_key
                        ],
                        file_name=filename,
                        mime=file_type,
                        key=f"save_{document_id}",
                        use_container_width=True,
                    )

            # =================================================
            # Replace Document
            # =================================================

            with replace_col:

                with st.expander(
                    "🔄 Replace Document"
                ):

                    replacement = st.file_uploader(
                        "Choose replacement document",
                        type=SUPPORTED_EXTENSIONS,
                        key=f"replacement_{document_id}",
                    )

                    if st.button(
                        "Confirm Replace",
                        key=f"confirm_replace_{document_id}",
                        disabled=replacement is None,
                        use_container_width=True,
                    ):

                        with st.spinner(
                            "Replacing document..."
                        ):

                            result = replace_pdf(
                                backend_url=backend_url,
                                access_token=access_token,
                                document_id=document_id,
                                uploaded_file=replacement,
                            )

                        if result is not None:

                            st.session_state.pop(
                                download_state_key,
                                None,
                            )

                            st.session_state.pop(
                                status_state_key,
                                None,
                            )

                            new_version = result.get(
                                "version_number",
                                "Unknown",
                            )

                            updated_filename = result.get(
                                "filename",
                                replacement.name,
                            )

                            st.session_state[
                                SUCCESS_MESSAGE_KEY
                            ] = (
                                f"Document '{updated_filename}' "
                                f"replaced successfully. "
                                f"Version {new_version} is now "
                                f"the current version."
                            )

                            st.rerun()

            # =================================================
            # Delete Document
            # =================================================

            with delete_col:

                if st.button(
                    "🗑️ Delete",
                    key=f"delete_{document_id}",
                    use_container_width=True,
                ):

                    st.session_state[
                        delete_confirmation_key
                    ] = True

                if st.session_state.get(
                    delete_confirmation_key,
                    False,
                ):

                    st.warning(
                        "Delete this document permanently?"
                    )

                    yes_col, no_col = st.columns(2)

                    with yes_col:

                        if st.button(
                            "Confirm",
                            key=f"yes_{document_id}",
                            use_container_width=True,
                        ):

                            with st.spinner(
                                "Deleting document..."
                            ):

                                success = delete_document(
                                    backend_url=backend_url,
                                    access_token=access_token,
                                    document_id=document_id,
                                )

                            if success:

                                st.session_state.pop(
                                    delete_confirmation_key,
                                    None,
                                )

                                st.session_state.pop(
                                    download_state_key,
                                    None,
                                )

                                st.session_state.pop(
                                    status_state_key,
                                    None,
                                )

                                st.session_state[
                                    SUCCESS_MESSAGE_KEY
                                ] = (
                                    f"Document '{filename}' "
                                    "deleted successfully."
                                )

                                st.rerun()

                    with no_col:

                        if st.button(
                            "Cancel",
                            key=f"cancel_{document_id}",
                            use_container_width=True,
                        ):

                            st.session_state.pop(
                                delete_confirmation_key,
                                None,
                            )

                            st.rerun()