"""
Streamlit Document Management.

Features:
- List documents
- Search document filenames
- Replace PDF documents
- Download documents
- Delete single-version documents
- Backend JWT/RBAC enforcement
"""

import requests
import streamlit as st


REQUEST_TIMEOUT = 90
FILE_TIMEOUT = 180
MAX_FILE_SIZE = 50 * 1024 * 1024


def auth_headers(token):
    return {
        "Authorization": f"Bearer {token}",
    }


def api_request(
    method,
    url,
    token,
    **kwargs,
):
    try:
        return requests.request(
            method,
            url,
            headers=auth_headers(token),
            timeout=kwargs.pop("timeout", REQUEST_TIMEOUT),
            **kwargs,
        )
    except requests.exceptions.RequestException:
        st.error("Unable to connect to FastAPI.")
        return None


def get_documents(backend_url, token, search_text):

    base_url = backend_url.rstrip("/")

    if search_text.strip():
        response = api_request(
            "GET",
            f"{base_url}/api/v1/documents/search",
            token,
            params={"q": search_text.strip()},
        )
    else:
        response = api_request(
            "GET",
            f"{base_url}/api/v1/documents",
            token,
        )

    if response is None:
        return None

    if response.status_code == 401:
        st.warning("Session expired. Please log in again.")
        return None

    if response.status_code == 403:
        st.error("Document access permission denied.")
        return None

    if response.status_code != 200:
        st.error(
            f"Unable to retrieve documents. HTTP {response.status_code}"
        )
        return None

    try:
        documents = response.json()
    except ValueError:
        st.error("Invalid document response.")
        return None

    if not isinstance(documents, list):
        st.error("Unexpected document response.")
        return None

    return documents


def prepare_download(
    backend_url,
    token,
    document_id,
):
    response = api_request(
        "GET",
        (
            f"{backend_url.rstrip('/')}"
            f"/api/v1/documents/{document_id}/download"
        ),
        token,
        timeout=FILE_TIMEOUT,
    )

    if response is None:
        return None

    if response.status_code != 200:
        st.error(
            f"Download failed. HTTP {response.status_code}"
        )
        return None

    return response.content


def replace_pdf(
    backend_url,
    token,
    document_id,
    uploaded_file,
):
    if uploaded_file.size == 0:
        st.error("Empty PDF files are not allowed.")
        return False

    if uploaded_file.size > MAX_FILE_SIZE:
        st.error("PDF exceeds the 50 MB limit.")
        return False

    if not uploaded_file.name.lower().endswith(".pdf"):
        st.error("Only PDF files are supported.")
        return False

    uploaded_file.seek(0)

    response = api_request(
        "PUT",
        (
            f"{backend_url.rstrip('/')}"
            f"/api/v1/documents/{document_id}/replace"
        ),
        token,
        files={
            "file": (
                uploaded_file.name,
                uploaded_file,
                "application/pdf",
            )
        },
        timeout=FILE_TIMEOUT,
    )

    if response is None:
        return False

    if response.status_code == 200:
        return True

    if response.status_code in (403, 404):
        st.error("Document not found or replacement permission denied.")
    elif response.status_code == 413:
        st.error("File exceeds the allowed upload size.")
    else:
        st.error(
            f"Replacement failed. HTTP {response.status_code}"
        )

    return False


def delete_document(
    backend_url,
    token,
    document_id,
):
    response = api_request(
        "DELETE",
        (
            f"{backend_url.rstrip('/')}"
            f"/api/v1/documents/{document_id}"
        ),
        token,
    )

    if response is None:
        return False

    if response.status_code == 204:
        return True

    if response.status_code == 409:
        st.error(
            "This document has multiple versions. "
            "Deletion is disabled until lifecycle cleanup is implemented."
        )
    else:
        st.error(
            f"Delete failed. HTTP {response.status_code}"
        )

    return False


def show_authorized_documents(
    backend_url: str,
    access_token: str,
) -> None:

    st.subheader("My Documents")

    search_text = st.text_input(
        "Search Documents",
        placeholder="Search by filename...",
        key="document_search_text",
    )

    documents = get_documents(
        backend_url,
        access_token,
        search_text,
    )

    if documents is None:
        return

    if not documents:
        st.info("No matching documents found.")
        return

    st.caption(f"Documents displayed: {len(documents)}")

    for document in documents:

        document_id = document.get("id")
        filename = document.get("filename", "Unknown")
        file_type = document.get("file_type", "application/pdf")
        created_at = document.get("created_at", "Unknown")

        if not document_id:
            continue

        with st.container(border=True):

            st.write(f"**Filename:** {filename}")
            st.write(f"**File type:** {file_type}")
            st.write(f"**Created:** {created_at}")

            download_col, replace_col, delete_col = st.columns(3)

            # ==================================================
            # Download
            # ==================================================

            with download_col:

                if st.button(
                    "⬇️ Prepare Download",
                    key=f"prepare_{document_id}",
                    use_container_width=True,
                ):
                    content = prepare_download(
                        backend_url,
                        access_token,
                        document_id,
                    )

                    if content is not None:
                        st.session_state[
                            f"download_{document_id}"
                        ] = content

                if f"download_{document_id}" in st.session_state:

                    st.download_button(
                        "Save Document",
                        data=st.session_state[
                            f"download_{document_id}"
                        ],
                        file_name=filename,
                        mime=file_type,
                        key=f"save_{document_id}",
                        use_container_width=True,
                    )

            # ==================================================
            # Replace
            # ==================================================

            with replace_col:

                with st.expander("🔄 Replace Document"):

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

                        with st.spinner("Replacing document..."):

                            success = replace_pdf(
                                backend_url,
                                access_token,
                                document_id,
                                replacement,
                            )

                        if success:
                            st.session_state.pop(
                                f"download_{document_id}",
                                None,
                            )
                            st.success("Document replaced successfully.")
                            st.rerun()

            # ==================================================
            # Delete
            # ==================================================

            with delete_col:

                if st.button(
                    "🗑️ Delete",
                    key=f"delete_{document_id}",
                    use_container_width=True,
                ):
                    st.session_state[
                        f"confirm_delete_{document_id}"
                    ] = True

                if st.session_state.get(
                    f"confirm_delete_{document_id}",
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

                            with st.spinner("Deleting document..."):

                                success = delete_document(
                                    backend_url,
                                    access_token,
                                    document_id,
                                )

                            if success:
                                st.session_state.pop(
                                    f"confirm_delete_{document_id}",
                                    None,
                                )
                                st.session_state.pop(
                                    f"download_{document_id}",
                                    None,
                                )
                                st.success("Document deleted.")
                                st.rerun()

                    with no_col:

                        if st.button(
                            "Cancel",
                            key=f"cancel_{document_id}",
                            use_container_width=True,
                        ):
                            st.session_state.pop(
                                f"confirm_delete_{document_id}",
                                None,
                            )
                            st.rerun()