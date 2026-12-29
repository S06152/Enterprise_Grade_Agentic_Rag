import re

import requests
import streamlit as st


# ==================================================
# Password Requirements
# ==================================================

PASSWORD_RULES = """
**Password requirements**

- Minimum 8 characters
- Maximum 20 characters
- At least one lowercase letter
- At least one uppercase letter
- At least one number
- At least one special character
"""

PASSWORD_HINT = (
    "Use 8-20 characters with at least one uppercase letter, "
    "one lowercase letter, one number, and one special character."
)


# ==================================================
# Password Validation
# ==================================================

def validate_password(password: str) -> list[str]:
    """Validate the registration password policy."""

    errors = []

    if len(password) < 8:
        errors.append(
            "Password must contain at least 8 characters."
        )

    if len(password) > 20:
        errors.append(
            "Password must not exceed 20 characters."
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
# Password Strength
# ==================================================

def get_password_strength(password: str) -> str:
    """Classify password strength for UI feedback."""

    if not password:
        return ""

    if validate_password(password):
        return "Weak"

    length = len(password)

    if length <= 11:
        return "Medium"

    if length <= 15:
        return "Strong"

    return "Very Strong"


def show_password_strength(password: str) -> None:
    """Display the password-strength indicator."""

    if not password:
        return

    strength = get_password_strength(password)

    strength_config = {
        "Weak": {
            "color": "#dc3545",
            "progress": 25,
        },
        "Medium": {
            "color": "#f59e0b",
            "progress": 50,
        },
        "Strong": {
            "color": "#16a34a",
            "progress": 75,
        },
        "Very Strong": {
            "color": "#087f5b",
            "progress": 100,
        },
    }

    config = strength_config[strength]

    st.markdown(
        f"""
        <div style="
            color: {config['color']};
            font-weight: 700;
            margin-top: 5px;
            margin-bottom: 5px;
        ">
            Password Strength: {strength}
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.progress(config["progress"])


# ==================================================
# Authentication Page Styling
# ==================================================

def apply_auth_styles() -> None:
    """Apply the blue-and-white authentication design."""

    st.markdown(
        """
        <style>

        /* Background */

        .stApp {
            background:
                radial-gradient(
                    ellipse at 95% 10%,
                    #d3e6ff 0%,
                    transparent 42%
                ),
                radial-gradient(
                    ellipse at 0% 90%,
                    #bddaff 0%,
                    transparent 42%
                ),
                linear-gradient(
                    135deg,
                    #f5f9ff 0%,
                    #e2efff 55%,
                    #c8e1ff 100%
                );
        }

        /* Streamlit header */

        [data-testid="stHeader"] {
            background: transparent;
        }

        /* Hide sidebar on authentication page */

        [data-testid="stSidebar"] {
            display: none;
        }

        /* Main container */

        [data-testid="stMainBlockContainer"] {
            max-width: 760px;
            padding-top: 2rem;
            padding-bottom: 3rem;
        }

        /* Authentication card */

        .st-key-auth_card {
            background: #ffffff;
            border-radius: 18px;
            padding: 28px 32px 30px;
            box-shadow:
                0 14px 35px rgba(24, 85, 165, 0.17);
            border: 1px solid #e5efff;
        }

        /* Logo */

        .auth-logo {
            text-align: center;
            font-size: 65px;
            line-height: 1.2;
            margin-bottom: 4px;
        }

        /* Welcome / Sign Up heading */

        .auth-welcome {
            text-align: center;
            color: #09245a;
            font-size: 38px;
            font-weight: 800;
            margin-bottom: 12px;
        }

        /* Application title */

        .auth-title {
            background: #deebff;
            border-radius: 9px;
            padding: 13px 12px;
            text-align: center;
            color: #09245a;
            font-size: 22px;
            font-weight: 750;
            margin-bottom: 18px;
        }

        /* Decorative divider */

        .auth-divider {
            text-align: center;
            color: #1764d8;
            font-size: 17px;
            margin: 6px 0 18px;
            border-bottom: 1px solid #d2def0;
            line-height: 0.1em;
        }

        .auth-divider span {
            background: white;
            padding: 0 12px;
        }

        /* Labels */

        .st-key-auth_card label {
            color: #172c52 !important;
            font-size: 17px !important;
            font-weight: 650 !important;
        }

        /* Inputs */

        .st-key-auth_card
        [data-testid="stTextInput"] input {
            border-radius: 8px;
            min-height: 46px;
            color: #102a56;
            background: #ffffff;
        }

        .st-key-auth_card
        [data-testid="stTextInput"] input::placeholder {
            color: #8995ad;
        }

        /* Primary buttons */

        .st-key-auth_card
        [data-testid="stButton"] button[kind="primary"] {
            width: 100%;
            min-height: 48px;
            background: #145bd1;
            color: white;
            border-radius: 8px;
            font-size: 19px;
            font-weight: 700;
            border: none;
        }

        .st-key-auth_card
        [data-testid="stButton"] button[kind="primary"]:hover {
            background: #084bb5;
            color: white;
        }

        /* Secondary buttons */

        .st-key-auth_card
        [data-testid="stButton"] button[kind="secondary"] {
            border: none;
            background: transparent;
            color: #1261d7;
            font-weight: 700;
        }

        .st-key-auth_card
        [data-testid="stButton"] button[kind="secondary"]:hover {
            color: #0648a7;
            background: #eef5ff;
        }

        /* Mobile layout */

        @media (max-width: 640px) {

            .st-key-auth_card {
                padding: 18px 15px;
            }

            .auth-welcome {
                font-size: 30px;
            }

            .auth-title {
                font-size: 17px;
            }
        }

        </style>
        """,
        unsafe_allow_html=True,
    )


# ==================================================
# Login
# ==================================================

def show_login(backend_url: str) -> None:
    """Display login with password-strength feedback."""

    email = st.text_input(
        "Email Address",
        placeholder="Enter your email address",
        key="login_email",
    )

    password = st.text_input(
        "Password",
        type="password",
        placeholder="Enter your password",
        key="login_password",
        help=PASSWORD_HINT,
    )

    show_password_strength(password)

    submitted = st.button(
        "Log In →",
        key="login_submit",
        type="primary",
        use_container_width=True,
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

            if (
                not isinstance(access_token, str)
                or not access_token
            ):
                st.error(
                    "Login API did not return an access token."
                )
                return

            st.session_state["access_token"] = access_token

            st.rerun()

        elif response.status_code == 401:
            st.error("Invalid email or password.")

        elif response.status_code == 422:
            st.error("Please enter valid login details.")

        elif response.status_code == 404:
            st.error("Login endpoint was not found.")

        elif response.status_code == 503:
            st.error(
                "Login service is temporarily unavailable."
            )

        else:
            st.error(
                f"Login failed. HTTP {response.status_code}."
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
    """Display registration with password-strength feedback."""

    st.markdown(PASSWORD_RULES)

    email = st.text_input(
        "Email Address",
        placeholder="Enter your email address",
        key="register_email",
    )

    password = st.text_input(
        "Password",
        type="password",
        placeholder="Create a password",
        key="register_password",
        help=PASSWORD_HINT,
    )

    show_password_strength(password)

    confirm_password = st.text_input(
        "Confirm Password",
        type="password",
        placeholder="Confirm your password",
        key="confirm_password",
    )

    if confirm_password:

        if password == confirm_password:
            st.success("Passwords match.")

        else:
            st.warning("Passwords do not match.")

    submitted = st.button(
        "Create Account",
        key="register_submit",
        type="primary",
        use_container_width=True,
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
                "Select Back to Login to sign in."
            )

        elif response.status_code == 409:

            st.error(
                "Registration could not be completed. "
                "The email may already be registered."
            )

        elif response.status_code == 422:

            st.error(
                "Registration details are invalid. "
                "Check the password requirements."
            )

        elif response.status_code == 503:

            st.error(
                "Registration is currently unavailable."
            )

        else:

            st.error(
                f"Registration failed. HTTP {response.status_code}."
            )

    except requests.exceptions.Timeout:
        st.error("Registration request timed out.")

    except requests.exceptions.RequestException:
        st.error(
            "Unable to communicate with the backend."
        )


# ==================================================
# Authentication Navigation
# ==================================================

def set_auth_view(view: str) -> None:
    """Switch between login and registration."""

    st.session_state["auth_view"] = view


# ==================================================
# Combined Authentication Page
# ==================================================

def show_auth_page(backend_url: str) -> None:
    """Display the styled authentication interface."""

    apply_auth_styles()

    if "auth_view" not in st.session_state:
        st.session_state["auth_view"] = "login"

    view = st.session_state["auth_view"]

    with st.container(key="auth_card"):

        st.markdown(
            '<div class="auth-logo">📄🔎</div>',
            unsafe_allow_html=True,
        )

        if view == "login":

            st.markdown(
                '<div class="auth-welcome">Welcome</div>',
                unsafe_allow_html=True,
            )

        else:

            st.markdown(
                '<div class="auth-welcome">Sign Up</div>',
                unsafe_allow_html=True,
            )

        st.markdown(
            """
            <div class="auth-title">
                Enterprise Grade Agentic RAG
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            """
            <div class="auth-divider">
                <span>◆</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if view == "login":

            show_login(backend_url)

            st.button(
                "Forgot Password?",
                key="forgot_password_disabled",
                disabled=True,
                help="Password reset is not available yet.",
            )

            st.divider()

            col1, col2 = st.columns([2, 1])

            with col1:
                st.markdown(
                    "Don't have an account?"
                )

            with col2:
                st.button(
                    "Sign Up",
                    key="signup_navigation",
                    on_click=set_auth_view,
                    args=("register",),
                )

        else:

            show_registration(backend_url)

            st.divider()

            st.button(
                "← Back to Login",
                key="login_navigation",
                on_click=set_auth_view,
                args=("login",),
            )