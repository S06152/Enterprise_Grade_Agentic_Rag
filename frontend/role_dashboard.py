"""
Unified Admin and Employee Dashboard.

Enterprise Grade Agentic RAG Platform.

Features:
- Role-based dashboard navigation
- Compact dashboard layout
- Disabled navigation for unimplemented features
- Existing RBAC document integration
- Profile and password management
- Secure logout callback
- Admin system health monitoring
"""

import html
from typing import Callable

import requests
import streamlit as st

from dashboard_styles import apply_dashboard_styles
from change_password import show_change_password
from rbac_page import show_authorized_documents


# ============================================================
# Feature Configuration
# ============================================================

# Enable features only after implementation and verification.
#
# IMPORTANT:
# These flags control frontend visibility/interactivity.
# FastAPI must continue enforcing authentication and RBAC.

FEATURES = {
    "dashboard": True,
    "my_documents": True,
    "my_profile": True,
    "change_password": True,
    "logout": True,

    # Not yet verified as fully operational
    "new_chat": False,
    "chat_history": False,
    "upload_documents": False,
    "user_management": False,
    "permissions": False,
    "audit_logs": False,
    "rag_evaluation": False,
    "monitoring": False,
    "agent_traces": False,
    "system_health": True,
    "settings": False,
}


# ============================================================
# Navigation Definitions
# ============================================================

COMMON_WORKSPACE = [
    ("💬 New Chat", "new_chat"),
    ("🕘 Chat History", "chat_history"),
    ("📄 My Documents", "my_documents"),
    ("📤 Upload Documents", "upload_documents"),
]

ADMINISTRATION = [
    ("👥 User & Roles", "user_management"),
    ("🔐 Permissions", "permissions"),
    ("📋 Audit Logs", "audit_logs"),
]

MONITORING = [
    ("📊 RAG Evaluation", "rag_evaluation"),
    ("📈 Monitoring", "monitoring"),
    ("🎯 Agent Traces", "agent_traces"),
    ("🛡️ System Health", "system_health"),
]

ACCOUNT = [
    ("👤 My Profile", "my_profile"),
    ("⚙️ Settings", "settings"),
    ("🔑 Change Password", "change_password"),
]


# ============================================================
# Helper Functions
# ============================================================

def safe(value) -> str:
    """Escape dynamic values used inside HTML."""
    return html.escape(str(value))


def get_navigation_key(current_user: dict) -> str:
    """Create user-specific navigation session key."""

    return (
        f"dashboard_navigation_"
        f"{current_user.get('id', 'unknown')}"
    )


def navigate(page: str, current_user: dict) -> None:
    """Navigate to an enabled dashboard page."""

    if not FEATURES.get(page, False):
        return

    st.session_state[
        get_navigation_key(current_user)
    ] = page

    st.rerun()


def render_disabled_card(
    title: str,
    description: str,
) -> None:
    """Render a disabled dashboard component."""

    st.html(
        f"""
        <div class="rag-disabled">
            <div class="rag-disabled-title">
                🔒 {safe(title)}
            </div>

            <div class="rag-disabled-description">
                {safe(description)}
            </div>
        </div>
        """
    )


def render_metric(
    title: str,
    value: str,
    icon: str,
) -> None:
    """Render a dashboard metric card."""

    st.html(
        f"""
        <div class="rag-card">
            <div class="rag-card-title">
                {safe(icon)} {safe(title)}
            </div>

            <div class="rag-card-value">
                {safe(value)}
            </div>
        </div>
        """
    )


def health_request(
    backend_url: str,
    endpoint: str,
):
    """Retrieve health information from FastAPI."""

    try:
        response = requests.get(
            f"{backend_url}{endpoint}",
            timeout=30,
        )

        response.raise_for_status()

        data = response.json()

        if isinstance(data, dict):
            return data

        return None

    except (
        requests.exceptions.RequestException,
        ValueError,
    ):
        return None


# ============================================================
# Sidebar Navigation
# ============================================================

def navigation_button(
    label: str,
    feature: str,
    current_user: dict,
) -> None:
    """Render enabled or disabled navigation button."""

    enabled = FEATURES.get(feature, False)

    current_page = st.session_state.get(
        get_navigation_key(current_user),
        "dashboard",
    )

    if st.button(
        label if enabled else f"{label} 🔒",
        key=f"navigation_{feature}",
        use_container_width=True,
        disabled=not enabled,
        type=(
            "primary"
            if current_page == feature and enabled
            else "secondary"
        ),
    ):
        navigate(feature, current_user)


