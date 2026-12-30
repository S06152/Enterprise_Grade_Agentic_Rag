import streamlit as st


def apply_dashboard_styles() -> None:
    """
    Apply compact, responsive dashboard styling.

    Designed for:
    - Admin Dashboard
    - Employee Dashboard
    - Streamlit Community Cloud
    """

    st.html(
        """
        <style>

        /* ==========================================
           GLOBAL APPLICATION
        ========================================== */

        .stApp {
            background: #f1f6ff;
            font-size: 13px;
        }

        /* Keep dashboard below Streamlit toolbar */

        [data-testid="stMainBlockContainer"] {
            max-width: 100% !important;
            padding: 1rem 0.8rem 1rem !important;
        }

        [data-testid="stMain"] {
            overflow-x: hidden;
        }

        [data-testid="stVerticalBlock"] {
            gap: 0.45rem;
        }

        [data-testid="stHorizontalBlock"] {
            gap: 0.6rem;
        }

        /* ==========================================
           SIDEBAR
        ========================================== */

        [data-testid="stSidebar"] {
            width: 240px !important;
            min-width: 240px !important;

            background: linear-gradient(
                180deg,
                #031b48 0%,
                #06275d 60%,
                #031737 100%
            );
        }

        [data-testid="stSidebar"] > div {
            width: 240px !important;
        }

        [data-testid="stSidebar"] * {
            color: white;
        }

        [data-testid="stSidebarContent"] {
            padding: 0.45rem 0.75rem;
        }

        [data-testid="stSidebar"]
        [data-testid="stVerticalBlock"] {
            gap: 0.12rem;
        }

        [data-testid="stSidebar"] hr {
            margin: 0.35rem 0;
        }

        [data-testid="stSidebar"] p {
            font-size: 12px;
            margin: 0;
        }

        [data-testid="stSidebar"] button {
            width: 100%;
            min-height: 31px;
            height: 31px;
            padding: 3px 9px;
            border-radius: 7px;
            text-align: left;
            justify-content: flex-start;
            font-size: 12px;
        }

        [data-testid="stSidebar"]
        button[kind="secondary"] {
            background: transparent;
            border: none;
            color: white;
        }

        [data-testid="stSidebar"]
        button[kind="secondary"]:hover {
            background: #075bd3;
            color: white;
        }

        [data-testid="stSidebar"]
        button[kind="primary"] {
            background: #0866f5;
            color: white;
            border: none;
        }

        [data-testid="stSidebar"] button:disabled {
            opacity: 0.45;
            background: transparent;
        }

        /* ==========================================
           BRANDING
        ========================================== */

        .rag-brand {
            text-align: center;
            padding: 5px 0 10px;
        }

        .rag-logo {
            font-size: 35px;
            line-height: 1;
        }

        .rag-brand-title {
            color: white;
            font-size: 16px;
            font-weight: 800;
            line-height: 1.2;
            margin-top: 5px;
        }

        .rag-brand-subtitle {
            color: #bdd3f7;
            font-size: 10px;
            margin-top: 5px;
        }

        /* ==========================================
           WELCOME BANNER
        ========================================== */

        .rag-banner {
            background: linear-gradient(
                110deg,
                #d7e9ff 0%,
                #a5ceff 50%,
                #3185f5 100%
            );

            border: 1px solid #b9d5ff;
            border-radius: 11px;

            padding: 15px 20px;
            margin: 0 0 8px;

            display: flex;
            align-items: center;
            gap: 18px;

            min-height: 110px;
        }

        .rag-banner-robot {
            font-size: 58px;
            line-height: 1;
        }

        .rag-banner-title {
            font-size: 21px;
            font-weight: 800;
            color: #071d60;
            line-height: 1.2;
        }

        .rag-banner-description {
            font-size: 12px;
            color: #143a7d;
            margin-top: 6px;
        }

        /* ==========================================
           KPI CARDS
        ========================================== */

        .rag-card {
            background: white;
            border: 1px solid #d6e4fc;
            border-radius: 10px;

            padding: 12px 14px;
            min-height: 85px;

            box-shadow: 0 2px 6px rgba(20, 70, 140, .05);
        }

        .rag-card-title {
            font-size: 12px;
            color: #425d8d;
            font-weight: 650;
        }

        .rag-card-value {
            font-size: 19px;
            color: #071e5a;
            font-weight: 800;
            margin-top: 8px;
        }

        /* ==========================================
           SECTION HEADINGS
        ========================================== */

        .rag-section-title {
            font-size: 15px;
            font-weight: 800;
            color: #09245a;
            margin: 4px 0 8px;
        }

        /* ==========================================
           DISABLED FEATURE CARDS
        ========================================== */

        .rag-disabled {
            opacity: 0.7;
            background: #f7f9fd;
            border: 1px solid #dbe5f4;
            border-radius: 9px;
            padding: 10px 12px;
        }

        .rag-disabled-title {
            color: #41577f;
            font-size: 12px;
            font-weight: 700;
        }

        .rag-disabled-description {
            color: #7385a4;
            font-size: 11px;
            margin-top: 4px;
        }

        /* ==========================================
           FORM CONTROLS
        ========================================== */

        [data-testid="stSelectbox"] label,
        [data-testid="stTextArea"] label {
            font-size: 11px;
        }

        [data-testid="stTextArea"] textarea {
            font-size: 12px;
            padding: 10px;
        }

        [data-testid="stButton"] button {
            min-height: 33px;
            padding: 5px 10px;
            font-size: 12px;
            border-radius: 7px;
        }

        /* ==========================================
           PROFILE SUMMARY
        ========================================== */

        .rag-profile {
            padding: 9px;
            background: rgba(255,255,255,.08);
            border-radius: 9px;
            overflow-wrap: anywhere;
            font-size: 11px;
        }

        .rag-badge {
            display: inline-block;
            background: #0866f5;
            padding: 3px 9px;
            border-radius: 12px;
            font-size: 11px;
            color: white;
            margin-top: 5px;
        }

        /* ==========================================
           RESPONSIVE DESIGN
        ========================================== */

        @media (max-width: 1100px) {

            [data-testid="stSidebar"] {
                width: 215px !important;
                min-width: 215px !important;
            }

            [data-testid="stSidebar"] > div {
                width: 215px !important;
            }

            .rag-banner-title {
                font-size: 18px;
            }

            .rag-card-value {
                font-size: 16px;
            }
        }

        @media (max-width: 768px) {

            .rag-banner {
                padding: 12px;
                gap: 10px;
            }

            .rag-banner-robot {
                font-size: 40px;
            }

            .rag-banner-title {
                font-size: 16px;
            }

            .rag-banner-description {
                font-size: 11px;
            }
        }


        /* ==========================================
           SIDEBAR ALIGNMENT FIX
           Keep all sidebar content inside the same
           left/right grid and prevent profile overflow.
        ========================================== */

        [data-testid="stSidebar"] {
            box-sizing: border-box !important;
        }

        [data-testid="stSidebar"] > div {
            box-sizing: border-box !important;
            width: 240px !important;
            max-width: 240px !important;
        }

        [data-testid="stSidebar"] [data-testid="stSidebarContent"] {
            box-sizing: border-box !important;
            padding: 12px 12px 16px !important;
            overflow-x: hidden !important;
        }

        [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
            width: 100% !important;
            min-width: 0 !important;
            gap: 0.22rem !important;
        }

        [data-testid="stSidebar"] [data-testid="stButton"] {
            width: 100% !important;
            margin: 0 !important;
        }

        [data-testid="stSidebar"] [data-testid="stButton"] button {
            box-sizing: border-box !important;
            display: flex !important;
            align-items: center !important;
            justify-content: flex-start !important;
            width: 100% !important;
            min-width: 0 !important;
            min-height: 32px !important;
            height: 32px !important;
            padding: 4px 10px !important;
            text-align: left !important;
            white-space: nowrap !important;
        }

        [data-testid="stSidebar"] [data-testid="stButton"] button > div {
            display: flex !important;
            align-items: center !important;
            justify-content: flex-start !important;
            width: 100% !important;
            min-width: 0 !important;
        }

        [data-testid="stSidebar"] [data-testid="stButton"] button p {
            width: 100% !important;
            margin: 0 !important;
            text-align: left !important;
            line-height: 1.2 !important;
        }

        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
            width: 100% !important;
            min-width: 0 !important;
        }

        [data-testid="stSidebar"] .rag-sidebar-section {
            width: 100%;
            box-sizing: border-box;
            padding: 7px 2px 3px;
            margin: 2px 0 0;
            color: #ffffff;
            font-size: 12px;
            font-weight: 800;
            line-height: 1.2;
            text-align: left;
        }

        [data-testid="stSidebar"] hr {
            width: 100% !important;
            margin: 7px 0 !important;
            border-color: rgba(190, 215, 255, .35) !important;
        }

        [data-testid="stSidebar"] .rag-profile {
            display: flex !important;
            align-items: center !important;
            gap: 9px !important;
            width: 100% !important;
            max-width: 100% !important;
            min-width: 0 !important;
            box-sizing: border-box !important;
            padding: 9px !important;
            margin: 2px 0 0 !important;
            border: 1px solid rgba(255,255,255,.10);
            border-radius: 9px;
            background: rgba(255,255,255,.08);
            overflow: hidden !important;
        }

        [data-testid="stSidebar"] .rag-profile-avatar {
            display: flex;
            flex: 0 0 32px;
            width: 32px;
            height: 32px;
            align-items: center;
            justify-content: center;
            border-radius: 50%;
            background: #1769e8;
            color: #ffffff;
            font-size: 17px;
        }

        [data-testid="stSidebar"] .rag-profile-details {
            flex: 1 1 auto;
            min-width: 0 !important;
            overflow: hidden;
        }

        [data-testid="stSidebar"] .rag-profile-email {
            display: block;
            max-width: 100%;
            color: #ffffff;
            font-size: 10px;
            font-weight: 700;
            line-height: 1.25;
            overflow-wrap: anywhere;
            word-break: break-word;
        }

        [data-testid="stSidebar"] .rag-profile-role {
            display: inline-block;
            margin-top: 5px;
            padding: 3px 9px;
            border-radius: 12px;
            background: #0866f5;
            color: #ffffff;
            font-size: 10px;
            line-height: 1.2;
        }

        @media (max-width: 900px) {
            [data-testid="stSidebar"] {
                width: 220px !important;
                min-width: 220px !important;
            }

            [data-testid="stSidebar"] > div {
                width: 220px !important;
                max-width: 220px !important;
            }

            [data-testid="stSidebar"] [data-testid="stSidebarContent"] {
                padding-left: 10px !important;
                padding-right: 10px !important;
            }
        }

        
        /* ==========================================
           COMPACT SIDEBAR - FIT NAVIGATION IN VIEWPORT
           Keeps all Admin navigation and account options
           visible on a typical desktop screen.
        ========================================== */

        [data-testid="stSidebar"] [data-testid="stSidebarContent"] {
            padding: 5px 10px 7px !important;
            overflow-y: auto !important;
            scrollbar-width: thin;
        }

        [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
            gap: 0.08rem !important;
        }

        [data-testid="stSidebar"] .rag-brand {
            padding: 1px 0 5px !important;
            margin: 0 !important;
        }

        [data-testid="stSidebar"] .rag-logo {
            font-size: 27px !important;
            line-height: 0.95 !important;
        }

        [data-testid="stSidebar"] .rag-brand-title {
            font-size: 13px !important;
            line-height: 1.12 !important;
            margin-top: 3px !important;
        }

        [data-testid="stSidebar"] .rag-brand-subtitle {
            font-size: 9px !important;
            line-height: 1.1 !important;
            margin-top: 3px !important;
        }

        [data-testid="stSidebar"] hr {
            margin: 3px 0 !important;
        }

        [data-testid="stSidebar"] .rag-sidebar-section {
            padding: 3px 2px 1px !important;
            margin: 0 !important;
            font-size: 10.5px !important;
            line-height: 1.1 !important;
        }

        [data-testid="stSidebar"] [data-testid="stButton"] {
            margin: 0 !important;
            padding: 0 !important;
        }

        [data-testid="stSidebar"] [data-testid="stButton"] button {
            min-height: 24px !important;
            height: 24px !important;
            padding: 2px 8px !important;
            border-radius: 5px !important;
            font-size: 10.5px !important;
            line-height: 1.05 !important;
        }

        [data-testid="stSidebar"] [data-testid="stButton"] button p {
            font-size: 10.5px !important;
            line-height: 1.05 !important;
            margin: 0 !important;
        }

        [data-testid="stSidebar"] .rag-profile {
            padding: 5px 7px !important;
            margin-top: 2px !important;
            gap: 6px !important;
        }

        [data-testid="stSidebar"] .rag-profile-avatar {
            flex-basis: 27px !important;
            width: 27px !important;
            height: 27px !important;
            font-size: 14px !important;
        }

        [data-testid="stSidebar"] .rag-profile-email {
            font-size: 9px !important;
            line-height: 1.1 !important;
        }

        [data-testid="stSidebar"] .rag-profile-role {
            margin-top: 2px !important;
            padding: 2px 7px !important;
            font-size: 9px !important;
        }

        /* On short laptop displays, tighten the sidebar a little more. */
        @media (max-height: 800px) {
            [data-testid="stSidebar"] [data-testid="stSidebarContent"] {
                padding-top: 3px !important;
                padding-bottom: 4px !important;
            }

            [data-testid="stSidebar"] [data-testid="stButton"] button {
                min-height: 22px !important;
                height: 22px !important;
                padding-top: 1px !important;
                padding-bottom: 1px !important;
            }

            [data-testid="stSidebar"] .rag-sidebar-section {
                padding-top: 2px !important;
            }

            [data-testid="stSidebar"] .rag-brand {
                padding-bottom: 3px !important;
            }
        }

</style>
        """
    )