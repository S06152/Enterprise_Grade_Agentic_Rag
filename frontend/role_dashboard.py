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

# Only enable features verified in the deployed application.
#
# IMPORTANT:
# A frontend flag does not grant backend permissions.
# FastAPI remains responsible for authentication and RBAC.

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
]

ACCOUNT = [
    ("👤 My Profile", "my_profile"),
    ("⚙️ Settings", "settings"),
    ("🔑 Change Password", "change_password"),
]


# ============================================================
# Helpers
# ============================================================

def safe(value):
    return html.escape(str(value))


def get_navigation_key(current_user):
    return (
        f"dashboard_navigation_"
        f"{current_user.get('id', 'unknown')}"
    )


def navigate(page, current_user):
    st.session_state[
        get_navigation_key(current_user)
    ] = page

    st.rerun()


def render_disabled_card(title, description):
    st.html(f"""
    <div class="rag-disabled">
        <div class="rag-disabled-title">
            🔒 {safe(title)}
        </div>
        <div class="rag-disabled-description">
            {safe(description)}
        </div>
    </div>
    """)


def render_metric(title, value, icon):
    st.html(f"""
    <div class="rag-card">
        <div class="rag-card-title">
            {safe(icon)} {safe(title)}
        </div>
        <div class="rag-card-value">
            {safe(value)}
        </div>
    </div>
    """)


def health_request(backend_url, endpoint):
    try:
        response = requests.get(
            f"{backend_url}{endpoint}",
            timeout=30,
        )

        response.raise_for_status()

        data = response.json()

        if not isinstance(data, dict):
            return None

        return data

    except (requests.RequestException, ValueError):
        return None


# ============================================================
# Sidebar Navigation
# ============================================================

def navigation_button(label, feature, current_user):

    enabled = FEATURES.get(feature, False)

    current_page = st.session_state.get(
        get_navigation_key(current_user),
        "dashboard",
    )

    if st.button(
        label if enabled else f"{label}  🔒",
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
    current_user,
    logout_callback: Callable[[], None],
):

    role = current_user.get("role")

    navigation_key = get_navigation_key(current_user)

    if navigation_key not in st.session_state:
        st.session_state[navigation_key] = "dashboard"

    with st.sidebar:

        st.html("""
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
        """)

        st.divider()

        navigation_button(
            "🏠 Dashboard",
            "dashboard",
            current_user,
        )

        st.markdown("**AI Workspace**")

        for label, feature in COMMON_WORKSPACE:
            navigation_button(
                label,
                feature,
                current_user,
            )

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

        st.divider()

        st.markdown("**Settings**")

        for label, feature in ACCOUNT:
            navigation_button(
                label,
                feature,
                current_user,
            )

        # Logout is always visible.

        if st.button(
            "🚪 Logout",
            key="sidebar_logout",
            use_container_width=True,
        ):
            logout_callback()
            st.stop()

        st.divider()

        email = safe(
            current_user.get("email", "Unknown")
        )

        safe_role = safe(role)

        st.html(f"""
        <div class="rag-profile">
            <strong>👤 {email}</strong><br>
            <span class="rag-badge">
                {safe_role}
            </span>
        </div>
        """)

    return st.session_state[navigation_key]


# ============================================================
# Welcome Banner
# ============================================================

def show_welcome_banner(role):

    role_description = (
        "Admin Dashboard"
        if role == "Admin"
        else "Employee Dashboard"
    )

    st.html(f"""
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
    """)


# ============================================================
# AI Workspace Preview
# ============================================================

def show_ai_workspace_preview():

    st.html("""
    <div class="rag-section-title">
        💬 Ask a question about your documents...
    </div>
    """)

    st.selectbox(
        "Document Collection",
        ["All Collections"],
        disabled=True,
        key="dashboard_collection",
    )

    st.text_area(
        "Your Question",
        placeholder="Type your question here...",
        height=120,
        disabled=True,
        key="dashboard_question",
    )

    col1, col2 = st.columns(2)

    with col1:
        st.button(
            "📎 Attach File",
            disabled=True,
            use_container_width=True,
        )

    with col2:
        st.button(
            "➤ Send",
            disabled=True,
            use_container_width=True,
            type="primary",
        )

    st.caption(
        "🔒 AI Chat and file attachment will be enabled "
        "after backend integration is verified."
    )


# ============================================================
# Admin KPI Cards
# ============================================================

def show_admin_metrics(backend_url):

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

def show_admin_quick_links():

    st.html("""
    <div class="rag-section-title">
        ⚡ Quick Links
    </div>
    """)

    links = [
        ("👥 Manage Users", "user_management"),
        ("🛡️ Manage Roles", "permissions"),
        ("📋 View Audit Logs", "audit_logs"),
        ("📊 Monitoring", "monitoring"),
        ("📈 RAG Evaluation", "rag_evaluation"),
        ("⚙️ Configure Settings", "settings"),
    ]

    for index in range(0, len(links), 2):

        col1, col2 = st.columns(2)

        for column, item in zip(
            (col1, col2),
            links[index:index + 2],
        ):
            label, feature = item

            with column:
                st.button(
                    label,
                    key=f"quick_{feature}",
                    disabled=not FEATURES.get(feature, False),
                    use_container_width=True,
                )


# ============================================================
# System Health
# ============================================================

def show_system_health(backend_url):

    st.html("""
    <div class="rag-section-title">
        🛡️ System Health Overview
    </div>
    """)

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
            st.success("FastAPI: Online")
        else:
            st.error("FastAPI: Unavailable")

    with col2:
        if database_ok:
            st.success("PostgreSQL: Online")
        else:
            st.warning("PostgreSQL: Not verified")

    col3, col4 = st.columns(2)

    with col3:
        render_disabled_card(
            "Vector Database",
            "Health monitoring not enabled.",
        )

    with col4:
        render_disabled_card(
            "Redis / Storage",
            "Health monitoring not enabled.",
        )


# ============================================================
# Admin Lower Panels
# ============================================================

def show_admin_lower_panels():

    col1, col2, col3 = st.columns(3)

    with col1:
        st.html("""
        <div class="rag-section-title">
            👥 Recent Users
        </div>
        """)

        render_disabled_card(
            "Recent Users",
            "User activity reporting is not enabled.",
        )

    with col2:
        st.html("""
        <div class="rag-section-title">
            📊 RAG Evaluation Metrics
        </div>
        """)

        render_disabled_card(
            "Evaluation Metrics",
            "Evaluation metrics are not enabled.",
        )

    with col3:
        st.html("""
        <div class="rag-section-title">
            🕘 Recent Activity
        </div>
        """)

        render_disabled_card(
            "Recent Activity",
            "Activity reporting is not enabled.",
        )


# ============================================================
# Admin Dashboard
# ============================================================

def show_admin_home(backend_url):

    show_welcome_banner("Admin")

    show_admin_metrics(backend_url)

    left, right = st.columns(
        [2, 1],
        gap="medium",
    )

    with left:
        with st.container(border=True):
            show_ai_workspace_preview()

    with right:
        with st.container(border=True):
            show_admin_quick_links()

        with st.container(border=True):
            show_system_health(backend_url)

    show_admin_lower_panels()


# ============================================================
# Employee Dashboard
# ============================================================

def show_employee_home():

    show_welcome_banner("Employee")

    with st.container(border=True):
        show_ai_workspace_preview()


# ============================================================
# My Profile
# ============================================================

def show_profile(current_user):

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
):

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
            show_admin_home(backend_url)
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

    else:
        st.warning(
            "This feature is not enabled."
        )