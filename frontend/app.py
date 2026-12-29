import os

import requests
import streamlit as st

from auth_page import show_auth_page
from main_page import show_main_page
from rbac_page import show_authorized_documents
from change_password import show_change_password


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
# Secure Logout
# ==================================================

def logout_user(
    backend_url: str,
    access_token: str,
) -> None:
    """Revoke the JWT and clear the Streamlit session."""

    try:
        with st.spinner("Logging out..."):

            response = requests.post(
                f"{backend_url}/api/v1/auth/logout",
                headers={
                    "Authorization": f"Bearer {access_token}",
                },
                timeout=30,
            )

        if response.status_code not in (
            200,
            204,
            401,
        ):

            st.error(
                "Logout could not be confirmed. "
                f"HTTP {response.status_code}."
            )

            return

    except requests.exceptions.Timeout:

        st.error(
            "Logout request timed out. Please retry."
        )

        return

    except requests.exceptions.RequestException:

        st.error(
            "Unable to reach the logout service. "
            "Please retry."
        )

        return

    st.session_state.pop(
        "access_token",
        None,
    )

    st.rerun()


# ==================================================
# User Profile Menu
# ==================================================

def show_user_profile_menu(
    backend_url: str,
    access_token: str,
    current_user: dict,
) -> None:
    """
    Display the authenticated user's profile menu.

    Options:
    - My Profile
    - Change Password
    - Settings
    - Logout
    """

    with st.popover(
        "👤",
        help="User Profile",
    ):

        st.markdown("### User Profile")

        # ==================================================
        # My Profile
        # ==================================================

        with st.expander("👤 My Profile"):

            st.write(
                f"**Email:** {current_user.get('email', 'Unknown')}"
            )

            st.write(
                f"**User ID:** {current_user.get('id', 'Unknown')}"
            )

            st.write(
                f"**Role:** {current_user.get('role', 'Unknown')}"
            )

        # ==================================================
        # Change Password
        # ==================================================

        with st.expander("🔑 Change Password"):

            show_change_password(
                backend_url=backend_url,
                access_token=access_token,
            )

        # ==================================================
        # Settings
        # ==================================================

        with st.expander("⚙️ Settings"):

            st.write("Account Settings")

            st.info(
                "Additional account preferences "
                "will be available in future phases."
            )

        # ==================================================
        # Logout
        # ==================================================

        if st.button(
            "🚪 Logout",
            key="profile_logout_button",
            use_container_width=True,
        ):

            logout_user(
                backend_url=backend_url,
                access_token=access_token,
            )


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
# Main Application Header
# ==================================================

header_left, header_right = st.columns(
    [10, 1],
    vertical_alignment="center",
)

with header_right:

    show_user_profile_menu(
        backend_url=backend_url,
        access_token=access_token,
        current_user=current_user,
    )


# ==================================================
# Main Agentic RAG Application
# ==================================================

show_main_page(
    backend_url=backend_url,
    current_user=current_user,
)


# ==================================================
# RBAC Document Interface
# ==================================================

st.divider()

show_authorized_documents(
    backend_url=backend_url,
    access_token=access_token,
)


# ==================================================
# Administration Interface
# ==================================================

if current_user.get("role") == "Admin":

    st.divider()

    st.subheader("Administration")

    st.info(
        "User and role management is restricted "
        "to Admin accounts."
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