import streamlit as st


def apply_dashboard_styles() -> None:
    """Apply compact Admin and Employee dashboard styling."""

    st.html("""
    <style>

    /* ==========================================
       Global Application
    ========================================== */

    .stApp {
        background: #f1f6ff;
        font-size: 12px;
    }

    [data-testid="stMainBlockContainer"] {
        max-width: 100%;
        padding: 0.35rem 0.65rem 0.5rem;
    }

    [data-testid="stVerticalBlock"] {
        gap: 0.35rem;
    }

    [data-testid="stHorizontalBlock"] {
        gap: 0.5rem;
    }

    h1, h2, h3 {
        margin: 0 !important;
        padding: 0 !important;
    }

    /* ==========================================
       Sidebar
    ========================================== */

    [data-testid="stSidebar"] {
        width: 220px !important;
        min-width: 220px !important;

        background: linear-gradient(
            180deg,
            #031b48 0%,
            #06275d 60%,
            #031737 100%
        );
    }

    [data-testid="stSidebar"] > div {
        width: 220px !important;
    }

    [data-testid="stSidebar"] * {
        color: white;
    }

    [data-testid="stSidebarContent"] {
        padding: 0.3rem 0.55rem;
    }

    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
        gap: 0.08rem;
    }

    [data-testid="stSidebar"] hr {
        margin: 0.35rem 0;
    }

    [data-testid="stSidebar"] p {
        font-size: 11px;
        margin-bottom: 0;
    }

    [data-testid="stSidebar"] button {
        width: 100%;
        min-height: 29px;
        height: 29px;
        padding: 2px 8px;
        border-radius: 6px;
        text-align: left;
        justify-content: flex-start;
        font-size: 11px;
    }

    [data-testid="stSidebar"] button[kind="secondary"] {
        background: transparent;
        border: none;
        color: white;
    }

    [data-testid="stSidebar"] button[kind="secondary"]:hover {
        background: #075bd3;
        color: white;
    }

    [data-testid="stSidebar"] button[kind="primary"] {
        background: #0866f5;
        color: white;
        border: none;
    }

    [data-testid="stSidebar"] button:disabled {
        opacity: 0.40;
        color: #c7d7ee;
        background: transparent;
    }

    /* ==========================================
       Branding
    ========================================== */

    .rag-brand {
        text-align: center;
        padding: 2px 0 5px;
    }

    .rag-logo {
        font-size: 30px;
        line-height: 1;
    }

    .rag-brand-title {
        color: white;
        font-size: 14px;
        font-weight: 800;
        line-height: 1.15;
        margin-top: 3px;
    }

    .rag-brand-subtitle {
        color: #bdd3f7;
        font-size: 9px;
        margin-top: 3px;
    }

    /* ==========================================
       Welcome Banner
    ========================================== */

    .rag-banner {
        background: linear-gradient(
            110deg,
            #d7e9ff 0%,
            #a5ceff 50%,
            #3185f5 100%
        );

        border: 1px solid #b9d5ff;
        border-radius: 10px;

        padding: 10px 15px;
        margin-bottom: 5px;

        display: flex;
        align-items: center;
        gap: 15px;

        height: 95px;
        min-height: 95px;
    }

    .rag-banner-robot {
        font-size: 48px;
        line-height: 1;
    }

    .rag-banner-title {
        font-size: 18px;
        font-weight: 800;
        color: #071d60;
        line-height: 1.2;
    }

    .rag-banner-description {
        font-size: 11px;
        color: #143a7d;
        margin-top: 5px;
    }

    /* ==========================================
       KPI Cards
    ========================================== */

    .rag-card {
        background: white;
        border: 1px solid #d6e4fc;
        border-radius: 9px;

        padding: 10px 12px;
        height: 75px;

        box-shadow: 0 2px 6px rgba(20, 70, 140, .05);
        margin-bottom: 4px;
    }

    .rag-card-title {
        font-size: 11px;
        color: #425d8d;
        font-weight: 650;
    }

    .rag-card-value {
        font-size: 17px;
        color: #071e5a;
        font-weight: 800;
        margin-top: 7px;
    }

    /* ==========================================
       Section Titles
    ========================================== */

    .rag-section-title {
        font-size: 14px;
        font-weight: 800;
        color: #09245a;
        margin: 4px 0 6px;
    }

    /* ==========================================
       Disabled Cards
    ========================================== */

    .rag-disabled {
        opacity: 0.65;
        background: #f7f9fd;
        border: 1px solid #dbe5f4;
        border-radius: 8px;
        padding: 8px 10px;
        margin-bottom: 4px;
    }

    .rag-disabled-title {
        color: #41577f;
        font-size: 11px;
        font-weight: 700;
    }

    .rag-disabled-description {
        color: #7385a4;
        font-size: 10px;
        margin-top: 3px;
    }

    /* ==========================================
       Form Controls
    ========================================== */

    [data-testid="stSelectbox"] label,
    [data-testid="stTextArea"] label {
        font-size: 10px;
        margin-bottom: 2px;
    }

    [data-testid="stSelectbox"] > div {
        min-height: 32px;
    }

    [data-testid="stTextArea"] textarea {
        min-height: 55px !important;
        height: 55px !important;
        font-size: 11px;
        padding: 7px;
    }

    [data-testid="stButton"] button {
        min-height: 30px;
        padding: 3px 9px;
        font-size: 11px;
        border-radius: 7px;
    }

    /* ==========================================
       Streamlit Containers
    ========================================== */

    [data-testid="stVerticalBlockBorderWrapper"] {
        border-radius: 9px;
    }

    [data-testid="stVerticalBlockBorderWrapper"]
    > div {
        padding: 0.45rem 0.6rem;
    }

    /* ==========================================
       Profile
    ========================================== */

    .rag-profile {
        padding: 7px;
        background: rgba(255,255,255,.08);
        border-radius: 8px;
        overflow-wrap: anywhere;
        font-size: 10px;
    }

    .rag-badge {
        display: inline-block;
        background: #0866f5;
        padding: 2px 8px;
        border-radius: 12px;
        font-size: 10px;
        color: white;
        margin-top: 4px;
    }

    /* ==========================================
       Responsive Layout
    ========================================== */

    @media (max-width: 900px) {

        [data-testid="stSidebar"] {
            width: 190px !important;
            min-width: 190px !important;
        }

        [data-testid="stSidebar"] > div {
            width: 190px !important;
        }

        .rag-banner-title {
            font-size: 15px;
        }

        .rag-banner-robot {
            font-size: 35px;
        }

        .rag-card-value {
            font-size: 14px;
        }
    }

    </style>
    """)