"""
Unified Admin and Employee Dashboard.

Enterprise Grade Agentic RAG Platform.

Features:
- Role-based dashboard navigation
- Compact responsive layout
- Disabled navigation for unfinished features
- RBAC document integration
- User profile
- Change password
- Secure logout callback
- Admin system health monitoring
"""

import html
from typing import Callable

import requests
import streamlit as st
from src.frontend.documents.document_upload import show_document_upload
from src.frontend.styles.dashboard_styles import apply_dashboard_styles
from src.frontend.password_management.change_password import show_change_password
from src.frontend.documents.rbac_page import show_authorized_documents


# ============================================================
# FEATURE CONFIGURATION
# ============================================================

FEATURES = {
    "dashboard": True,
    "my_documents": True,
    "my_profile": True,
    "change_password": True,
    "logout": True,
    "system_health": True,

    # Disabled until implementation and verification
    "new_chat": False,
    "chat_history": False,
    "upload_documents": True,
    "user_management": False,
    "permissions": False,
    "audit_logs": False,
    "rag_evaluation": False,
    "monitoring": False,
    "agent_traces": False,
    "settings": False,
}


# ============================================================
# NAVIGATION DEFINITIONS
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
# HELPERS
# ============================================================

def safe(value) -> str:
    return html.escape(str(value))


def get_navigation_key(current_user: dict) -> str:
    return (
        f"dashboard_navigation_"
        f"{current_user.get('id', 'unknown')}"
    )


def navigate(
    page: str,
    current_user: dict,
) -> None:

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
# SIDEBAR
# ============================================================

def navigation_button(
    label: str,
    feature: str,
    current_user: dict,
) -> None:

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


def show_employee_sidebar(
    current_user: dict,
    logout_callback: Callable[[], None],
) -> str:
    """Display the simplified Employee sidebar. Admin navigation is untouched."""

    navigation_key = get_navigation_key(current_user)

    if navigation_key not in st.session_state:
        st.session_state[navigation_key] = "dashboard"

    # Employee-only compact sidebar styling. These selectors are scoped to
    # the employee sidebar so the approved Admin dashboard remains unchanged.
    st.html(
        """
        <style>
        [data-testid="stSidebar"] .employee-brand {
            text-align: center; padding: 18px 5px 14px;
        }
        [data-testid="stSidebar"] .employee-brand-icon {
            font-size: 34px; line-height: 1.1; margin-bottom: 7px;
        }
        [data-testid="stSidebar"] .employee-brand-title {
            color: #fff; font-size: 16px; font-weight: 800;
            line-height: 1.2;
        }
        [data-testid="stSidebar"] .employee-brand-subtitle {
            color: #c5d8f5; font-size: 10px; margin-top: 6px;
        }
        [data-testid="stSidebar"] .employee-nav-heading {
            color: #fff; font-size: 12px; font-weight: 800;
            padding: 9px 3px 4px; margin-top: 3px;
        }
        [data-testid="stSidebar"] .employee-account {
            margin-top: 14px; padding: 10px 8px;
            border: 1px solid rgba(255,255,255,.16);
            border-radius: 9px; background: rgba(255,255,255,.07);
        }
        [data-testid="stSidebar"] .employee-account-email {
            color: #fff; font-size: 10px; font-weight: 700;
            overflow-wrap: anywhere;
        }
        [data-testid="stSidebar"] .employee-account-role {
            display: inline-block; margin-top: 5px; padding: 3px 8px;
            border-radius: 12px; background: #0866f5;
            color: #fff; font-size: 10px;
        }
        </style>
        """
    )

    with st.sidebar:
        st.html(
            """
            <div class="employee-brand">
                <div class="employee-brand-icon">🤖</div>
                <div class="employee-brand-title">
                    Enterprise Grade<br>Agentic RAG
                </div>
                <div class="employee-brand-subtitle">
                    Intelligent Search. Trusted Answers.
                </div>
            </div>
            """
        )

        st.divider()
        st.html('<div class="employee-nav-heading">AI Workspace</div>')

        for label, feature in COMMON_WORKSPACE:
            navigation_button(label, feature, current_user)

        st.divider()
        st.html('<div class="employee-nav-heading">Settings</div>')

        for label, feature in ACCOUNT:
            navigation_button(label, feature, current_user)

        if st.button(
            "🚪 Logout",
            key="sidebar_logout",
            use_container_width=True,
        ):
            logout_callback()

        email = safe(current_user.get("email", "Unknown"))
        st.html(
            f"""
            <div class="employee-account">
                <div class="employee-account-email">{email}</div>
                <span class="employee-account-role">Employee</span>
            </div>
            """
        )

    return st.session_state[navigation_key]


