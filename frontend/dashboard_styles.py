import streamlit as st


def apply_dashboard_styles() -> None:
    """Apply the Enterprise Grade Agentic RAG dashboard theme."""

    st.html(
        """
        <style>
        .stApp {
            background: #f2f6ff;
        }

        [data-testid="stMainBlockContainer"] {
            max-width: 1600px;
            padding-top: 1rem;
            padding-bottom: 3rem;
        }

        /* Sidebar */

        [data-testid="stSidebar"] {
            background: linear-gradient(
                180deg,
                #041b46 0%,
                #06265c 55%,
                #031735 100%
            );
        }

        [data-testid="stSidebar"] * {
            color: #ffffff;
        }

        [data-testid="stSidebar"] [role="radiogroup"] {
            gap: 5px;
        }

        [data-testid="stSidebar"] [role="radiogroup"] label {
            border-radius: 9px;
            padding: 9px 10px;
        }

        [data-testid="stSidebar"] [role="radiogroup"] label:hover {
            background: #145bd1;
        }

        [data-testid="stSidebar"] button {
            border-radius: 9px;
        }

        /* Branding */

        .dashboard-brand {
            text-align: center;
            padding: 18px 5px;
        }

        .dashboard-brand-icon {
            font-size: 56px;
        }

        .dashboard-brand-title {
            font-size: 22px;
            font-weight: 800;
            color: white;
        }

        .dashboard-brand-subtitle {
            font-size: 12px;
            color: #c7dcff;
        }

        /* Welcome Banner */

        .welcome-banner {
            background: linear-gradient(
                110deg,
                #dcecff 0%,
                #a9ceff 45%,
                #3986f5 100%
            );

            border: 1px solid #b7d3ff;
            border-radius: 16px;
            padding: 28px;
            margin-bottom: 18px;
        }

        .welcome-heading {
            font-size: 29px;
            font-weight: 800;
            color: #071d59;
            margin-bottom: 8px;
        }

        .welcome-description {
            font-size: 16px;
            color: #153b7c;
        }

        /* KPI Cards */

        .dashboard-card {
            background: white;
            border: 1px solid #dce7fb;
            border-radius: 14px;
            padding: 20px;
            min-height: 125px;
            box-shadow: 0 4px 14px rgba(20, 70, 140, 0.07);
        }

        .card-title {
            font-size: 15px;
            color: #52688a;
            font-weight: 650;
        }

        .card-value {
            font-size: 25px;
            font-weight: 800;
            color: #09245a;
            margin-top: 12px;
        }

        /* Sections */

        .section-heading {
            font-size: 21px;
            font-weight: 750;
            color: #09245a;
            margin: 18px 0 12px;
        }

        .dashboard-panel {
            background: white;
            border: 1px solid #dce7fb;
            border-radius: 14px;
            padding: 20px;
            margin-bottom: 15px;
        }

        /* Buttons */

        .stButton button[kind="primary"] {
            background: #145bd1;
            border-radius: 9px;
            color: white;
            border: none;
        }

        .stButton button[kind="primary"]:hover {
            background: #084bb5;
            color: white;
        }

        /* Responsive */

        @media (max-width: 768px) {
            .welcome-heading {
                font-size: 22px;
            }

            .welcome-banner {
                padding: 18px;
            }

            .dashboard-card {
                min-height: 100px;
            }
        }
        </style>
        """
    )