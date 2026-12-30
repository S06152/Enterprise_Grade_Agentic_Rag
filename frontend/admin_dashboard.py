"""
Enterprise Grade Agentic RAG
Unified Admin and Employee Dashboard.
"""

import html
from typing import Callable

import requests
import streamlit as st

from dashboard_styles import apply_dashboard_styles
from change_password import show_change_password
from rbac_page import show_authorized_documents


# ============================================================
# FEATURE CONFIGURATION
# ============================================================

FEATURES = {
    "dashboard": True,
    "my_documents": True,
    "my_profile": True,
    "change_password": True,
    "system_health": True,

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
# HELPERS
# ============================================================

def safe(value):
    return html.escape(str(value))


def navigation_key(user):
    return f"dashboard_navigation_{user.get('id', 'unknown')}"


def get_health(backend_url, endpoint):

    try:
        response = requests.get(
            f"{backend_url}{endpoint}",
            timeout=20,
        )

        response.raise_for_status()

        data = response.json()

        return data if isinstance(data, dict) else {}

    except (requests.RequestException, ValueError):
        return {}


def backend_online(backend_url):

    data = get_health(
        backend_url,
        "/health",
    )

    return data.get("status") in ("healthy", "ok")


def database_online(backend_url):

    data = get_health(
        backend_url,
        "/api/v1/database/health",
    )

    return data.get("connected") is True


# ============================================================
# SIDEBAR
# ============================================================

def show_sidebar(
    user,
    logout_callback: Callable[[], None],
):

    key = navigation_key(user)

    if key not in st.session_state:
        st.session_state[key] = "dashboard"

    with st.sidebar:

        st.html("""
        <div class="rag-brand">
            <div class="rag-logo">🤖</div>
            <div class="rag-brand-title">
                Enterprise Grade<br>Agentic RAG
            </div>
            <div class="rag-brand-subtitle">
                Intelligent Search. Trusted Answers.
            </div>
        </div>
        """)

        st.divider()

        def nav(label, feature):

            enabled = FEATURES.get(feature, False)

            if st.button(
                label if enabled else f"{label} 🔒",
                key=f"nav_{feature}",
                disabled=not enabled,
                use_container_width=True,
                type=(
                    "primary"
                    if st.session_state[key] == feature
                    and enabled
                    else "secondary"
                ),
            ):
                st.session_state[key] = feature
                st.rerun()

        nav("🏠 Dashboard", "dashboard")

        st.markdown("**AI Workspace**")

        for label, feature in COMMON_WORKSPACE:
            nav(label, feature)

        if user.get("role") == "Admin":

            st.markdown("**Administration**")

            for label, feature in ADMINISTRATION:
                nav(label, feature)

            st.markdown("**Monitoring & Evaluation**")

            for label, feature in MONITORING:
                nav(label, feature)

        st.divider()

        st.markdown("**Settings**")

        for label, feature in ACCOUNT:
            nav(label, feature)

        if st.button(
            "🚪 Logout",
            key="dashboard_logout",
            use_container_width=True,
        ):
            logout_callback()

        st.divider()

        email = safe(user.get("email", "Unknown"))
        role = safe(user.get("role", "Unknown"))

        st.html(f"""
        <div class="rag-profile">
            <strong>👤 {email}</strong><br>
            <span class="rag-badge">{role}</span>
        </div>
        """)

    return st.session_state[key]


# ============================================================
# HTML COMPONENTS
# ============================================================

def toolbar_html(online):

    status = (
        "● System Online"
        if online
        else "● System Unavailable"
    )

    return f"""
    <div class="rag-toolbar">
        <div class="rag-toolbar-title">☰</div>
        <div class="rag-online">{status}</div>
    </div>
    """


def hero_html(role):

    return f"""
    <div class="rag-hero">
        <div class="rag-hero-robot">🤖</div>

        <div class="rag-hero-text">
            <div class="rag-hero-title">
                Welcome to Enterprise Grade Agentic RAG
            </div>

            <div class="rag-hero-subtitle">
                Ask questions, explore documents
                and get intelligent answers.
            </div>
        </div>

        <div class="rag-hero-role">
            🛡️ {safe(role)} Dashboard
        </div>
    </div>
    """


def kpi_html(icon, title, value):

    return f"""
    <div class="rag-panel rag-kpi">
        <div class="rag-kpi-icon">{safe(icon)}</div>

        <div>
            <div class="rag-kpi-value">
                {safe(value)}
            </div>

            <div class="rag-kpi-label">
                {safe(title)}
            </div>
        </div>
    </div>
    """


def workspace_html(employee=False):

    css_class = (
        "rag-employee-workspace"
        if employee
        else "rag-workspace"
    )

    return f"""
    <section class="rag-panel {css_class}">

        <div class="rag-panel-heading">
            💬 Ask a question about your documents...
        </div>

        <div class="rag-question-row">

            <div class="rag-fake-control">
                All Collections ▾
            </div>

            <div class="rag-fake-control rag-fake-button">
                📎 Attach File 🔒
            </div>

            <div class="rag-fake-control rag-fake-button">
                ➤ Send 🔒
            </div>

        </div>

        <div class="rag-fake-control rag-fake-textarea">
            Type your question here...
        </div>

        <div class="rag-workspace-note">
            🔒 AI Chat will be enabled after verification.
        </div>

    </section>
    """


def quick_links_html():

    links = [
        "👥 Manage Users",
        "🛡️ Manage Roles",
        "📋 Audit Logs",
        "📊 Monitoring",
        "📈 RAG Evaluation",
        "⚙️ Settings",
    ]

    items = "".join(
        f'<div class="rag-quick-item">🔒 {safe(item)}</div>'
        for item in links
    )

    return f"""
    <section class="rag-panel rag-quick-links">

        <div class="rag-panel-heading">
            ⚡ Quick Links
        </div>

        <div class="rag-quick-grid">
            {items}
        </div>

    </section>
    """


def health_html(api_ok, db_ok):

    api_status = "Online" if api_ok else "Unavailable"
    db_status = "Online" if db_ok else "Unverified"

    return f"""
    <section class="rag-panel rag-health">

        <div class="rag-panel-heading">
            🛡️ System Health Overview
        </div>

        <div class="rag-health-grid">

            <div class="rag-health-item">
                FastAPI<br>{api_status}
            </div>

            <div class="rag-health-item">
                PostgreSQL<br>{db_status}
            </div>

            <div class="rag-health-item disabled">
                🔒 Vector DB<br>Not enabled
            </div>

            <div class="rag-health-item disabled">
                🔒 Redis<br>Not enabled
            </div>

        </div>

    </section>
    """


def bottom_panel_html(title, description):

    return f"""
    <section class="rag-panel rag-bottom">

        <div class="rag-panel-heading">
            {safe(title)}
        </div>

        <div class="rag-placeholder">
            🔒 {safe(description)}
        </div>

    </section>
    """


# ============================================================
# ADMIN DASHBOARD
# ============================================================

def show_admin_dashboard(backend_url):

    api_ok = backend_online(backend_url)
    db_ok = database_online(backend_url)

    content = "".join([
        toolbar_html(api_ok),

        hero_html("Admin"),

        kpi_html(
            "📄",
            "Total Documents",
            "Not available",
        ),

        kpi_html(
            "✅",
            "Indexed Documents",
            "Not available",
        ),

        kpi_html(
            "⚡",
            "AI Responses",
            "Not available",
        ),

        kpi_html(
            "🛡️",
            "System Health",
            "Online" if api_ok and db_ok else "Check required",
        ),

        workspace_html(),

        '<div class="rag-side-panels">',
        quick_links_html(),
        health_html(api_ok, db_ok),
        '</div>',

        bottom_panel_html(
            "👥 Recent Users",
            "User reporting is not enabled.",
        ),

        bottom_panel_html(
            "📊 RAG Evaluation Metrics",
            "Evaluation metrics are not enabled.",
        ),

        bottom_panel_html(
            "🕘 Recent Activity",
            "Activity reporting is not enabled.",
        ),
    ])

    st.html(
        f'<div class="rag-dashboard">{content}</div>'
    )


# ============================================================
# EMPLOYEE DASHBOARD
# ============================================================

def show_employee_dashboard(backend_url):

    api_ok = backend_online(backend_url)

    content = "".join([
        toolbar_html(api_ok),
        hero_html("Employee"),
        workspace_html(employee=True),
    ])

    st.html(
        f'<div class="rag-dashboard">{content}</div>'
    )


# ============================================================
# PROFILE
# ============================================================

def show_profile(user):

    st.subheader("👤 My Profile")

    st.write("**Email:**", user.get("email", "Unknown"))
    st.write("**User ID:**", user.get("id", "Unknown"))
    st.write("**Role:**", user.get("role", "Unknown"))


# ============================================================
# SYSTEM HEALTH PAGE
# ============================================================

def show_health_page(backend_url):

    api_ok = backend_online(backend_url)
    db_ok = database_online(backend_url)

    st.subheader("🛡️ System Health")

    if api_ok:
        st.success("FastAPI Online")
    else:
        st.error("FastAPI Unavailable")

    if db_ok:
        st.success("PostgreSQL Online")
    else:
        st.warning("PostgreSQL Unverified")


# ============================================================
# MAIN DASHBOARD ROUTING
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
        current_user,
        logout_callback,
    )

    if navigation == "dashboard":

        if role == "Admin":
            show_admin_dashboard(backend_url)
        else:
            show_employee_dashboard(backend_url)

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

        show_health_page(backend_url)

    else:

        st.warning(
            "This feature is not enabled."
        )