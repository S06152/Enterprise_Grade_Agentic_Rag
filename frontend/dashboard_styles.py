import streamlit as st


def apply_dashboard_styles():
    st.html("""
    <style>
    .stApp {
        background: #f1f6ff;
    }

    [data-testid="stMainBlockContainer"] {
        max-width: 1600px;
        padding: 1rem 1.5rem 3rem;
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(
            180deg,
            #031b48 0%,
            #06275d 60%,
            #031737 100%
        );
    }

    [data-testid="stSidebar"] * {
        color: white;
    }

    [data-testid="stSidebar"] button {
        width: 100%;
        border-radius: 9px;
        text-align: left;
        justify-content: flex-start;
    }

    [data-testid="stSidebar"] button[kind="secondary"] {
        background: transparent;
        border: 1px solid transparent;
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
        opacity: 0.42;
        color: #c7d7ee;
        background: transparent;
    }

    .rag-brand {
        text-align: center;
        padding: 12px 0 16px;
    }

    .rag-logo {
        font-size: 55px;
    }

    .rag-brand-title {
        color: white;
        font-size: 21px;
        font-weight: 800;
        line-height: 1.3;
    }

    .rag-brand-subtitle {
        color: #bdd3f7;
        font-size: 12px;
        margin-top: 8px;
    }

    .rag-banner {
        background: linear-gradient(
            110deg,
            #d7e9ff 0%,
            #a5ceff 50%,
            #3185f5 100%
        );
        border: 1px solid #b9d5ff;
        border-radius: 15px;
        padding: 25px;
        margin-bottom: 20px;
        display: flex;
        align-items: center;
        gap: 24px;
        min-height: 150px;
    }

    .rag-banner-robot {
        font-size: 80px;
        line-height: 1;
    }

    .rag-banner-title {
        font-size: 28px;
        font-weight: 800;
        color: #071d60;
    }

    .rag-banner-description {
        font-size: 16px;
        color: #143a7d;
        margin-top: 8px;
    }

    .rag-card {
        background: white;
        border: 1px solid #d6e4fc;
        border-radius: 14px;
        padding: 20px;
        box-shadow: 0 3px 12px rgba(20, 70, 140, .06);
        margin-bottom: 12px;
    }

    .rag-card-title {
        font-size: 15px;
        color: #425d8d;
        font-weight: 650;
    }

    .rag-card-value {
        font-size: 25px;
        color: #071e5a;
        font-weight: 800;
        margin-top: 10px;
    }

    .rag-section-title {
        font-size: 20px;
        font-weight: 800;
        color: #09245a;
        margin: 15px 0;
    }

    .rag-disabled {
        opacity: 0.65;
        background: #f7f9fd;
        border: 1px solid #dbe5f4;
        border-radius: 12px;
        padding: 15px;
        margin-bottom: 10px;
    }

    .rag-disabled-title {
        color: #41577f;
        font-size: 15px;
        font-weight: 700;
    }

    .rag-disabled-description {
        color: #7385a4;
        font-size: 12px;
        margin-top: 5px;
    }

    .rag-profile {
        padding: 12px;
        background: rgba(255,255,255,.08);
        border-radius: 12px;
        overflow-wrap: anywhere;
    }

    .rag-badge {
        display: inline-block;
        background: #0866f5;
        padding: 4px 12px;
        border-radius: 15px;
        font-size: 12px;
        color: white;
        margin-top: 8px;
    }

    @media (max-width: 768px) {
        .rag-banner {
            padding: 15px;
            gap: 12px;
        }

        .rag-banner-robot {
            font-size: 48px;
        }

        .rag-banner-title {
            font-size: 20px;
        }
    }
    </style>
    """)