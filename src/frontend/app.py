import os

import requests
import streamlit as st
from src.frontend.authentication.auth_page import show_auth_page
from src.frontend.dashboards.role_dashboard import show_role_dashboard


# ============================================================
# Streamlit Configuration
# ============================================================

st.set_page_config(
    page_title="Enterprise Grade Agentic RAG",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# Backend Configuration
# ============================================================

def get_backend_url():

    backend_url = st.secrets.get(
        "BACKEND_URL",
        os.getenv("BACKEND_URL", ""),
    )

    return str(backend_url).rstrip("/")


# ============================================================
# Clear Local Session
# ============================================================

def clear_session():

    st.session_state.pop(
        "access_token",
        None,
    )

    # Remove role-specific navigation state.
    for key in list(st.session_state.keys()):

        if key.startswith("dashboard_navigation_"):
            st.session_state.pop(key, None)

    st.session_state.pop(
        "admin_navigation",
        None,
    )

    st.session_state.pop(
        "employee_navigation",
        None,
    )

    st.session_state["auth_view"] = "login"


# ============================================================
# Secure Logout
# ============================================================

def logout_user(
    backend_url,
    access_token,
):

    try:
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

    except requests.exceptions.RequestException:

        st.error(
            "Unable to contact the logout service. "
            "Please retry."
        )

        return

    clear_session()

    st.rerun()


# ============================================================
# Validate JWT Session
# ============================================================

def get_current_user(
    backend_url,
    access_token,
):

    try:
        response = requests.get(
            f"{backend_url}/api/v1/auth/me",
            headers={
                "Authorization": f"Bearer {access_token}",
            },
            timeout=90,
        )

        if response.status_code == 401:

            clear_session()

            st.rerun()

        if response.status_code != 200:

            st.error(
                "Session verification failed. "
                f"HTTP {response.status_code}."
            )

            st.stop()

        user = response.json()

        if not isinstance(user, dict):

            st.error(
                "Invalid authentication response."
            )

            st.stop()

        return user

    except requests.exceptions.RequestException:

        st.error(
            "Unable to connect to the authentication service."
        )

        st.stop()

    except ValueError:

        st.error(
            "Authentication service returned invalid JSON."
        )

        st.stop()


# ============================================================
# Main Application
# ============================================================

def main():

    backend_url = get_backend_url()

    if not backend_url:

        st.error(
            "BACKEND_URL is not configured."
        )

        st.stop()

    access_token = st.session_state.get(
        "access_token"
    )

    # --------------------------------------------------------
    # Unauthenticated User
    # --------------------------------------------------------

    if not access_token:

        show_auth_page(backend_url)

        return

    # --------------------------------------------------------
    # Authenticated User
    # --------------------------------------------------------

    current_user = get_current_user(
        backend_url,
        access_token,
    )

    role = current_user.get("role")

    if role not in ("Admin", "Employee"):

        st.error(
            "Your account does not have a valid role."
        )

        st.stop()

    # --------------------------------------------------------
    # Role-Based Dashboard
    # --------------------------------------------------------

    show_role_dashboard(
        backend_url=backend_url,
        access_token=access_token,
        current_user=current_user,
        logout_callback=lambda: logout_user(
            backend_url,
            access_token,
        ),
    )


if __name__ == "__main__":
    main()