def show_sidebar(
    current_user: dict,
    logout_callback: Callable[[], None],
) -> str:
    """Display role-specific sidebar navigation."""

    role = current_user.get("role")

    navigation_key = get_navigation_key(current_user)

    if navigation_key not in st.session_state:
        st.session_state[navigation_key] = "dashboard"

    with st.sidebar:

        # ----------------------------------------------------
        # Branding
        # ----------------------------------------------------

        st.html(
            """
            <div class="rag-brand">
                <div class="rag-logo">🤖</div>

                <div class="rag-brand-title">
                    Enterprise Grade<br>
                    Agentic RAG
                </div>

                <div class="rag-brand-subtitle">
                    Intelligent Search. Trusted Answers.
                </div>
            </div>
            """
        )

        st.divider()

        # ----------------------------------------------------
        # Dashboard
        # ----------------------------------------------------

        navigation_button(
            "🏠 Dashboard",
            "dashboard",
            current_user,
        )

        # ----------------------------------------------------
        # AI Workspace
        # ----------------------------------------------------

        st.markdown("**AI Workspace**")

        for label, feature in COMMON_WORKSPACE:
            navigation_button(
                label,
                feature,
                current_user,
            )

        # ----------------------------------------------------
        # Admin-Only Navigation
        # ----------------------------------------------------

        if role == "Admin":

            st.markdown("**Administration**")

            for label, feature in ADMINISTRATION:
                navigation_button(
                    label,
                    feature,
                    current_user,
                )

            st.markdown("**Monitoring & Evaluation**")

            for label, feature in MONITORING:
                navigation_button(
                    label,
                    feature,
                    current_user,
                )

        # ----------------------------------------------------
        # Account
        # ----------------------------------------------------

        st.divider()

        st.markdown("**Settings**")

        for label, feature in ACCOUNT:
            navigation_button(
                label,
                feature,
                current_user,
            )

        # ----------------------------------------------------
        # Logout
        # ----------------------------------------------------

        if st.button(
            "🚪 Logout",
            key="sidebar_logout",
            use_container_width=True,
        ):
            logout_callback()

        st.divider()

        # ----------------------------------------------------
        # Profile Summary
        # ----------------------------------------------------

        email = safe(
            current_user.get("email", "Unknown")
        )

        safe_role = safe(role)

        st.html(
            f"""
            <div class="rag-profile">
                <strong>👤 {email}</strong><br>

                <span class="rag-badge">
                    {safe_role}
                </span>
            </div>
            """
        )

    return st.session_state[navigation_key]


# ============================================================
# Welcome Banner
# ============================================================

def show_welcome_banner(role: str) -> None:
    """Display compact dashboard welcome banner."""

    role_description = (
        "Admin Dashboard"
        if role == "Admin"
        else "Employee Dashboard"
    )

    st.html(
        f"""
        <div class="rag-banner">

            <div class="rag-banner-robot">
                🤖
            </div>

            <div>
                <div class="rag-banner-title">
                    Welcome to Enterprise Grade Agentic RAG
                </div>

                <div class="rag-banner-description">
                    Intelligent Search. Trusted Answers.
                    <br>
                    <strong>{safe(role_description)}</strong>
                </div>
            </div>

        </div>
        """
    )


# ============================================================
# AI Workspace Preview
# ============================================================

def show_ai_workspace_preview() -> None:
    """Show disabled AI workspace controls."""

    st.html(
        """
        <div class="rag-section-title">
            💬 Ask a question about your documents...
        </div>
        """
    )

    col1, col2, col3 = st.columns(
        [3, 1, 1],
        gap="small",
    )

    with col1:

        st.selectbox(
            "Document Collection",
            ["All Collections"],
            disabled=True,
            key="dashboard_collection",
            label_visibility="collapsed",
        )

    with col2:

        st.button(
            "📎 Attach File",
            disabled=True,
            use_container_width=True,
            key="dashboard_attach_file",
        )

    with col3:

        st.button(
            "➤ Send",
            disabled=True,
            use_container_width=True,
            type="primary",
            key="dashboard_send",
        )

    st.text_area(
        "Your Question",
        placeholder="Type your question here...",
        height=55,
        disabled=True,
        key="dashboard_question",
        label_visibility="collapsed",
    )

    st.caption(
        "🔒 AI Chat will be enabled after verification."
    )


# ============================================================
# Admin KPI Cards
# ============================================================

def show_admin_metrics(
    backend_url: str,
) -> None:
    """Display Admin KPI cards."""

    backend = health_request(
        backend_url,
        "/health",
    )

    backend_online = bool(
        backend
        and backend.get("status") in ("healthy", "ok")
    )

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        render_metric(
            "Total Documents",
            "Not available",
            "📄",
        )

    with col2:
        render_metric(
            "Indexed Documents",
            "Not available",
            "✅",
        )

    with col3:
        render_metric(
            "AI Responses",
            "Not available",
            "⚡",
        )

    with col4:
        render_metric(
            "FastAPI Health",
            "Online" if backend_online else "Unavailable",
            "🛡️",
        )


# ============================================================
# Admin Quick Links
# ============================================================

def show_admin_quick_links(
    current_user: dict,
) -> None:
    """Display compact Admin quick links."""

    st.html(
        """
        <div class="rag-section-title">
            ⚡ Quick Links
        </div>
        """
    )

    links = [
        ("👥 Users", "user_management"),
        ("🛡️ Roles", "permissions"),
        ("📋 Audit Logs", "audit_logs"),
        ("📊 Monitoring", "monitoring"),
        ("📈 Evaluation", "rag_evaluation"),
        ("⚙️ Settings", "settings"),
    ]

    for index in range(0, len(links), 3):

        columns = st.columns(
            3,
            gap="small",
        )

        for column, item in zip(
            columns,
            links[index:index + 3],
        ):

            label, feature = item

            enabled = FEATURES.get(feature, False)

            with column:

                if st.button(
                    label if enabled else f"{label} 🔒",
                    key=f"quick_{feature}",
                    disabled=not enabled,
                    use_container_width=True,
                ):
                    navigate(feature, current_user)


