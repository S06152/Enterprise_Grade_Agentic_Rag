import os

import requests
import streamlit as st

from auth_page import show_auth_page
from main_page import show_main_page


# ==================================================
# Streamlit Page Configuration
# ==================================================

st.set_page_config(
    page_title="Agentic RAG Platform",
    page_icon="📚",
    layout="wide",
)


# ==================================================
# Backend Configuration
# ==================================================

def get_backend_url() -> str:
    """Retrieve the FastAPI backend URL."""

    configured_url = st.secrets.get(
        "BACKEND_URL",
        os.getenv("BACKEND_URL", ""),
    )

    return str(configured_url).rstrip("/")


# ==================================================
# Backend Health Check
# ==================================================

def check_backend_health() -> dict:
    """Check FastAPI backend connectivity."""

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
                "Unable to connect to FastAPI. "
                "Check Render deployment status."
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
            "message": "Backend returned invalid JSON.",
        }


# ==================================================
# Database Health Check
# ==================================================

def check_database_health() -> dict:
    """Check PostgreSQL connectivity through FastAPI."""

    backend_url = get_backend_url()

    if not backend_url:
        return {
            "status": "not_configured",
            "message": "BACKEND_URL is not configured.",
        }

    try:
        response = requests.get(
            f"{backend_url}/api/v1/database/health",
            timeout=90,
        )

        response.raise_for_status()

        return response.json()

    except requests.exceptions.Timeout:
        return {
            "status": "error",
            "message": (
                "Database health request timed out. "
                "Check Render and PostgreSQL availability."
            ),
        }

    except requests.exceptions.HTTPError as exc:
        status_code = exc.response.status_code

        if status_code == 503:
            message = (
                "PostgreSQL is unavailable. "
                "Check DATABASE_URL and database connectivity."
            )

        elif status_code == 404:
            message = (
                "Database health endpoint was not found. "
                "Verify the database router is registered."
            )

        else:
            message = (
                f"Database health API returned HTTP "
                f"{status_code}."
            )

        return {
            "status": "error",
            "message": message,
        }

    except requests.exceptions.ConnectionError:
        return {
            "status": "error",
            "message": (
                "Unable to connect to the FastAPI backend."
            ),
        }

    except requests.exceptions.RequestException:
        return {
            "status": "error",
            "message": "Database health request failed.",
        }

    except ValueError:
        return {
            "status": "error",
            "message": "Database health API returned invalid JSON.",
        }


# ==================================================
# Application Initialization
# ==================================================

backend_url = get_backend_url()

if not backend_url:
    st.error(
        "BACKEND_URL is not configured in Streamlit Secrets."
    )
    st.stop()


# ==================================================
# Authentication Check
# ==================================================

access_token = st.session_state.get("access_token")

if not access_token:
    show_auth_page(backend_url)
    st.stop()


# ==================================================
# Validate Authenticated Session
# ==================================================

try:
    response = requests.get(
        f"{backend_url}/api/v1/auth/me",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
        timeout=90,
    )

    if response.status_code == 401:

        st.session_state.pop(
            "access_token",
            None,
        )

        st.rerun()

    if response.status_code != 200:

        st.error(
            "Unable to verify your session. "
            f"Backend returned HTTP {response.status_code}."
        )

        st.stop()

    current_user = response.json()

except requests.exceptions.Timeout:

    st.error(
        "Session verification timed out. "
        "Render may still be starting."
    )

    st.stop()

except requests.exceptions.RequestException:

    st.error(
        "Unable to communicate with the authentication service."
    )

    st.stop()

except ValueError:

    st.error(
        "Authentication service returned invalid JSON."
    )

    st.stop()


# ==================================================
# Authenticated Sidebar
# ==================================================

with st.sidebar:

    st.write(
        f"Signed in: {current_user.get('email', 'Unknown')}"
    )

    st.write(
        f"Role: {current_user.get('role', 'Unknown')}"
    )

    # ==================================================
    # Normal Logout
    # ==================================================

    if st.button("Logout"):

        token = st.session_state.get("access_token")

        if token:

            try:
                with st.spinner("Logging out..."):

                    response = requests.post(
                        f"{backend_url}/api/v1/auth/logout",
                        headers={
                            "Authorization": f"Bearer {token}",
                        },
                        timeout=30,
                    )

                if response.status_code not in (
                    200,
                    204,
                    401,
                ):

                    st.error(
                        "Backend logout could not be confirmed. "
                        f"HTTP {response.status_code}."
                    )

                    st.stop()

            except requests.exceptions.Timeout:

                st.error(
                    "Logout request timed out. Please retry."
                )

                st.stop()

            except requests.exceptions.RequestException:

                st.error(
                    "Unable to reach the logout service. "
                    "Please retry."
                )

                st.stop()

        st.session_state.pop(
            "access_token",
            None,
        )

        st.rerun()

    # ==================================================
    # Temporary JWT Revocation Verification
    # ==================================================

    if st.button("Verify JWT Revocation"):

        token = st.session_state.get("access_token")

        if not token:
            st.error("No active JWT found.")
            st.stop()

        headers = {
            "Authorization": f"Bearer {token}",
        }

        try:
            with st.spinner("Verifying JWT revocation..."):

                # Test 1: Verify token before logout
                before = requests.get(
                    f"{backend_url}/api/v1/auth/me",
                    headers=headers,
                    timeout=90,
                )

                if before.status_code != 200:

                    st.error(
                        "Token validation failed before logout: "
                        f"HTTP {before.status_code}"
                    )

                    st.stop()

                # Test 2: Revoke the token
                logout_response = requests.post(
                    f"{backend_url}/api/v1/auth/logout",
                    headers=headers,
                    timeout=90,
                )

                if logout_response.status_code not in (
                    200,
                    204,
                ):

                    st.error(
                        "Logout failed: HTTP "
                        f"{logout_response.status_code}"
                    )

                    st.stop()

                # Test 3: Reuse revoked token
                after = requests.get(
                    f"{backend_url}/api/v1/auth/me",
                    headers=headers,
                    timeout=90,
                )

                if (
                    after.status_code == 401
                    and after.json().get("detail")
                    == "Token has been revoked."
                ):

                    st.success(
                        "PASS: Revoked JWT rejected."
                    )

                else:

                    st.error(
                        "FAIL: Revoked JWT was not rejected "
                        "as expected."
                    )

                # Clear local session after successful
                # backend logout.
                st.session_state.pop(
                    "access_token",
                    None,
                )

        except requests.exceptions.RequestException:

            st.error(
                "Unable to complete JWT revocation verification."
            )


# ==================================================
# Main Agentic RAG Application
# ==================================================

show_main_page(
    backend_url=backend_url,
    current_user=current_user,
)


# ==================================================
# Application Health
# ==================================================

st.divider()

with st.expander("System Health"):

    if st.button("Check Backend Connection"):

        with st.spinner("Checking FastAPI backend..."):
            result = check_backend_health()

        if result.get("status") == "healthy":

            st.success(
                "FastAPI backend is connected."
            )

            st.json(result)

        elif result.get("status") == "not_configured":

            st.warning(result["message"])

        else:

            st.error(
                result.get(
                    "message",
                    "Backend connection failed.",
                )
            )

    if st.button("Check Database Connection"):

        with st.spinner("Checking PostgreSQL connection..."):
            result = check_database_health()

        if result.get("connected") is True:

            st.success(
                "PostgreSQL database is connected."
            )

            st.json(result)

        elif result.get("status") == "not_configured":

            st.warning(result["message"])

        else:

            st.error(
                result.get(
                    "message",
                    "Database connection failed.",
                )
            )