def show_sidebar(
    current_user: dict,
    logout_callback: Callable[[], None],
) -> str:

    role = current_user.get("role")

    if role == "Employee":
        return show_employee_sidebar(current_user, logout_callback)

    navigation_key = get_navigation_key(current_user)

    if navigation_key not in st.session_state:
        st.session_state[navigation_key] = "dashboard"

    with st.sidebar:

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

        navigation_button(
            "🏠 Dashboard",
            "dashboard",
            current_user,
        )

        st.html('<div class="rag-sidebar-section">AI Workspace</div>')

        for label, feature in COMMON_WORKSPACE:
            navigation_button(
                label,
                feature,
                current_user,
            )

        if role == "Admin":

            st.html('<div class="rag-sidebar-section">Administration</div>')

            for label, feature in ADMINISTRATION:
                navigation_button(
                    label,
                    feature,
                    current_user,
                )

            st.html('<div class="rag-sidebar-section">Monitoring &amp; Evaluation</div>')

            for label, feature in MONITORING:
                navigation_button(
                    label,
                    feature,
                    current_user,
                )

        st.divider()

        st.html('<div class="rag-sidebar-section">Settings</div>')

        for label, feature in ACCOUNT:
            navigation_button(
                label,
                feature,
                current_user,
            )

        if st.button(
            "🚪 Logout",
            key="sidebar_logout",
            use_container_width=True,
        ):
            logout_callback()

        st.divider()

        email = safe(
            current_user.get("email", "Unknown")
        )

        safe_role = safe(role)

        st.html(
            f"""
            <div class="rag-profile">
                <div class="rag-profile-avatar">👤</div>
                <div class="rag-profile-details">
                    <span class="rag-profile-email">{email}</span>
                    <span class="rag-profile-role">{safe_role}</span>
                </div>
            </div>
            """
        )

    return st.session_state[navigation_key]


# ============================================================
# WELCOME BANNER
# ============================================================

def show_welcome_banner(
    role: str,
) -> None:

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
# AI WORKSPACE PREVIEW
# ============================================================

def show_ai_workspace_preview(
    role: str,
) -> None:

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

    question_height = (
        90 if role == "Admin" else 220
    )

    st.text_area(
        "Your Question",
        placeholder="Type your question here...",
        height=question_height,
        disabled=True,
        key="dashboard_question",
        label_visibility="collapsed",
    )

    st.caption(
        "🔒 AI Chat will be enabled after verification."
    )


# ============================================================
# ADMIN KPI CARDS
# ============================================================