# ============================================================
# System Health
# ============================================================

def show_system_health(
    backend_url: str,
) -> None:
    """Display verified backend/database health."""

    st.html(
        """
        <div class="rag-section-title">
            🛡️ System Health
        </div>
        """
    )

    backend = health_request(
        backend_url,
        "/health",
    )

    database = health_request(
        backend_url,
        "/api/v1/database/health",
    )

    backend_ok = bool(
        backend
        and backend.get("status") in ("healthy", "ok")
    )

    database_ok = bool(
        database
        and database.get("connected") is True
    )

    col1, col2 = st.columns(2)

    with col1:
        if backend_ok:
            st.success("FastAPI Online")
        else:
            st.error("FastAPI Unavailable")

    with col2:
        if database_ok:
            st.success("PostgreSQL Online")
        else:
            st.warning("Database Unverified")

    col3, col4 = st.columns(2)

    with col3:
        render_disabled_card(
            "Vector DB",
            "Monitoring not enabled",
        )

    with col4:
        render_disabled_card(
            "Redis",
            "Monitoring not enabled",
        )


# ============================================================
# Admin Lower Panels
# ============================================================

def show_admin_lower_panels() -> None:
    """Display disabled analytics panels."""

    col1, col2, col3 = st.columns(3)

    with col1:

        st.html(
            """
            <div class="rag-section-title">
                👥 Recent Users
            </div>
            """
        )

        render_disabled_card(
            "Recent Users",
            "User activity reporting is not enabled.",
        )

    with col2:

        st.html(
            """
            <div class="rag-section-title">
                📊 RAG Evaluation Metrics
            </div>
            """
        )

        render_disabled_card(
            "Evaluation Metrics",
            "Evaluation metrics are not enabled.",
        )

    with col3:

        st.html(
            """
            <div class="rag-section-title">
                🕘 Recent Activity
            </div>
            """
        )

        render_disabled_card(
            "Recent Activity",
            "Activity reporting is not enabled.",
        )


# ============================================================
# Admin Dashboard
# ============================================================

def show_admin_home(
    backend_url: str,
    current_user: dict,
) -> None:
    """Display compact Admin dashboard."""

    show_welcome_banner("Admin")

    show_admin_metrics(backend_url)

    left, right = st.columns(
        [2, 1],
        gap="small",
    )

    with left:

        with st.container(border=True):
            show_ai_workspace_preview()

    with right:

        with st.container(border=True):
            show_admin_quick_links(current_user)

        with st.container(border=True):
            show_system_health(backend_url)

    show_admin_lower_panels()


# ============================================================
# Employee Dashboard
# ============================================================

def show_employee_home() -> None:
    """Display compact Employee dashboard."""

    show_welcome_banner("Employee")

    with st.container(border=True):
        show_ai_workspace_preview()


# ============================================================
# My Profile
# ============================================================

def show_profile(
    current_user: dict,
) -> None:
    """Display authenticated user information."""

    st.subheader("👤 My Profile")

    st.write(
        "**Email:**",
        current_user.get("email", "Unknown"),
    )

    st.write(
        "**User ID:**",
        current_user.get("id", "Unknown"),
    )

    st.write(
        "**Role:**",
        current_user.get("role", "Unknown"),
    )

    if "is_active" in current_user:

        st.write(
            "**Account Status:**",
            (
                "Active"
                if current_user["is_active"]
                else "Inactive"
            ),
        )


# ============================================================
# Main Role Dashboard
# ============================================================

def show_role_dashboard(
    backend_url: str,
    access_token: str,
    current_user: dict,
    logout_callback: Callable[[], None],
) -> None:
    """Render Admin or Employee dashboard."""

    role = current_user.get("role")

    if role not in ("Admin", "Employee"):
        st.error("Invalid user role.")
        st.stop()

    apply_dashboard_styles()

    navigation = show_sidebar(
        current_user=current_user,
        logout_callback=logout_callback,
    )

    if navigation == "dashboard":

        if role == "Admin":
            show_admin_home(
                backend_url=backend_url,
                current_user=current_user,
            )
        else:
            show_employee_home()

    elif navigation == "my_documents":

        st.subheader("📄 My Documents")

        show_authorized_documents(
            backend_url=backend_url,
            access_token=access_token,
        )

    elif navigation == "my_profile":

        show_profile(current_user)

    elif navigation == "change_password":

        st.subheader("🔑 Change Password")

        show_change_password(
            backend_url=backend_url,
            access_token=access_token,
        )

    elif navigation == "system_health" and role == "Admin":

        show_system_health(backend_url)

    else:

        st.warning(
            "This feature is not enabled."
        )