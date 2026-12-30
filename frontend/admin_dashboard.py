import requests
import streamlit as st

from dashboard_styles import apply_dashboard_styles

from main_page import show_main_page
from rbac_page import show_authorized_documents


# ==================================================
# Configuration
# ==================================================

REQUEST_TIMEOUT = 30


# ==================================================
# Backend Health
# ==================================================

def check_service_health(
    backend_url: str,
    endpoint: str,
) -> dict:
    """Retrieve service health from FastAPI."""

    try:
        response = requests.get(
            f"{backend_url}{endpoint}",
            timeout=REQUEST_TIMEOUT,
        )

        response.raise_for_status()

        data = response.json()

        if isinstance(data, dict):
            return data

        return {
            "status": "unknown",
        }

    except (
        requests.exceptions.RequestException,
        ValueError,
    ):
        return {
            "status": "unavailable",
        }


# ==================================================
# Dashboard Card
# ==================================================

def dashboard_card(
    icon: str,
    title: str,
    value: str,
) -> None:
    """Display a dashboard summary card."""

    st.markdown(
        f"""
        <div class="dashboard-card">
            <div class="card-title">
                {icon} {title}
            </div>

            <div class="card-value">
                {value}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==================================================
# Sidebar Navigation
# ==================================================

def show_admin_sidebar(
    current_user: dict,
) -> str:
    """Display Admin navigation."""

    if "admin_navigation" not in st.session_state:
        st.session_state["admin_navigation"] = "Dashboard"

    with st.sidebar:

        st.markdown("## 🤖 Enterprise Grade")
        st.markdown("### Agentic RAG")

        st.caption(
            "Intelligent Search. Trusted Answers."
        )

        st.divider()

        st.markdown("### Main")

        navigation = st.radio(
            "Navigation",
            options=[
                "Dashboard",
                "AI Workspace",
                "My Documents",
                "Administration",
                "Monitoring",
                "RAG Evaluation",
                "Settings",
            ],
            key="admin_navigation",
            label_visibility="collapsed",
        )

        st.divider()

        st.markdown("### Account")

        st.write(
            current_user.get(
                "email",
                "Unknown",
            )
        )

        st.success("Admin")

    return navigation


# ==================================================
# Welcome Banner
# ==================================================

def show_welcome_banner(
    current_user: dict,
) -> None:

    email = current_user.get(
        "email",
        "",
    )

    st.markdown(
        """
        <div class="welcome-banner">

            <div class="welcome-heading">
                🤖 Welcome to Enterprise Grade Agentic RAG
            </div>

            <div class="welcome-description">
                Ask questions, explore documents,
                and get intelligent answers.
            </div>

        </div>
        """,
        unsafe_allow_html=True,
    )

    st.caption(
        f"Signed in as: {email}"
    )


# ==================================================
# Dashboard Summary
# ==================================================

def show_dashboard_summary(
    backend_url: str,
) -> None:

    backend_health = check_service_health(
        backend_url,
        "/health",
    )

    database_health = check_service_health(
        backend_url,
        "/api/v1/database/health",
    )

    backend_online = (
        backend_health.get("status") == "healthy"
    )

    database_online = (
        database_health.get("connected") is True
    )

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        dashboard_card(
            "📄",
            "Total Documents",
            "Not available",
        )

    with col2:
        dashboard_card(
            "✅",
            "Indexed Documents",
            "Not available",
        )

    with col3:
        dashboard_card(
            "⚡",
            "AI Responses",
            "Not available",
        )

    with col4:
        dashboard_card(
            "🛡️",
            "System Health",
            (
                "Online"
                if backend_online and database_online
                else "Check required"
            ),
        )


# ==================================================
# Quick Links
# ==================================================

def show_quick_links() -> None:

    st.markdown(
        '<div class="section-heading">⚡ Quick Links</div>',
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button(
            "👥 Users",
            use_container_width=True,
        ):
            st.session_state["admin_navigation"] = (
                "Administration"
            )
            st.rerun()

    with col2:
        if st.button(
            "🔐 Roles",
            use_container_width=True,
        ):
            st.session_state["admin_navigation"] = (
                "Administration"
            )
            st.rerun()

    with col3:
        if st.button(
            "📊 Monitoring",
            use_container_width=True,
        ):
            st.session_state["admin_navigation"] = (
                "Monitoring"
            )
            st.rerun()


# ==================================================
# System Health Overview
# ==================================================

def show_system_health(
    backend_url: str,
) -> None:

    st.markdown(
        '<div class="section-heading">🛡️ System Health</div>',
        unsafe_allow_html=True,
    )

    backend = check_service_health(
        backend_url,
        "/health",
    )

    database = check_service_health(
        backend_url,
        "/api/v1/database/health",
    )

    col1, col2 = st.columns(2)

    with col1:

        if backend.get("status") == "healthy":
            st.success("FastAPI: Online")
        else:
            st.error("FastAPI: Unavailable")

    with col2:

        if database.get("connected") is True:
            st.success("PostgreSQL: Online")
        else:
            st.error("PostgreSQL: Unavailable")


# ==================================================
# Administration
# ==================================================

def show_administration() -> None:

    st.markdown(
        '<div class="section-heading">Administration</div>',
        unsafe_allow_html=True,
    )

    st.info(
        "Administration is restricted to Admin accounts."
    )

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 👥 User Management")

        st.info(
            "User management will be connected "
            "to the backend administration API."
        )

    with col2:
        st.markdown("#### 🔐 Roles and Permissions")

        st.info(
            "Role and permission management "
            "will be connected to the backend RBAC API."
        )

    st.markdown("#### 📋 Audit Logs")

    st.info(
        "Audit-log reporting is not yet available."
    )


# ==================================================
# RAG Evaluation
# ==================================================

def show_rag_evaluation() -> None:

    st.markdown(
        '<div class="section-heading">📊 RAG Evaluation</div>',
        unsafe_allow_html=True,
    )

    st.info(
        "Evaluation metrics will be displayed "
        "when the RAG evaluation backend is implemented."
    )


# ==================================================
# Admin Dashboard Home
# ==================================================

def show_dashboard_home(
    backend_url: str,
    current_user: dict,
) -> None:

    show_welcome_banner(current_user)

    show_dashboard_summary(backend_url)

    left, right = st.columns(
        [2, 1],
        gap="large",
    )

    with left:

        st.markdown(
            '<div class="section-heading">'
            '💬 AI Workspace'
            '</div>',
            unsafe_allow_html=True,
        )

        st.info(
            "Open AI Workspace to ask questions "
            "and work with your documents."
        )

        if st.button(
            "Open AI Workspace →",
            type="primary",
        ):
            st.session_state["admin_navigation"] = (
                "AI Workspace"
            )
            st.rerun()

    with right:

        show_quick_links()

        show_system_health(backend_url)


# ==================================================
# Main Admin Dashboard
# ==================================================

def show_admin_dashboard(
    backend_url: str,
    access_token: str,
    current_user: dict,
) -> None:
    """
    Display Admin Dashboard.

    Requires an authenticated Admin user.
    """

    if current_user.get("role") != "Admin":
        st.error(
            "Administrator access is required."
        )
        st.stop()

    apply_dashboard_styles()

    navigation = show_admin_sidebar(
        current_user,
    )

    # ==================================================
    # Dashboard
    # ==================================================

    if navigation == "Dashboard":

        show_dashboard_home(
            backend_url,
            current_user,
        )

    # ==================================================
    # AI Workspace
    # ==================================================

    elif navigation == "AI Workspace":

        show_main_page(
            backend_url=backend_url,
            current_user=current_user,
        )

    # ==================================================
    # Documents
    # ==================================================

    elif navigation == "My Documents":

        show_authorized_documents(
            backend_url=backend_url,
            access_token=access_token,
        )

    # ==================================================
    # Administration
    # ==================================================

    elif navigation == "Administration":

        show_administration()

    # ==================================================
    # Monitoring
    # ==================================================

    elif navigation == "Monitoring":

        show_system_health(
            backend_url,
        )

    # ==================================================
    # RAG Evaluation
    # ==================================================

    elif navigation == "RAG Evaluation":

        show_rag_evaluation()

    # ==================================================
    # Settings
    # ==================================================

    elif navigation == "Settings":

        st.subheader("Settings")

        st.info(
            "Additional administrator settings "
            "will be implemented in future phases."
        )