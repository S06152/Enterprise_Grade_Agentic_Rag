"""
Employee Dashboard for Enterprise Grade Agentic RAG.

Features:
- Employee-only dashboard
- Blue-and-white design
- Employee navigation
- Existing AI workspace integration
- Existing document RBAC integration
- Profile information
- No administrative functionality
"""

import html

import streamlit as st

from src.frontend.main_page import show_main_page
from src.frontend.documents.rbac_page import show_authorized_documents


# ==================================================
# Employee Dashboard Styling
# ==================================================

def apply_employee_dashboard_styles() -> None:
    """Apply Employee Dashboard styling."""

    st.markdown(
        """
        <style>

        /* ==========================================
           Main Application Background
        ========================================== */

        .stApp {
            background: #f1f6ff;
        }

        /* ==========================================
           Main Content
        ========================================== */

        [data-testid="stMainBlockContainer"] {
            max-width: 1600px;
            padding-top: 1rem;
            padding-bottom: 3rem;
        }

        /* ==========================================
           Employee Sidebar
        ========================================== */

        [data-testid="stSidebar"] {
            background: linear-gradient(
                180deg,
                #031c4a 0%,
                #06265c 55%,
                #03183d 100%
            );
        }

        [data-testid="stSidebar"] * {
            color: white;
        }

        [data-testid="stSidebar"] button {
            border-radius: 9px;
            border: 1px solid #24518f;
            background: transparent;
            color: white;
        }

        [data-testid="stSidebar"] button:hover {
            background: #0866ed;
            color: white;
        }

        /* ==========================================
           Welcome Banner
        ========================================== */

        .employee-welcome-banner {
            background: linear-gradient(
                110deg,
                #dcecff 0%,
                #a9cfff 45%,
                #3485f5 100%
            );

            border-radius: 15px;
            padding: 28px 32px;
            margin-bottom: 20px;
            border: 1px solid #bdd8ff;
        }

        .employee-welcome-title {
            font-size: 28px;
            font-weight: 800;
            color: #061e61;
            margin-bottom: 8px;
        }

        .employee-welcome-description {
            font-size: 16px;
            font-weight: 500;
            color: #153b7c;
        }

        /* ==========================================
           Dashboard Cards
        ========================================== */

        .employee-dashboard-card {
            background: white;
            border: 1px solid #d7e5ff;
            border-radius: 14px;
            padding: 22px;
            margin-bottom: 18px;

            box-shadow:
                0 4px 14px rgba(20, 70, 140, 0.07);
        }

        .employee-section-title {
            color: #071e58;
            font-size: 22px;
            font-weight: 750;
            margin-bottom: 12px;
        }

        /* ==========================================
           Buttons
        ========================================== */

        .stButton button[kind="primary"] {
            background: #0866ed;
            color: white;
            border-radius: 9px;
            border: none;
        }

        .stButton button[kind="primary"]:hover {
            background: #034fbf;
            color: white;
        }

        /* ==========================================
           Text Areas
        ========================================== */

        [data-testid="stTextArea"] textarea {
            border-radius: 12px;
            border: 1px solid #bcd4ff;
        }

        /* ==========================================
           Responsive Layout
        ========================================== */

        @media (max-width: 768px) {

            .employee-welcome-title {
                font-size: 22px;
            }

            .employee-welcome-banner {
                padding: 18px;
            }

            .employee-dashboard-card {
                padding: 15px;
            }
        }

        </style>
        """,
        unsafe_allow_html=True,
    )


# ==================================================
# Employee Sidebar
# ==================================================

def show_employee_sidebar(
    current_user: dict,
) -> str:
    """Display Employee navigation."""

    if "employee_navigation" not in st.session_state:
        st.session_state["employee_navigation"] = "Dashboard"

    with st.sidebar:

        st.markdown("## 🤖 Enterprise Grade")
        st.markdown("### Agentic RAG")

        st.caption(
            "Intelligent Search. Trusted Answers."
        )

        st.divider()

        navigation = st.radio(
            "Employee Navigation",
            options=[
                "Dashboard",
                "New Chat",
                "Chat History",
                "My Documents",
                "Upload Documents",
                "My Profile",
                "Settings",
            ],
            key="employee_navigation",
            label_visibility="collapsed",
        )

        st.divider()

        st.caption("SIGNED IN")

        st.write(
            current_user.get(
                "email",
                "Unknown",
            )
        )

        st.success("Employee")

    return navigation


# ==================================================
# Employee Welcome Banner
# ==================================================

