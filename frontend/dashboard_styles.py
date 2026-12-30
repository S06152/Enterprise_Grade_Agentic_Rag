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

        </style>
        """
    )