"""
Enterprise Grade Agentic RAG Platform
Phase 3 - Document Management Frontend

Features:
    - List authorized documents
    - Search documents by filename
    - Replace PDF documents
    - Persistent replacement confirmation
    - Download authorized documents
    - Delete authorized single-version documents
    - JWT authentication
    - Backend-enforced RBAC

Important:
    - Admin and Employee permissions are enforced by FastAPI.
    - Multi-version deletion remains unsupported by the backend.
    - Original files are stored in private Supabase Storage.
"""

import logging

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


# ============================================================
# Authentication Headers
# ============================================================

def auth_headers(access_token: str) -> dict:
    """Build authenticated FastAPI request headers."""

    return {
        "Authorization": f"Bearer {access_token}",
    }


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
# Replace Document
# ============================================================

def replace_pdf(
    backend_url: str,
    access_token: str,
    document_id: str,
    uploaded_file,
):
    """
    Replace an authorized PDF document.

    Returns:
        dict: Successful replacement response.
        None: Replacement failed.
    """

    if uploaded_file is None:
        st.error(
            "Please select a replacement PDF."
        )
        return None

    if uploaded_file.size == 0:
        st.error(
            "Empty PDF files are not allowed."
        )
        return None

    if uploaded_file.size > MAX_FILE_SIZE_BYTES:
        st.error(
            "The replacement PDF exceeds the 50 MB limit."
        )
        return None

    if not uploaded_file.name.lower().endswith(".pdf"):
        st.error(
            "Only PDF files are supported."
        )
        return None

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
                "application/pdf",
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

    if response.status_code == 413:
        st.error(
            "Replacement file exceeds the allowed size."
        )
        return None

    if response.status_code == 415:
        st.error(
            "The backend rejected the PDF format."
        )
        return None

    if response.status_code == 409:
        st.error(
            "Document replacement conflict. "
            "Refresh the document list and retry."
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
    """
    Delete an authorized document.

    Current backend limitation:
        Multi-version deletion is not yet supported.
    """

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
            "This document has multiple versions. "
            "Deletion is disabled until lifecycle cleanup is implemented."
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
    """
    Display a success message stored before st.rerun().

    The message is consumed after it is displayed.
    """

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
    """
    Display authorized documents and document actions.

    Admin:
        Can manage documents allowed by Admin RBAC.

    Employee:
        Can manage only documents permitted by ownership/RBAC.
    """

    st.subheader("My Documents")

    # ========================================================
    # Show Persistent Operation Confirmation
    # ========================================================

    show_operation_success()

    # ========================================================
    # Search Documents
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
    # Render Document Cards
    # ========================================================

    for document in documents:

        if not isinstance(document, dict):
            continue

        document_id = str(
            document.get("id", "")
        )

        filename = str(
            document.get("filename", "Unknown")
        )

        file_type = str(
            document.get(
                "file_type",
                "application/pdf",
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
            f"download_{document_id}"
        )

        delete_confirmation_key = (
            f"confirm_delete_{document_id}"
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
                        "Choose replacement PDF",
                        type=["pdf"],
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

                            # Remove previously prepared content
                            # so the next download retrieves
                            # the latest document version.

                            st.session_state.pop(
                                download_state_key,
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

                            # Store success message before rerun.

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