import requests
import streamlit as st

from src.frontend.password_management.password_strength import (
    PASSWORD_HINT,
    validate_password,
    show_password_strength,
)


# ==================================================
# Change Password Interface
# ==================================================

def show_change_password(
    backend_url: str,
    access_token: str,
) -> None:
    """Display the authenticated Change Password form."""

    st.subheader("Change Password")

    current_password = st.text_input(
        "Current Password",
        type="password",
        key="change_current_password",
    )

    new_password = st.text_input(
        "New Password",
        type="password",
        key="change_new_password",
        help=PASSWORD_HINT,
    )

    show_password_strength(
        password=new_password,
    )

    confirm_password = st.text_input(
        "Confirm New Password",
        type="password",
        key="change_confirm_password",
    )

    if confirm_password:
        if new_password == confirm_password:
            st.success("Passwords match.")
        else:
            st.warning("Passwords do not match.")

    submitted = st.button(
        "Update Password",
        key="change_password_submit",
        type="primary",
        use_container_width=True,
    )

    if not submitted:
        return

    if not current_password:
        st.error("Current password is required.")
        return

    if new_password != confirm_password:
        st.error("New passwords do not match.")
        return

    errors = validate_password(new_password)

    if errors:
        for error in errors:
            st.error(error)
        return

    try:
        with st.spinner("Updating password..."):

            response = requests.post(
                f"{backend_url}/api/v1/auth/change-password",
                headers={
                    "Authorization": f"Bearer {access_token}",
                },
                json={
                    "current_password": current_password,
                    "new_password": new_password,
                },
                timeout=90,
            )

        if response.status_code == 200:

            st.success(
                "Password changed successfully."
            )

            st.info(
                "Please log out and sign in using "
                "your new password."
            )

        elif response.status_code == 400:

            st.error(
                "Current password is incorrect, "
                "or the new password cannot be used."
            )

        elif response.status_code == 401:

            st.error(
                "Your session has expired. "
                "Please log in again."
            )

        elif response.status_code == 422:

            st.error(
                "The new password does not meet "
                "the password requirements."
            )

        else:

            st.error(
                f"Password update failed. "
                f"HTTP {response.status_code}"
            )

    except requests.exceptions.Timeout:

        st.error(
            "Password update request timed out."
        )

    except requests.exceptions.RequestException:

        st.error(
            "Unable to communicate with the backend."
        )