def apply_admin_home_styles() -> None:
    """Apply styles exclusive to the Admin dashboard home page."""
    st.html("""
    <style>
    .admin-topbar{display:flex;justify-content:flex-end;align-items:center;gap:12px;margin:-4px 0 7px;color:#17386e;font-size:11px}
    .admin-status{display:inline-flex;align-items:center;gap:6px;padding:5px 11px;border-radius:18px;background:#dcf8ec;color:#087a4b;font-weight:750}
    .admin-dot{width:7px;height:7px;border-radius:50%;background:#16a66a;display:inline-block}
    .admin-welcome{display:flex;align-items:center;gap:16px;min-height:104px;padding:13px 20px;margin-bottom:8px;border:1px solid #b9d5ff;border-radius:13px;background:linear-gradient(110deg,#d8eaff 0%,#a9ceff 48%,#3988f4 100%);box-shadow:0 2px 7px rgba(28,83,157,.07)}
    .admin-robot{flex:0 0 76px;text-align:center;font-size:59px;line-height:1}
    .admin-welcome-title{color:#071e5c;font-size:clamp(17px,1.6vw,23px);font-weight:850;line-height:1.2}
    .admin-welcome-subtitle{color:#173c7a;font-size:12px;margin-top:6px}
    .admin-role-chip{margin-left:auto;min-width:165px;max-width:205px;padding:10px 13px;border:1px solid rgba(255,255,255,.75);border-radius:10px;background:rgba(255,255,255,.84);color:#0b2864}
    .admin-role-chip strong{display:block;font-size:13px;margin-bottom:4px}
    .admin-role-chip span{font-size:10px;line-height:1.3}
    .admin-kpi{min-height:72px;padding:10px 12px;border:1px solid #d8e5f7;border-radius:10px;background:#fff;box-shadow:0 2px 7px rgba(24,67,126,.055)}
    .admin-kpi-label{color:#52688d;font-size:11px;font-weight:650}
    .admin-kpi-value{color:#09245d;font-size:18px;font-weight:850;margin-top:7px}
    .admin-heading{color:#09245d;font-size:14px;font-weight:800;margin:0 0 8px}
    .admin-mini{border:1px solid #dce7f7;border-radius:8px;background:#f9fbff;padding:8px;min-height:45px}
    .admin-mini-title{color:#334d78;font-size:10px;font-weight:750}
    .admin-mini-desc{color:#7a8ba8;font-size:9px;margin-top:3px}
    .admin-health{border:1px solid #d9eee5;border-radius:8px;background:#f0fbf6;padding:8px 3px;text-align:center;color:#08764b;font-size:10px;font-weight:750}
    .admin-health small{display:block;color:#527967;font-size:9px;margin-top:3px}
    .admin-suggestion{border:1px solid #d7e5fb;border-radius:18px;background:#edf4ff;color:#16458e;text-align:center;padding:6px 5px;font-size:9px;font-weight:650}
    @media(max-width:900px){.admin-robot{flex-basis:48px;font-size:40px}.admin-role-chip{display:none}.admin-welcome{padding:11px;gap:9px}}
    </style>
    """)


def show_admin_topbar(backend_url: str) -> None:
    """Show system status based on the live backend health endpoint."""
    backend = health_request(backend_url, "/health")
    online = bool(backend and backend.get("status") in ("healthy", "ok"))
    label = "System Online" if online else "System Check Required"
    st.html(f"""
    <div class="admin-topbar">
      <span class="admin-status"><span class="admin-dot"></span>{safe(label)}</span>
      <span>♧</span><span>👤</span>
    </div>
    """)


def show_admin_welcome_banner() -> None:
    """Render the reference-style Admin welcome banner."""
    st.html("""
    <div class="admin-welcome">
      <div class="admin-robot">🤖</div>
      <div>
        <div class="admin-welcome-title">Welcome to Enterprise Grade Agentic RAG</div>
        <div class="admin-welcome-subtitle">Ask questions, explore documents and get intelligent answers.</div>
      </div>
      <div class="admin-role-chip">
        <strong>🛡️ Admin Dashboard</strong>
        <span>Manage the platform and monitor system performance.</span>
      </div>
    </div>
    """)


def show_admin_metrics(backend_url: str) -> None:
    """Show known health status; document and response counts remain unavailable."""
    backend = health_request(backend_url, "/health")
    database = health_request(backend_url, "/api/v1/database/health")
    backend_ok = bool(backend and backend.get("status") in ("healthy", "ok"))
    database_ok = bool(database and database.get("connected") is True)
    cards = [
        ("📄", "Total Documents", "Not available"),
        ("✅", "Indexed Documents", "Not available"),
        ("⚡", "AI Responses", "Not available"),
        ("🛡️", "System Health", "System Healthy" if backend_ok and database_ok else "Check Required"),
    ]
    columns = st.columns(4, gap="small")
    for column, (icon, title, value) in zip(columns, cards):
        with column:
            st.html(f"""
            <div class="admin-kpi">
              <div class="admin-kpi-label">{safe(icon)} {safe(title)}</div>
              <div class="admin-kpi-value">{safe(value)}</div>
            </div>
            """)


