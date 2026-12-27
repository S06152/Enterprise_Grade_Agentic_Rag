import requests
import streamlit as st


st.set_page_config(
    page_title="Test Dashboard",
    layout="wide",
)

st.title("Phase Testing Dashboard")

st.caption("Administrator-controlled cloud testing")

st.divider()


# Backend configuration
backend_url = str(
    st.secrets.get("BACKEND_URL", "")
).rstrip("/")


# Test suite selection
st.subheader("Available Test Suites")

selected_suite = st.selectbox(
    "Select a test suite",
    options=["phase_01"],
)


# Administrator authentication
access_token = st.session_state.get(
    "admin_access_token"
)


# Configuration validation
backend_configured = bool(backend_url)
admin_authenticated = bool(access_token)


if not backend_configured:
    st.error("BACKEND_URL is not configured.")

if not admin_authenticated:
    st.info(
        "Administrator authentication is not configured yet."
    )


# Test execution
if st.button(
    "Run Tests",
    disabled=not (
        backend_configured and admin_authenticated
    ),
):

    try:
        response = requests.post(
            f"{backend_url}/api/v1/admin/tests/jobs",
            json={
                "suite_id": selected_suite,
            },
            headers={
                "Authorization": f"Bearer {access_token}",
            },
            timeout=30,
        )

        response.raise_for_status()

        job = response.json()

        st.session_state["test_job_id"] = job["job_id"]

        st.success(
            f"Test job created: {job['job_id']}"
        )

    except requests.exceptions.HTTPError as exc:
        st.error(
            f"Test API returned HTTP "
            f"{exc.response.status_code}"
        )

    except requests.exceptions.RequestException:
        st.error(
            "Unable to communicate with the test API."
        )


st.divider()

st.subheader("Test Results")

job_id = st.session_state.get("test_job_id")

if job_id:
    st.info(f"Submitted job: {job_id}")
    st.caption(
        "Job-status polling will be implemented "
        "after the backend test-job API is completed."
    )
else:
    st.write("No test jobs have been executed yet.")