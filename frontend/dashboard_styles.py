import streamlit as st


def apply_dashboard_styles() -> None:
    """
    Enterprise Grade Agentic RAG dashboard styling.

    Supports:
    - Admin Dashboard
    - Employee Dashboard
    - Compact desktop layout
    - Role-based sidebar
    """

    st.html("""
    <style>

    /* ==========================================
       GLOBAL
    ========================================== */

    .stApp {
        background: #f1f6ff;
    }

    [data-testid="stMainBlockContainer"] {
        max-width: 100% !important;
        padding: 4.1rem 0.8rem 0.5rem !important;
    }

    [data-testid="stMain"] {
        overflow-x: hidden;
    }

    /* ==========================================
       SIDEBAR
    ========================================== */

    [data-testid="stSidebar"] {
        width: 205px !important;
        min-width: 205px !important;
        background: linear-gradient(
            180deg,
            #031b48,
            #06245a 60%,
            #031737
        );
    }

    [data-testid="stSidebar"] > div {
        width: 205px !important;
    }

    [data-testid="stSidebar"] * {
        color: white;
    }

    [data-testid="stSidebarContent"] {
        padding: 0.3rem 0.5rem;
    }

    [data-testid="stSidebar"]
    [data-testid="stVerticalBlock"] {
        gap: 0.02rem;
    }

    [data-testid="stSidebar"] hr {
        margin: 0.25rem 0;
    }

    [data-testid="stSidebar"] p {
        font-size: 11px;
        margin: 0;
    }

    [data-testid="stSidebar"] button {
        width: 100%;
        height: 25px;
        min-height: 25px;
        padding: 1px 7px;
        font-size: 11px;
        border-radius: 6px;
        justify-content: flex-start;
    }

    [data-testid="stSidebar"]
    button[kind="secondary"] {
        background: transparent;
        border: none;
        color: white;
    }

    [data-testid="stSidebar"]
    button[kind="primary"] {
        background: #0866f5;
        color: white;
        border: none;
    }

    [data-testid="stSidebar"]
    button:disabled {
        opacity: 0.45;
        background: transparent;
    }

    /* ==========================================
       BRANDING
    ========================================== */

    .rag-brand {
        text-align: center;
        padding: 3px 0 8px;
    }

    .rag-logo {
        font-size: 36px;
        line-height: 1;
    }

    .rag-brand-title {
        font-size: 15px;
        font-weight: 800;
        line-height: 1.15;
        margin-top: 4px;
    }

    .rag-brand-subtitle {
        font-size: 9px;
        color: #c4d8ff;
        margin-top: 5px;
    }

    .rag-profile {
        padding: 7px;
        background: rgba(255,255,255,0.08);
        border-radius: 8px;
        overflow-wrap: anywhere;
        font-size: 10px;
    }

    .rag-badge {
        display: inline-block;
        background: #0866f5;
        color: white;
        padding: 2px 8px;
        border-radius: 12px;
        margin-top: 5px;
    }

    /* ==========================================
       DASHBOARD GRID
    ========================================== */

    .rag-dashboard {
        display: grid;
        grid-template-columns: repeat(12, minmax(0, 1fr));
        gap: 9px;
        width: 100%;
        box-sizing: border-box;
        color: #081d55;
        font-family: Arial, sans-serif;
    }

    .rag-dashboard * {
        box-sizing: border-box;
    }

    /* ==========================================
       TOP TOOLBAR
    ========================================== */

    .rag-toolbar {
        grid-column: 1 / -1;
        height: 35px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0 10px;
    }

    .rag-toolbar-title {
        font-size: 17px;
        font-weight: 800;
    }

    .rag-online {
        display: inline-block;
        background: #d8f8eb;
        color: #087b50;
        border-radius: 20px;
        padding: 6px 12px;
        font-size: 11px;
        font-weight: 700;
    }

    /* ==========================================
       WELCOME BANNER
    ========================================== */

    .rag-hero {
        grid-column: 1 / -1;
        height: 120px;
        border-radius: 12px;
        background: linear-gradient(
            110deg,
            #d8eaff 0%,
            #9ac7ff 55%,
            #287cf5 100%
        );
        border: 1px solid #b9d5ff;
        display: flex;
        align-items: center;
        gap: 22px;
        padding: 15px 24px;
        overflow: hidden;
    }

    .rag-hero-robot {
        font-size: 65px;
        flex-shrink: 0;
    }

    .rag-hero-text {
        flex: 1;
        min-width: 0;
    }

    .rag-hero-title {
        font-size: 23px;
        font-weight: 800;
        line-height: 1.2;
        color: #071b59;
    }

    .rag-hero-subtitle {
        font-size: 12px;
        font-weight: 600;
        margin-top: 8px;
        color: #153b7c;
    }

    .rag-hero-role {
        background: rgba(255,255,255,0.75);
        border-radius: 10px;
        padding: 14px;
        min-width: 170px;
        font-size: 14px;
        font-weight: 800;
    }

    /* ==========================================
       COMMON CARDS
    ========================================== */

    .rag-panel {
        background: white;
        border: 1px solid #d4e2fc;
        border-radius: 10px;
        padding: 12px;
        box-shadow: 0 2px 7px rgba(30,70,130,0.05);
        min-width: 0;
    }

    .rag-panel-heading {
        font-size: 14px;
        font-weight: 800;
        color: #071d59;
        margin-bottom: 9px;
    }

    /* ==========================================
       KPI CARDS
    ========================================== */

    .rag-kpi {
        grid-column: span 3;
        height: 74px;
        display: flex;
        align-items: center;
        gap: 10px;
    }

    .rag-kpi-icon {
        font-size: 27px;
        width: 40px;
        text-align: center;
    }

    .rag-kpi-label {
        font-size: 11px;
        font-weight: 650;
        color: #50638a;
    }

    .rag-kpi-value {
        font-size: 19px;
        font-weight: 800;
        margin-top: 5px;
        color: #081d55;
    }

    /* ==========================================
       MAIN CONTENT GRID
    ========================================== */

    .rag-workspace {
        grid-column: span 8;
        height: 193px;
    }

    .rag-side-panels {
        grid-column: span 4;
        display: grid;
        grid-template-rows: auto auto;
        gap: 9px;
        min-width: 0;
    }

    .rag-quick-links {
        min-height: 105px;
    }

    .rag-health {
        min-height: 79px;
    }

    /* ==========================================
       DISABLED AI WORKSPACE
    ========================================== */

    .rag-question-row {
        display: grid;
        grid-template-columns: 3fr 1fr 1fr;
        gap: 7px;
        margin-bottom: 8px;
    }

    .rag-fake-control {
        height: 30px;
        border: 1px solid #d4e0f7;
        border-radius: 7px;
        background: #f8faff;
        display: flex;
        align-items: center;
        padding: 0 10px;
        font-size: 11px;
        color: #8b9bb6;
        min-width: 0;
    }

    .rag-fake-button {
        justify-content: center;
        opacity: 0.65;
        cursor: not-allowed;
    }

    .rag-fake-textarea {
        height: 55px;
        align-items: flex-start;
        padding-top: 10px;
    }

    .rag-workspace-note {
        margin-top: 8px;
        font-size: 10px;
        color: #8190ac;
    }

    /* ==========================================
       QUICK LINKS
    ========================================== */

    .rag-quick-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 6px;
    }

    .rag-quick-item {
        min-height: 30px;
        border: 1px solid #d4e0f7;
        border-radius: 7px;
        background: #f8faff;
        color: #8b9bb6;
        font-size: 10px;
        display: flex;
        align-items: center;
        justify-content: center;
        text-align: center;
        padding: 3px;
        cursor: not-allowed;
    }

    /* ==========================================
       SYSTEM HEALTH
    ========================================== */

    .rag-health-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 5px;
    }

    .rag-health-item {
        background: #ecfbf5;
        border: 1px solid #d4f3e5;
        border-radius: 7px;
        text-align: center;
        padding: 8px 3px;
        font-size: 10px;
        font-weight: 700;
        color: #087b50;
    }

    .rag-health-item.disabled {
        background: #f7f9fd;
        border-color: #e0e7f3;
        color: #91a0b8;
    }

    /* ==========================================
       BOTTOM PANELS
    ========================================== */

    .rag-bottom {
        grid-column: span 4;
        height: 150px;
    }

    .rag-placeholder {
        border: 1px dashed #d5e0f4;
        border-radius: 8px;
        background: #f8faff;
        color: #8797b1;
        padding: 15px;
        font-size: 11px;
        text-align: center;
        margin-top: 12px;
    }

    /* ==========================================
       EMPLOYEE
    ========================================== */

    .rag-employee-workspace {
        grid-column: 1 / -1;
        min-height: 310px;
    }

    .rag-employee-workspace .rag-fake-textarea {
        height: 205px;
    }

    /* ==========================================
       RESPONSIVE
    ========================================== */

    @media (max-width: 1100px) {

        .rag-hero-title {
            font-size: 18px;
        }

        .rag-hero-role {
            min-width: 130px;
            font-size: 12px;
        }

        .rag-kpi-value {
            font-size: 15px;
        }

        .rag-workspace {
            grid-column: span 7;
        }

        .rag-side-panels {
            grid-column: span 5;
        }
    }

    @media (max-width: 850px) {

        .rag-kpi {
            grid-column: span 6;
        }

        .rag-workspace,
        .rag-side-panels {
            grid-column: 1 / -1;
        }

        .rag-workspace {
            height: auto;
            min-height: 193px;
        }

        .rag-bottom {
            grid-column: span 6;
            height: auto;
            min-height: 130px;
        }

        .rag-hero-role {
            display: none;
        }
    }

    @media (max-width: 600px) {

        .rag-kpi,
        .rag-bottom {
            grid-column: 1 / -1;
        }

        .rag-hero {
            padding: 12px;
        }

        .rag-hero-robot {
            font-size: 42px;
        }

        .rag-hero-title {
            font-size: 15px;
        }

        .rag-question-row {
            grid-template-columns: 1fr;
        }
    }

    </style>
    """)