def show_admin_quick_links(current_user: dict) -> None:
    """Show admin shortcuts while keeping unfinished features disabled."""
    st.html('<div class="admin-heading">⚡ Quick Links</div>')
    links = [
        ("👥 Manage Users", "user_management"),
        ("🛡️ Manage Roles", "permissions"),
        ("📋 View Audit Logs", "audit_logs"),
        ("📊 System Monitoring", "monitoring"),
        ("📈 RAG Evaluation", "rag_evaluation"),
        ("⚙️ Configure Settings", "settings"),
    ]
    for index in range(0, len(links), 3):
        columns = st.columns(3, gap="small")
        for column, (label, feature) in zip(columns, links[index:index + 3]):
            enabled = FEATURES.get(feature, False)
            with column:
                if st.button(
                    label if enabled else f"{label} 🔒",
                    key=f"quick_{feature}",
                    disabled=not enabled,
                    use_container_width=True,
                ):
                    navigate(feature, current_user)


def show_system_health(backend_url: str) -> None:
    """Show live FastAPI/PostgreSQL status and mark unmonitored services."""
    backend = health_request(backend_url, "/health")
    database = health_request(backend_url, "/api/v1/database/health")
    backend_ok = bool(backend and backend.get("status") in ("healthy", "ok"))
    database_ok = bool(database and database.get("connected") is True)
    st.html('<div class="admin-heading">🛡️ System Health Overview</div>')
    columns = st.columns(4, gap="small")
    services = [
        ("FastAPI", "Online" if backend_ok else "Unavailable", backend_ok),
        ("PostgreSQL", "Online" if database_ok else "Unverified", database_ok),
        ("Vector DB", "Not monitored", False),
        ("Redis", "Not monitored", False),
    ]
    for column, (name, state, live) in zip(columns, services):
        with column:
            if live:
                st.html(f'<div class="admin-health">● {safe(name)}<small>{safe(state)}</small></div>')
            else:
                st.html(f'<div class="admin-mini"><div class="admin-mini-title">🔒 {safe(name)}</div><div class="admin-mini-desc">{safe(state)}</div></div>')


def show_admin_lower_panels() -> None:
    """Display disabled reporting panels until their backend features exist."""
    panels = [
        ("👥 Recent Users", "User activity reporting is not enabled."),
        ("📊 RAG Evaluation Metrics", "Evaluation metrics are not enabled."),
        ("🕘 Recent Activity", "Activity reporting is not enabled."),
    ]
    columns = st.columns(3, gap="small")
    for column, (heading, description) in zip(columns, panels):
        with column:
            with st.container(border=True):
                st.html(f'<div class="admin-heading">{safe(heading)}</div>')
                st.html(f'<div class="admin-mini"><div class="admin-mini-title">🔒 Not available yet</div><div class="admin-mini-desc">{safe(description)}</div></div>')


def show_admin_ai_workspace() -> None:
    """Show the disabled AI workspace preview without changing chat implementation."""
    st.html('<div class="admin-heading">💬 Ask a question about your documents...</div>')
    col1, col2, col3 = st.columns([3, 1, 1], gap="small")
    with col1:
        st.selectbox(
            "Document Collection", ["All Collections"],
            disabled=True, key="admin_dashboard_collection",
            label_visibility="collapsed",
        )
    with col2:
        st.button("📎 Attach File", disabled=True, use_container_width=True, key="admin_dashboard_attach")
    with col3:
        st.button("➤ Send", disabled=True, use_container_width=True, type="primary", key="admin_dashboard_send")
    st.text_area(
        "Your Question", placeholder="Type your question here...",
        height=75, disabled=True, key="admin_dashboard_question",
        label_visibility="collapsed",
    )
    prompt_columns = st.columns(4, gap="small")
    prompts = ["💡 Try asking:", "Summarize company policy", "Find HR guidelines", "What is our leave policy?"]
    for column, prompt in zip(prompt_columns, prompts):
        with column:
            st.html(f'<div class="admin-suggestion">{safe(prompt)}</div>')


