"""
Admin Dashboard for Enterprise Grade Agentic RAG.

Features:
- Admin-only dashboard
- Dark navy navigation
- Welcome banner
- KPI cards
- AI Workspace
- Document interface
- Administration
- Monitoring
- RAG Evaluation
- Sidebar Logout
"""

import html
from typing import Callable

import requests
import streamlit as st

from src.frontend.styles.dashboard_styles import apply_dashboard_styles
from src.frontend.main_page import show_main_page
from src.frontend.documents.rbac_page import show_authorized_documents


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
    """Retrieve health information from FastAPI."""

    try:
        response = requests.get(
            f"{backend_url}{endpoint}",
            timeout=REQUEST_TIMEOUT,
        )

        response.raise_for_status()

        data = response.json()

        if isinstance(data, dict):
            return data

        return {"status": "unknown"}

    except (
        requests.exceptions.RequestException,
        ValueError,
    ):
        return {"status": "unavailable"}


# ==================================================
# Dashboard Card
# ==================================================

def dashboard_card(
    icon: str,
    title: str,
    value: str,
) -> None:
    """Render a styled dashboard KPI card."""

    safe_icon = html.escape(str(icon))
    safe_title = html.escape(str(title))
    safe_value = html.escape(str(value))

    st.html(
        f"""
        <div class="dashboard-card">
            <div class="card-title">
                {safe_icon} {safe_title}
            </div>
            <div class="card-value">
                {safe_value}
            </div>
        </div>
        """
    )


# ==================================================
# Sidebar Navigation
# ==================================================

def show_admin_sidebar(
    current_user: dict,
    logout_callback: Callable[[], None],
) -> str:
    """Display the Admin navigation and Logout."""

    if "admin_navigation" not in st.session_state:
        st.session_state["admin_navigation"] = "Dashboard"

    with st.sidebar:

        st.html(
            """
            <div class="dashboard-brand">
                <div class="dashboard-brand-icon">
                    🤖
                </div>

                <div class="dashboard-brand-title">
                    Enterprise Grade<br>
                    Agentic RAG
                </div>

                <div class="dashboard-brand-subtitle">
                    Intelligent Search. Trusted Answers.
                </div>
            </div>
            """
        )

        st.divider()

        st.markdown("### 🏠 Main")

        navigation = st.radio(
            "Admin Navigation",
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

        st.markdown("### 👤 Account")

        st.write(
            current_user.get("email", "Unknown")
        )

        st.caption("Role: Admin")

        st.success("Admin account")

        st.divider()

        if st.button(
            "🚪 Logout",
            key="admin_sidebar_logout",
            use_container_width=True,
        ):
            logout_callback()

    return navigation


# ==================================================
# Welcome Banner
# ==================================================

def show_welcome_banner() -> None:
    """Display the Admin welcome banner."""

    st.html(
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
        """
    )


# ==================================================
# Dashboard Summary
# ==================================================

def show_dashboard_summary(
    backend_url: str,
) -> None:
    """Display dashboard summary cards."""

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
    """Display administrator shortcuts."""

    st.html(
        '<div class="section-heading">⚡ Quick Links</div>'
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button(
            "👥 Users",
            key="quick_users",
            use_container_width=True,
        ):
            st.session_state["admin_navigation"] = (
                "Administration"
            )
            st.rerun()

    with col2:
        if st.button(
            "🔐 Roles",
            key="quick_roles",
            use_container_width=True,
        ):
            st.session_state["admin_navigation"] = (
                "Administration"
            )
            st.rerun()

    with col3:
        if st.button(
            "📊 Monitoring",
            key="quick_monitoring",
            use_container_width=True,
        ):
            st.session_state["admin_navigation"] = (
                "Monitoring"
            )
            st.rerun()


# ==================================================
# System Health
# ==================================================

def show_system_health(
    backend_url: str,
) -> None:
    """Display backend and database health."""

    st.html(
        '<div class="section-heading">🛡️ System Health</div>'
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
    """Display administrator-only features."""

    st.html(
        '<div class="section-heading">Administration</div>'
    )

    st.info(
        "Administration is restricted to Admin accounts."
    )

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("👥 User Management")

        st.info(
            "User management will be connected "
            "to the backend administration API."
        )

    with col2:
        st.subheader("🔐 Roles and Permissions")

        st.info(
            "Role management will be connected "
            "to the backend RBAC API."
        )

    st.subheader("📋 Audit Logs")

    st.info(
        "Audit-log reporting is not yet available."
    )


# ==================================================
# RAG Evaluation
# ==================================================

def show_rag_evaluation() -> None:
    """Display the RAG evaluation placeholder."""

    st.html(
        '<div class="section-heading">📊 RAG Evaluation</div>'
    )

    st.info(
        "Evaluation metrics will be displayed "
        "when the evaluation backend is implemented."
    )


# ==================================================
# Dashboard Home
# ==================================================

def show_dashboard_home(
    backend_url: str,
) -> None:
    """Display the main Admin Dashboard."""

    show_welcome_banner()

    show_dashboard_summary(backend_url)

    st.write("")

    left, right = st.columns(
        [2, 1],
        gap="large",
    )

    with left:

        st.html(
            '<div class="section-heading">💬 AI Workspace</div>'
        )

        st.info(
            "Ask questions and work with "
            "your authorized documents."
        )

        if st.button(
            "Open AI Workspace →",
            key="dashboard_open_workspace",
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
    logout_callback: Callable[[], None],
) -> None:
    """Display the authenticated Admin Dashboard."""

    if current_user.get("role") != "Admin":
        st.error(
            "Administrator access is required."
        )
        st.stop()

    apply_dashboard_styles()

    navigation = show_admin_sidebar(
        current_user=current_user,
        logout_callback=logout_callback,
    )

    if navigation == "Dashboard":

        show_dashboard_home(
            backend_url=backend_url,
        )

    elif navigation == "AI Workspace":

        show_main_page(
            backend_url=backend_url,
            current_user=current_user,
        )

    elif navigation == "My Documents":

        show_authorized_documents(
            backend_url=backend_url,
            access_token=access_token,
        )

    elif navigation == "Administration":

        show_administration()

    elif navigation == "Monitoring":

        show_system_health(
            backend_url=backend_url,
        )

    elif navigation == "RAG Evaluation":

        show_rag_evaluation()

    elif navigation == "Settings":

        st.subheader("⚙️ Settings")

        st.info(
            "Additional administrator settings "
            "will be available in future phases."
        )