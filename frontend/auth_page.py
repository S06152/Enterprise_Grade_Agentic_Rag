import re

import requests
import streamlit as st


# ==================================================
# Password Requirements
# ==================================================

PASSWORD_RULES = """
**Password requirements**

- Minimum 12 characters
- At least one lowercase letter
- At least one uppercase letter
- At least one number
- At least one special character
"""


def validate_password(password: str) -> list[str]:
    """Validate password complexity."""

    errors = []

    if len(password) < 12:
        errors.append(
            "Password must contain at least 12 characters."
        )

    if len(password) > 128:
        errors.append(
            "Password must not exceed 128 characters."
        )

    if not re.search(r"[a-z]", password):
        errors.append(
            "Password must contain a lowercase letter."
        )

    if not re.search(r"[A-Z]", password):
        errors.append(
            "Password must contain an uppercase letter."
        )

    if not re.search(r"\d", password):
        errors.append(
            "Password must contain a number."
        )

    if not re.search(r"[^A-Za-z0-9]", password):
        errors.append(
            "Password must contain a special character."
        )

    return errors


# ==================================================
# Login
# ==================================================

def show_login(backend_url: str) -> None:

    st.subheader("Login")

    with st.form("login_form"):

        email = st.text_input(
            "Email",
            key="login_email",
        )

        password = st.text_input(
            "Password",
            type="password",
            key="login_password",
        )

        submitted = st.form_submit_button(
            "Login"
        )

    if not submitted:
        return

    if not email.strip() or not password:
        st.error("Email and password are required.")
        return

    try:
        with st.spinner("Signing in..."):

            response = requests.post(
                f"{backend_url}/api/v1/auth/login",
                json={
                    "email": email.strip(),
                    "password": password,
                },
                timeout=90,
            )

        if response.status_code == 200:

            try:
                data = response.json()
            except ValueError:
                st.error(
                    "Login API returned invalid JSON."
                )
                return

            access_token = data.get("access_token")

            if not isinstance(access_token, str) or not access_token:
                st.error(
                    "Login API did not return an access token. "
                    "Check the backend login implementation."
                )
                return

            st.session_state["access_token"] = access_token

            st.rerun()

        elif response.status_code == 401:
            st.error("Invalid email or password.")

        elif response.status_code == 422:
            st.error(
                "Please enter a valid email address and password."
            )

        elif response.status_code == 404:
            st.error(
                "Login endpoint not found. "
                "Check the FastAPI router."
            )

        elif response.status_code == 503:
            st.error(
                "Login service is temporarily unavailable."
            )

        else:
            st.error(
                f"Login failed. Backend returned HTTP "
                f"{response.status_code}."
            )

    except requests.exceptions.Timeout:
        st.error(
            "Login request timed out. "
            "Render may still be starting."
        )

    except requests.exceptions.RequestException:
        st.error(
            "Unable to communicate with the backend."
        )


# ==================================================
# Registration
# ==================================================

def show_registration(backend_url: str) -> None:

    st.subheader("Create Account")

    st.markdown(PASSWORD_RULES)

    with st.form("register_form"):

        email = st.text_input(
            "Email",
            key="register_email",
        )

        password = st.text_input(
            "Password",
            type="password",
            key="register_password",
        )

        confirm_password = st.text_input(
            "Confirm Password",
            type="password",
            key="confirm_password",
        )

        submitted = st.form_submit_button(
            "Register"
        )

    if not submitted:
        return

    if not email.strip():
        st.error("Email is required.")
        return

    if password != confirm_password:
        st.error("Passwords do not match.")
        return

    password_errors = validate_password(password)

    if password_errors:
        for error in password_errors:
            st.error(error)
        return

    try:
        with st.spinner("Creating account..."):

            response = requests.post(
                f"{backend_url}/api/v1/auth/register",
                json={
                    "email": email.strip(),
                    "password": password,
                },
                timeout=90,
            )

        if response.status_code == 201:

            st.success(
                "Registration successful. "
                "Your account has been assigned the Employee role."
            )

            st.info(
                "Select the Login tab to sign in."
            )

        elif response.status_code == 409:
            st.error(
                "Registration could not be completed. "
                "The email may already be registered."
            )

        elif response.status_code == 422:
            st.error(
                "Registration details are invalid. "
                "Check the email and password requirements."
            )

        elif response.status_code == 503:
            st.error(
                "Registration is currently unavailable."
            )

        else:
            st.error(
                f"Registration failed. Backend returned HTTP "
                f"{response.status_code}."
            )

    except requests.exceptions.Timeout:
        st.error(
            "Registration request timed out."
        )

    except requests.exceptions.RequestException:
        st.error(
            "Unable to communicate with the backend."
        )


# ==================================================
# Forgot Password
# ==================================================

def show_forgot_password(backend_url: str) -> None:

    st.subheader("Forgot Password")

    st.write(
        "Enter your registered email address to request "
        "password-reset instructions."
    )

    with st.form("forgot_password_form"):

        email = st.text_input(
            "Registered email address",
            key="reset_email",
        )

        submitted = st.form_submit_button(
            "Send Reset Link"
        )

    if not submitted:
        return

    if not email.strip():
        st.error("Email address is required.")
        return

    try:
        with st.spinner("Processing request..."):

            response = requests.post(
                f"{backend_url}/api/v1/auth/forgot-password",
                json={
                    "email": email.strip(),
                },
                timeout=30,
            )

        if response.status_code in (200, 202):

            st.info(
                "If the account exists, password-reset "
                "instructions will be sent."
            )

        elif response.status_code == 404:

            st.error(
                "Forgot Password is not yet available. "
                "The backend endpoint has not been implemented."
            )

        elif response.status_code == 422:

            st.error(
                "Please enter a valid email address."
            )

        elif response.status_code == 429:

            st.warning(
                "Too many requests. Please try again later."
            )

        elif response.status_code == 503:

            st.error(
                "Password-reset service is temporarily unavailable."
            )

        else:

            st.error(
                "Unable to process the password-reset request."
            )

    except requests.exceptions.Timeout:
        st.error(
            "Password-reset request timed out."
        )

    except requests.exceptions.RequestException:
        st.error(
            "Unable to communicate with the backend."
        )


# ==================================================
# Combined Authentication Page
# ==================================================

def show_auth_page(backend_url: str) -> None:
    """Display Login, Register, and Forgot Password tabs."""

    st.title("Agentic RAG Platform")

    st.caption(
        "Secure Login and Registration"
    )

    tab_login, tab_register, tab_reset = st.tabs(
        [
            "Login",
            "Register",
            "Forgot Password",
        ]
    )

    with tab_login:
        show_login(backend_url)

    with tab_register:
        show_registration(backend_url)

    with tab_reset:
        show_forgot_password(backend_url)