def show_employee_welcome(
    current_user: dict,
) -> None:
    """Display the Employee welcome banner."""

    email = html.escape(
        str(current_user.get("email", "Employee"))
    )

    st.markdown(
        """
        <div class="employee-welcome-banner">

            <div class="employee-welcome-title">
                🤖 Welcome to Enterprise Grade Agentic RAG
            </div>

            <div class="employee-welcome-description">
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
# Employee Dashboard Home
# ==================================================

def show_employee_home(
    current_user: dict,
) -> None:
    """Display the Employee dashboard landing page."""

    show_employee_welcome(
        current_user=current_user,
    )

    st.markdown(
        '<div class="employee-section-title">'
        '💬 Ask a question about your documents'
        '</div>',
        unsafe_allow_html=True,
    )

    st.info(
        "Use the AI Workspace to ask questions "
        "about documents you are authorized to access."
    )

    if st.button(
        "💬 Open AI Workspace",
        key="employee_open_workspace",
        type="primary",
        use_container_width=True,
    ):

        st.session_state["employee_navigation"] = (
            "New Chat"
        )

        st.rerun()

    st.divider()

    col1, col2 = st.columns(2)

    with col1:

        if st.button(
            "📄 My Documents",
            key="employee_home_documents",
            use_container_width=True,
        ):

            st.session_state["employee_navigation"] = (
                "My Documents"
            )

            st.rerun()

    with col2:

        if st.button(
            "🕘 Chat History",
            key="employee_home_history",
            use_container_width=True,
        ):

            st.session_state["employee_navigation"] = (
                "Chat History"
            )

            st.rerun()


# ==================================================
# Employee Chat History
# ==================================================

def show_employee_chat_history() -> None:
    """Display the chat-history placeholder."""

    st.subheader("🕘 Chat History")

    st.info(
        "Chat history will become available when "
        "persistent conversation storage is implemented."
    )


# ==================================================
# Employee Upload Documents
# ==================================================

def show_employee_upload_documents() -> None:
    """Display the document-upload placeholder."""

    st.subheader("📤 Upload Documents")

    st.info(
        "Secure document upload will become available "
        "when the document-ingestion backend is implemented."
    )


# ==================================================
# Employee Profile
# ==================================================

def show_employee_profile(
    current_user: dict,
) -> None:
    """Display authenticated Employee information."""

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

    st.write(
        "**Account Status:**",
        (
            "Active"
            if current_user.get("is_active")
            else "Inactive"
        ),
    )

    st.info(
        "Use the profile icon in the top-right corner "
        "to change your password or log out."
    )


# ==================================================
# Employee Settings
# ==================================================

def show_employee_settings() -> None:
    """Display Employee settings."""

    st.subheader("⚙️ Settings")

    st.info(
        "Additional user preferences will be "
        "implemented in future phases."
    )


# ==================================================
# Main Employee Dashboard
# ==================================================

def show_employee_dashboard(
    backend_url: str,
    access_token: str,
    current_user: dict,
) -> None:
    """
    Display the Employee Dashboard.

    Requires an authenticated Employee account.
    """

    # ==================================================
    # Role Validation
    # ==================================================

    if current_user.get("role") != "Employee":

        st.error(
            "Employee access is required."
        )

        st.stop()

    # ==================================================
    # Apply Styling
    # ==================================================

    apply_employee_dashboard_styles()

    # ==================================================
    # Sidebar Navigation
    # ==================================================

    navigation = show_employee_sidebar(
        current_user=current_user,
    )

    # ==================================================
    # Dashboard Home
    # ==================================================

    if navigation == "Dashboard":

        show_employee_home(
            current_user=current_user,
        )

    # ==================================================
    # AI Workspace
    # ==================================================

    elif navigation == "New Chat":

        show_main_page(
            backend_url=backend_url,
            current_user=current_user,
        )

    # ==================================================
    # Chat History
    # ==================================================

    elif navigation == "Chat History":

        show_employee_chat_history()

    # ==================================================
    # My Documents
    # ==================================================

    elif navigation == "My Documents":

        show_authorized_documents(
            backend_url=backend_url,
            access_token=access_token,
        )

    # ==================================================
    # Upload Documents
    # ==================================================

    elif navigation == "Upload Documents":

        show_employee_upload_documents()

    # ==================================================
    # My Profile
    # ==================================================

    elif navigation == "My Profile":

        show_employee_profile(
            current_user=current_user,
        )

    # ==================================================
    # Settings
    # ==================================================

    elif navigation == "Settings":

        show_employee_settings()