def show_admin_home(backend_url: str, current_user: dict) -> None:
    """Display the Admin home page in the approved reference layout."""
    apply_admin_home_styles()
    show_admin_topbar(backend_url)
    show_admin_welcome_banner()
    show_admin_metrics(backend_url)

    left, right = st.columns([2.05, 1], gap="small")
    with left:
        with st.container(border=True):
            show_admin_ai_workspace()
    with right:
        with st.container(border=True):
            show_admin_quick_links(current_user)
            st.divider()
            show_system_health(backend_url)

    show_admin_lower_panels()


# ============================================================
# EMPLOYEE DASHBOARD
# ============================================================

def show_employee_home() -> None:
    """Display a minimal Employee landing page: heading and query workspace only.

    Query controls remain disabled because the current project marks the chat
    feature as not yet implemented. This preserves existing feature behavior.
    """

    st.html(
        """
        <style>
        .employee-page-heading {
            color: #071e5c; font-size: clamp(22px, 2vw, 30px);
            font-weight: 850; line-height: 1.2; margin: 8px 0 7px;
        }
        .employee-page-subheading {
            color: #45618c; font-size: 13px; margin-bottom: 22px;
        }
        .employee-query-card {
            background: #fff; border: 1px solid #d6e4fc;
            border-radius: 14px; padding: 20px 22px;
            box-shadow: 0 3px 12px rgba(20,70,140,.055);
        }
        .employee-query-title {
            color: #09245d; font-size: 18px; font-weight: 800;
            margin-bottom: 14px;
        }
        .employee-query-note {
            color: #7183a2; font-size: 11px; margin-top: 8px;
        }
        @media(max-width: 768px) {
            .employee-query-card { padding: 14px; }
            .employee-query-title { font-size: 16px; }
        }
        </style>
        <div class="employee-page-heading">
            Welcome to Enterprise Grade Agentic RAG
        </div>
        <div class="employee-page-subheading">
            Ask questions, explore your authorized documents, and get intelligent answers.
        </div>
        <div class="employee-query-card">
            <div class="employee-query-title">
                💬 Ask a question about your documents
            </div>
        </div>
        """
    )

    col_collection, col_attach, col_send = st.columns(
        [3.2, 1, 1], gap="small"
    )
    with col_collection:
        st.selectbox(
            "Document Collection",
            options=["My Documents"],
            disabled=True,
            key="employee_home_collection",
            label_visibility="collapsed",
        )
    with col_attach:
        st.button(
            "📎 Attach File",
            disabled=True,
            use_container_width=True,
            key="employee_home_attach",
        )
    with col_send:
        st.button(
            "➤ Send",
            disabled=True,
            use_container_width=True,
            type="primary",
            key="employee_home_send",
        )

    st.text_area(
        "Your question",
        placeholder="Type your question here...",
        height=190,
        disabled=True,
        key="employee_home_question",
        label_visibility="collapsed",
    )
    st.caption(
        "🔒 AI chat is currently disabled because query-processing integration has not yet been implemented."
    )


# ============================================================
# MY PROFILE
# ============================================================

def show_profile(
    current_user: dict,
) -> None:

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
# MAIN ROLE DASHBOARD
# ============================================================

def show_role_dashboard(
    backend_url: str,
    access_token: str,
    current_user: dict,
    logout_callback: Callable[[], None],
) -> None:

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
    
    elif navigation == "upload_documents":

        show_document_upload(
            backend_url=backend_url,
            access_token=access_token,
            current_user=current_user,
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