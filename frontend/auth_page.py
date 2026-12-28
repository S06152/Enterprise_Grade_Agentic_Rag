import requests
import streamlit as st


PASSWORD_RULES = """
**Password requirements**

- Minimum 12 characters
- At least one lowercase letter
- At least one uppercase letter
- At least one number
- At least one special character
"""


def show_auth_page(backend_url: str):

    st.title("Agentic RAG Platform")

    st.caption(
        "Secure Login and Registration"
    )

    tab_login, tab_register, tab_reset = st.tabs(
        ["Login", "Register", "Forgot Password"]
    )

    with tab_login:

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

        if submitted:

            try:
                response = requests.post(
                    f"{backend_url}/api/v1/auth/login",
                    json={
                        "email": email,
                        "password": password,
                    },
                    timeout=90,
                )

                if response.status_code == 200:

                    data = response.json()

                    st.session_state["access_token"] = (
                        data["access_token"]
                    )

                    st.rerun()

                elif response.status_code == 401:

                    st.error(
                        "Invalid email or password."
                    )

                else:

                    st.error(
                        f"Login failed. Backend returned HTTP "
                        f"{response.status_code}."
                    )

            except requests.RequestException:
                st.error(
                    "Unable to connect to the backend."
                )

    with tab_register:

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
            )

            submitted = st.form_submit_button(
                "Register"
            )

        if submitted:

            if password != confirm_password:

                st.error(
                    "Passwords do not match."
                )

            else:

                try:
                    response = requests.post(
                        f"{backend_url}/api/v1/auth/register",
                        json={
                            "email": email,
                            "password": password,
                        },
                        timeout=90,
                    )

                    if response.status_code == 201:

                        st.success(
                            "Registration successful. "
                            "Please select Login."
                        )

                    elif response.status_code == 422:

                        st.error(
                            "Check the email and password requirements."
                        )

                    elif response.status_code == 409:

                        st.error(
                            "Registration could not be completed."
                        )

                    else:

                        st.error(
                            "Registration is unavailable."
                        )

                except requests.RequestException:
                    st.error(
                        "Unable to connect to the backend."
                    )

    with tab_reset:

        st.subheader("Forgot Password")

        with st.form("forgot_password_form"):

            email = st.text_input(
                "Registered email address",
                key="reset_email",
            )

            submitted = st.form_submit_button(
                "Send Reset Link"
            )

        if submitted:

            try:
                requests.post(
                    f"{backend_url}/api/v1/auth/forgot-password",
                    json={"email": email},
                    timeout=30,
                )

                st.info(
                    "If the account exists, password-reset "
                    "instructions will be sent."
                )

            except requests.RequestException:
                st.error(
                    "Unable to process the request."
                )