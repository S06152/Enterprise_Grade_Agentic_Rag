import requests
import streamlit as st


# ==================================================
# Authorized Document List
# ==================================================

def show_authorized_documents(
    backend_url: str,
    access_token: str,
) -> None:
    """
    Display documents authorized by the FastAPI backend.

    Admin:
        All authorized documents.

    Employee:
        Only owned documents.
    """

    st.subheader("My Documents")

    try:
        response = requests.get(
            f"{backend_url}/api/v1/documents",
            headers={
                "Authorization": f"Bearer {access_token}",
            },
            timeout=90,
        )

        if response.status_code == 401:
            st.warning(
                "Your session has expired. Please log in again."
            )
            return

        if response.status_code == 403:
            st.error(
                "You do not have permission to list documents."
            )
            return

        if response.status_code != 200:
            st.error(
                "Unable to retrieve documents. "
                f"HTTP {response.status_code}"
            )
            return

        documents = response.json()

        if not documents:
            st.info("No documents are available.")
            return

        for document in documents:

            with st.container(border=True):

                st.write(
                    f"**Filename:** {document['filename']}"
                )

                st.write(
                    f"**File type:** {document['file_type']}"
                )

                st.write(
                    f"**Created:** {document['created_at']}"
                )

    except requests.exceptions.RequestException:
        st.error(
            "Unable to communicate with the document service."
        )

    except (ValueError, KeyError, TypeError):
        st.error(
            "Document service returned an unexpected response."
        )