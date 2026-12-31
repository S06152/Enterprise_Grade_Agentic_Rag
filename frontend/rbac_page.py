"""
Authorized Document Management.

Enterprise Grade Agentic RAG Platform
Phase 3

Features:
- List authorized documents
- Download authorized documents
- Delete authorized documents with confirmation
- JWT authentication
- Backend-enforced RBAC
"""

import logging

import requests
import streamlit as st


logger = logging.getLogger(__name__)

REQUEST_TIMEOUT = 90
DOWNLOAD_TIMEOUT = 180


def _headers(access_token: str) -> dict:
    return {
        "Authorization": f"Bearer {access_token}",
    }


def _get_documents(
    backend_url: str,
    access_token: str,
) -> list | None:

    try:
        response = requests.get(
            f"{backend_url.rstrip('/')}/api/v1/documents",
            headers=_headers(access_token),
            timeout=REQUEST_TIMEOUT,
        )

    except requests.exceptions.RequestException:
        logger.exception("Document listing request failed.")
        st.error("Unable to connect to the document service.")
        return None

    if response.status_code == 401:
        st.warning("Your session has expired. Please log in again.")
        return None

    if response.status_code == 403:
        st.error("You do not have permission to list documents.")
        return None

    if response.status_code != 200:
        st.error(
            f"Unable to retrieve documents. HTTP {response.status_code}."
        )
        return None

    try:
        documents = response.json()
    except ValueError:
        st.error("The document service returned invalid JSON.")
        return None

    if not isinstance(documents, list):
        st.error("Unexpected document-list response.")
        return None

    return documents


def _download_document(
    backend_url: str,
    access_token: str,
    document_id: str,
) -> bytes | None:

    try:
        response = requests.get(
            (
                f"{backend_url.rstrip('/')}"
                f"/api/v1/documents/{document_id}/download"
            ),
            headers=_headers(access_token),
            timeout=DOWNLOAD_TIMEOUT,
        )

    except requests.exceptions.RequestException:
        logger.exception("Document download request failed.")
        st.error("Unable to connect to the download service.")
        return None

    if response.status_code == 401:
        st.warning("Your session has expired. Please log in again.")
        return None

    if response.status_code in (403, 404):
        st.error("Document not found or access denied.")
        return None

    if response.status_code == 409:
        st.error("Document integrity or version verification failed.")
        return None

    if response.status_code != 200:
        st.error(
            f"Document download failed. HTTP {response.status_code}."
        )
        return None

    if not response.content:
        st.error("The downloaded document is empty.")
        return None

    return response.content


def _delete_document(
    backend_url: str,
    access_token: str,
    document_id: str,
) -> bool:

    try:
        response = requests.delete(
            (
                f"{backend_url.rstrip('/')}"
                f"/api/v1/documents/{document_id}"
            ),
            headers=_headers(access_token),
            timeout=REQUEST_TIMEOUT,
        )

    except requests.exceptions.RequestException:
        logger.exception("Document deletion request failed.")
        st.error(
            "Deletion could not be confirmed. "
            "Refresh the document list before retrying."
        )
        return False

    if response.status_code == 401:
        st.warning("Your session has expired. Please log in again.")
        return False

    if response.status_code in (403, 404):
        st.error("Document not found or deletion permission denied.")
        return False

    if response.status_code == 409:
        st.error(
            "This document cannot be deleted by the current "
            "lifecycle implementation."
        )
        return False

    if response.status_code != 204:
        st.error(
            f"Document deletion failed. HTTP {response.status_code}."
        )
        return False

    return True


def show_authorized_documents(
    backend_url: str,
    access_token: str,
) -> None:
    """
    Display authorized documents and document actions.

    Admin:
        Can manage documents authorized by Admin RBAC.

    Employee:
        Can manage only documents authorized by ownership/RBAC.
    """

    st.subheader("My Documents")

    documents = _get_documents(
        backend_url=backend_url,
        access_token=access_token,
    )

    if documents is None:
        return

    if not documents:
        st.info("No documents are available.")
        return

    for document in documents:

        if not isinstance(document, dict):
            continue

        document_id = str(document.get("id", ""))
        filename = str(document.get("filename", "Unknown"))
        file_type = str(
            document.get("file_type", "application/octet-stream")
        )
        created_at = str(document.get("created_at", "Unknown"))

        if not document_id:
            continue

        download_key = f"download_{document_id}"
        confirm_key = f"confirm_delete_{document_id}"
        file_key = f"download_data_{document_id}"

        with st.container(border=True):

            st.write(f"**Filename:** {filename}")
            st.write(f"**File type:** {file_type}")
            st.write(f"**Created:** {created_at}")

            col1, col2 = st.columns(2)

            with col1:

                if st.button(
                    "⬇️ Prepare Download",
                    key=download_key,
                    use_container_width=True,
                ):
                    content = _download_document(
                        backend_url,
                        access_token,
                        document_id,
                    )

                    if content is not None:
                        st.session_state[file_key] = content

                if file_key in st.session_state:

                    st.download_button(
                        "⬇️ Save Document",
                        data=st.session_state[file_key],
                        file_name=filename,
                        mime=file_type,
                        key=f"save_{document_id}",
                        use_container_width=True,
                    )

            with col2:

                if st.button(
                    "🗑️ Delete",
                    key=f"delete_{document_id}",
                    use_container_width=True,
                ):
                    st.session_state[confirm_key] = True

                if st.session_state.get(confirm_key, False):

                    st.warning(
                        f"Delete '{filename}' permanently? "
                        "This action cannot be undone."
                    )

                    yes_col, no_col = st.columns(2)

                    with yes_col:

                        if st.button(
                            "Confirm Delete",
                            key=f"yes_{document_id}",
                            type="primary",
                            use_container_width=True,
                        ):

                            deleted = _delete_document(
                                backend_url,
                                access_token,
                                document_id,
                            )

                            if deleted:
                                st.session_state.pop(
                                    confirm_key,
                                    None,
                                )
                                st.session_state.pop(
                                    file_key,
                                    None,
                                )

                                st.success(
                                    "Document deleted successfully."
                                )
                                st.rerun()

                    with no_col:

                        if st.button(
                            "Cancel",
                            key=f"no_{document_id}",
                            use_container_width=True,
                        ):
                            st.session_state.pop(
                                confirm_key,
                                None,
                            )
                            st.rerun()