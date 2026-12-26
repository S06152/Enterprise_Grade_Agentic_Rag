import streamlit as st


st.set_page_config(
    page_title="Test Dashboard",
    layout="wide",
)

st.title("Phase Testing Dashboard")

st.caption(
    "Administrator-controlled cloud testing"
)

st.divider()

st.subheader("Available Test Suites")

st.selectbox(
    "Select a test suite",
    options=["phase_01"],
)

st.info(
    "Cloud test execution is not yet enabled. "
    "Administrator authentication and the isolated "
    "test runner must be configured first."
)

st.button(
    "Run Tests",
    disabled=True,
)

st.divider()

st.subheader("Test Results")

st.write("No test jobs have been executed yet.")