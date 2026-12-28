import os

import requests
import streamlit as st


st.set_page_config(
    page_title="User Registration",
    page_icon="👤",
    layout="centered",
)


def get_backend_url() -> str:

    return str(
        st.secrets.get(
            "BACKEND_URL",
            os.getenv("BACKEND_URL", ""),
        )
    ).rstrip("/")


st.title("User Registration")

st.caption("Agentic RAG Platform")

st.info(
    "All new users are automatically assigned "
    "the Employee role."
)


with st.form("registration_form"):

    email = st.text_input(
        "Email address"
    )

    password = st.text_input(
        "Password",
        type="password",
    )

    confirm_password = st.text_input(
        "Confirm password",
        type="password",
    )

    submitted = st.form_submit_button(
        "Register"
    )


if submitted:

    if not email or not password:

        st.error(
            "Email and password are required."
        )

    elif password != confirm_password:

        st.error(
            "Passwords do not match."
        )

    else:

        backend_url = get_backend_url()

        if not backend_url:

            st.error(
                "Backend URL is not configured."
            )

        else:

            try:

                with st.spinner(
                    "Registering user..."
                ):

                    response = requests.post(
                        f"{backend_url}/api/v1/auth/register",
                        json={
                            "email": email,
                            "password": password,
                        },
                        timeout=90,
                    )

                if response.status_code == 201:

                    data = response.json()

                    st.success(
                        "Registration successful."
                    )

                    st.write(
                        f"Email: {data['email']}"
                    )

                    st.write(
                        f"Assigned role: {data['role']}"
                    )

                elif response.status_code == 409:

                    st.error(
                        "Registration could not be completed. "
                        "The email may already be registered."
                    )

                elif response.status_code == 422:

                    st.error(
                        "Invalid registration details. "
                        "Check the email and password requirements."
                    )

                elif response.status_code == 503:

                    st.error(
                        "Registration is unavailable."
                    )

                else:

                    st.error(
                        f"Registration failed: "
                        f"HTTP {response.status_code}"
                    )

            except requests.exceptions.Timeout:

                st.error(
                    "Registration request timed out."
                )

            except requests.exceptions.RequestException:

                st.error(
                    "Unable to connect to the backend."
                )