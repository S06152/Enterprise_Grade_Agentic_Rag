"""
Email OTP-based Forgot Password interface.

Workflow:
1. Enter registered email
2. Request OTP
3. Verify OTP
4. Enter new password
5. Reset password
6. Return to Login
"""

import requests
import streamlit as st

from src.frontend.password_management.password_strength import (
    PASSWORD_HINT,
    validate_password,
    show_password_strength,
)


# ==================================================
# Configuration
# ==================================================

REQUEST_TIMEOUT = 90

GENERIC_OTP_MESSAGE = (
    "If this email is registered, a verification "
    "code will be sent."
)


# ==================================================
# Session State Initialization
# ==================================================

def initialize_password_reset_state() -> None:
    """Initialize password-reset session state."""

    defaults = {
        "reset_step": "email",
        "reset_email": "",
        "reset_token": None,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


# ==================================================
# Clear Password Reset State
# ==================================================

def clear_password_reset_state() -> None:
    """Clear password-reset session state."""

    keys = [
        "reset_step",
        "reset_email",
        "reset_token",
        "forgot_email_input",
        "forgot_otp_input",
        "forgot_new_password",
        "forgot_confirm_password",
    ]

    for key in keys:
        st.session_state.pop(key, None)


# ==================================================
# Backend Request Helper
# ==================================================

def post_reset_request(
    backend_url: str,
    endpoint: str,
    payload: dict,
):
    """Send a password-reset request to FastAPI."""

    try:
        response = requests.post(
            f"{backend_url}/api/v1/auth/{endpoint}",
            json=payload,
            timeout=REQUEST_TIMEOUT,
        )

        return response

    except requests.exceptions.Timeout:
        st.error(
            "Request timed out. "
            "The backend may still be starting."
        )

    except requests.exceptions.RequestException:
        st.error(
            "Unable to communicate with the backend."
        )

    return None


# ==================================================
# Step 1: Request Email OTP
# ==================================================

def show_request_otp(
    backend_url: str,
) -> None:
    """Display the email OTP request form."""

    st.subheader("Forgot Password")

    st.info(
        "Enter your registered email address "
        "to receive a six-digit verification code."
    )

    email = st.text_input(
        "Registered Email Address",
        placeholder="Enter your registered email",
        key="forgot_email_input",
    )

    submitted = st.button(
        "Send OTP",
        key="forgot_send_otp",
        type="primary",
        use_container_width=True,
    )

    if not submitted:
        return

    email = email.strip().lower()

    if not email:
        st.error("Email address is required.")
        return

    if "@" not in email:
        st.error("Enter a valid email address.")
        return

    with st.spinner("Processing OTP request..."):
        response = post_reset_request(
            backend_url=backend_url,
            endpoint="forgot-password",
            payload={
                "email": email,
            },
        )

    if response is None:
        return

    if response.status_code == 200:
        st.session_state["reset_email"] = email
        st.session_state["reset_step"] = "verify"
        st.rerun()

    elif response.status_code == 422:
        st.error(
            "Enter a valid email address."
        )

    elif response.status_code == 429:
        st.warning(
            "Too many requests. "
            "Please try again later."
        )

    elif response.status_code == 503:
        st.error(
            "Password recovery is temporarily unavailable."
        )

    else:
        st.error(
            "Unable to process your request. "
            "Please try again later."
        )


# ==================================================
# Step 2: Verify Email OTP
# ==================================================

def show_verify_otp(
    backend_url: str,
) -> None:
    """Display the OTP verification form."""

    st.subheader("Verify Email OTP")

    st.info(GENERIC_OTP_MESSAGE)

    st.write(
        "Enter the six-digit OTP sent to your email."
    )

    otp = st.text_input(
        "Verification Code",
        placeholder="Enter 6-digit OTP",
        max_chars=6,
        key="forgot_otp_input",
    )

    submitted = st.button(
        "Verify OTP",
        key="forgot_verify_otp",
        type="primary",
        use_container_width=True,
    )

    if submitted:

        if (
            len(otp) != 6
            or not otp.isascii()
            or not otp.isdigit()
        ):
            st.error(
                "OTP must contain exactly six digits."
            )

        else:
            with st.spinner("Verifying OTP..."):
                response = post_reset_request(
                    backend_url=backend_url,
                    endpoint="verify-reset-otp",
                    payload={
                        "email": st.session_state["reset_email"],
                        "otp": otp,
                    },
                )

            if response is not None:

                if response.status_code == 200:

                    try:
                        data = response.json()

                    except ValueError:
                        st.error(
                            "Invalid response from authentication service."
                        )
                        return

                    reset_token = data.get("reset_token")

                    if (
                        not isinstance(reset_token, str)
                        or not reset_token
                    ):
                        st.error(
                            "Reset authorization was not received."
                        )
                        return

                    st.session_state["reset_token"] = reset_token
                    st.session_state["reset_step"] = "password"

                    st.rerun()

                elif response.status_code in (400, 401):
                    st.error(
                        "Invalid or expired OTP."
                    )

                elif response.status_code == 429:
                    st.warning(
                        "Too many attempts. "
                        "Please try again later."
                    )

                else:
                    st.error(
                        "OTP verification failed."
                    )

    st.divider()

    if st.button(
        "Request Another OTP",
        key="forgot_request_another",
    ):
        st.session_state["reset_step"] = "email"
        st.session_state["reset_token"] = None
        st.rerun()


# ==================================================
# Step 3: Reset Password
# ==================================================

def show_reset_password(
    backend_url: str,
) -> None:
    """Display the new-password form."""

    st.subheader("Set New Password")

    st.success(
        "OTP verified successfully."
    )

    email = st.session_state.get(
        "reset_email",
        "",
    )

    new_password = st.text_input(
        "New Password",
        type="password",
        placeholder="Enter your new password",
        key="forgot_new_password",
        help=PASSWORD_HINT,
    )

    show_password_strength(
        password=new_password,
        email=email,
    )

    confirm_password = st.text_input(
        "Confirm New Password",
        type="password",
        placeholder="Confirm your new password",
        key="forgot_confirm_password",
    )

    submitted = st.button(
        "Reset Password",
        key="forgot_reset_submit",
        type="primary",
        use_container_width=True,
    )

    if not submitted:
        return

    if new_password != confirm_password:
        st.error(
            "Passwords do not match."
        )
        return

    password_errors = validate_password(
        new_password
    )

    if password_errors:
        for error in password_errors:
            st.error(error)
        return

    reset_token = st.session_state.get(
        "reset_token"
    )

    if not reset_token:
        st.error(
            "Reset authorization has expired. "
            "Please request another OTP."
        )
        return

    with st.spinner("Updating password..."):
        response = post_reset_request(
            backend_url=backend_url,
            endpoint="reset-password",
            payload={
                "reset_token": reset_token,
                "new_password": new_password,
            },
        )

    if response is None:
        return

    if response.status_code == 200:
        clear_password_reset_state()

        st.session_state["reset_step"] = "complete"
        st.rerun()

    elif response.status_code == 400:
        st.error(
            "Password reset was rejected. "
            "The authorization may have expired, "
            "or the new password may match the old one."
        )

    elif response.status_code == 422:
        st.error(
            "Password does not meet the requirements."
        )

    elif response.status_code == 429:
        st.warning(
            "Too many requests. Please try again later."
        )

    else:
        st.error(
            "Unable to reset password."
        )


# ==================================================
# Step 4: Password Reset Complete
# ==================================================

def show_reset_complete() -> None:
    """Display password-reset success message."""

    st.success(
        "Password reset successfully!"
    )

    st.info(
        "You can now log in using your new password."
    )


# ==================================================
# Main Forgot Password Interface
# ==================================================

def show_forgot_password_page(
    backend_url: str,
) -> None:
    """Render the current password-reset step."""

    initialize_password_reset_state()

    step = st.session_state["reset_step"]

    if step == "email":
        show_request_otp(backend_url)

    elif step == "verify":
        show_verify_otp(backend_url)

    elif step == "password":
        show_reset_password(backend_url)

    elif step == "complete":
        show_reset_complete()

    else:
        st.session_state["reset_step"] = "email"
        st.rerun()