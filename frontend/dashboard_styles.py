import streamlit as st


def apply_dashboard_styles() -> None:
    """Apply styling to the Admin Dashboard."""

    st.markdown(
        """
        <style>

        /* Application background */

        .stApp {
            background: #f3f7ff;
        }

        /* Main content */

        [data-testid="stMainBlockContainer"] {
            padding-top: 1rem;
            padding-bottom: 3rem;
            max-width: 1600px;
        }

        /* Sidebar */

        [data-testid="stSidebar"] {
            background:
                linear-gradient(
                    180deg,
                    #061a43 0%,
                    #092b69 55%,
                    #041632 100%
                );
        }

        [data-testid="stSidebar"] * {
            color: #ffffff;
        }

        [data-testid="stSidebar"] button {
            border-radius: 10px;
            border: 1px solid #24518f;
            background: transparent;
            color: white;
            text-align: left;
        }

        [data-testid="stSidebar"] button:hover {
            background: #1255cb;
            color: white;
        }

        /* Dashboard heading */

        .dashboard-title {
            font-size: 30px;
            font-weight: 800;
            color: #09245a;
            margin-bottom: 6px;
        }

        .dashboard-subtitle {
            font-size: 15px;
            color: #536785;
            margin-bottom: 20px;
        }

        /* Welcome banner */

        .welcome-banner {
            background:
                linear-gradient(
                    110deg,
                    #dcecff 0%,
                    #9ac6ff 55%,
                    #347de8 100%
                );

            border-radius: 16px;
            padding: 26px;
            margin-bottom: 20px;
            border: 1px solid #b9d5ff;
        }

        .welcome-heading {
            font-size: 27px;
            font-weight: 800;
            color: #09245a;
        }

        .welcome-description {
            font-size: 15px;
            color: #183a71;
        }

        /* Dashboard cards */

        .dashboard-card {
            background: #ffffff;
            border: 1px solid #dce7fb;
            border-radius: 14px;
            padding: 20px;
            margin-bottom: 12px;
            box-shadow:
                0 4px 12px rgba(24, 85, 165, 0.06);
        }

        .card-title {
            font-size: 15px;
            color: #52688a;
            font-weight: 650;
        }

        .card-value {
            font-size: 26px;
            font-weight: 800;
            color: #09245a;
        }

        /* Section headings */

        .section-heading {
            font-size: 21px;
            font-weight: 750;
            color: #09245a;
            margin-top: 15px;
            margin-bottom: 15px;
        }

        /* Status badge */

        .status-online {
            background: #ddf8ec;
            color: #087c50;
            border-radius: 20px;
            padding: 8px 15px;
            font-weight: 700;
        }

        .status-offline {
            background: #ffe6e6;
            color: #b42318;
            border-radius: 20px;
            padding: 8px 15px;
            font-weight: 700;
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
        }

        /* Metrics */

        [data-testid="stMetric"] {
            background: white;
            border: 1px solid #dce7fb;
            border-radius: 12px;
            padding: 15px;
        }

        </style>
        """,
        unsafe_allow_html=True,
    )