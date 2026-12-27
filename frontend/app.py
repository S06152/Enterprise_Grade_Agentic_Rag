import os

import requests
import streamlit as st


# --------------------------------------------------
# Streamlit Page Configuration
# --------------------------------------------------

st.set_page_config(
    page_title="Agentic RAG Platform",
    page_icon="🤖",
    layout="wide",
)


# --------------------------------------------------
# Backend Configuration
# --------------------------------------------------

def get_backend_url() -> str:
    """Retrieve FastAPI backend URL."""

    configured_url = st.secrets.get(
        "BACKEND_URL",
        os.getenv("BACKEND_URL", ""),
    )

    return str(configured_url).rstrip("/")


# --------------------------------------------------
# Backend Health Check
# --------------------------------------------------

def check_backend_health() -> dict:
    """Check connectivity with the FastAPI backend."""

    backend_url = get_backend_url()

    if not backend_url:
        return {
            "status": "not_configured",
            "message": "BACKEND_URL is not configured.",
        }

    try:
        response = requests.get(
            f"{backend_url}/health",
            timeout=90,
        )

        response.raise_for_status()

        return response.json()

    except requests.exceptions.Timeout:
        return {
            "status": "error",
            "message": (
                "Backend request timed out. "
                "Render may still be starting."
            ),
        }

    except requests.exceptions.HTTPError as exc:
        return {
            "status": "error",
            "message": (
                f"Backend returned HTTP "
                f"{exc.response.status_code}."
            ),
        }

    except requests.exceptions.ConnectionError:
        return {
            "status": "error",
            "message": (
                "Unable to connect to the FastAPI backend. "
                "Check the Render deployment status."
            ),
        }

    except requests.exceptions.RequestException:
        return {
            "status": "error",
            "message": "Backend request failed.",
        }

    except ValueError:
        return {
            "status": "error",
            "message": "Backend returned an invalid JSON response.",
        }


# --------------------------------------------------
# Application Header
# --------------------------------------------------

st.title("Agentic RAG Platform")

st.caption(
    "Enterprise Agentic Retrieval-Augmented Generation"
)

st.divider()


# --------------------------------------------------
# System Health
# --------------------------------------------------

st.subheader("System Health")

if st.button("Check Backend Connection"):

    with st.spinner("Checking FastAPI backend..."):

        result = check_backend_health()

    if result.get("status") == "healthy":

        st.success("FastAPI backend is connected.")

        st.json(result)

    elif result.get("status") == "not_configured":

        st.warning(result["message"])

    else:

        st.error(
            result.get(
                "message",
                "Unexpected backend response.",
            )
        )


st.divider()


# --------------------------------------------------
# Project Implementation Status
# --------------------------------------------------

st.subheader("Project Implementation")

st.success(
    "Phase 1: Project Foundation and Cloud Deployment"
)