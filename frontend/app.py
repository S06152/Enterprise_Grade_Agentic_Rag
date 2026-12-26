import os

import requests
import streamlit as st


st.set_page_config(
    page_title="Agentic RAG Platform",
    page_icon="🤖",
    layout="wide",
)


def get_backend_url() -> str:
    configured_url = st.secrets.get(
        "BACKEND_URL",
        os.getenv("BACKEND_URL", ""),
    )

    return str(configured_url).rstrip("/")


def check_backend_health():

    backend_url = get_backend_url()

    if not backend_url:
        return {
            "status": "not_configured",
            "message": "BACKEND_URL is not configured.",
        }

    try:
        response = requests.get(
            f"{backend_url}/health",
            timeout=15,
        )

        response.raise_for_status()

        return response.json()

    except requests.RequestException:
        return {
            "status": "error",
            "message": "Backend connection failed.",
        }


st.title("Agentic RAG Platform")

st.caption(
    "Enterprise Agentic Retrieval-Augmented Generation"
)

st.divider()

st.subheader("System Health")

if st.button("Check Backend Connection"):

    result = check_backend_health()

    if result.get("status") == "healthy":

        st.success("FastAPI backend is connected.")

        st.json(result)

    elif result.get("status") == "not_configured":

        st.warning(result["message"])

    else:

        st.error(result["message"])


st.divider()

st.subheader("Project Implementation")

st.info(
    "Phase 1: Project Foundation and Cloud Deployment"
)
