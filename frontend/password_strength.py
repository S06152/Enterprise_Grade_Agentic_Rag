import re
import html

import streamlit as st

from zxcvbn import zxcvbn


# ==================================================
# Password Policy
# ==================================================

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 20


PASSWORD_HINT = (
    "Use 8-20 characters with uppercase and lowercase "
    "letters, a number, and a special character."
)


PASSWORD_RULES = """
**Password requirements**

- Minimum 8 characters
- Maximum 20 characters
- At least one lowercase letter
- At least one uppercase letter
- At least one number
- At least one special character
"""


# ==================================================
# Password Validation
# ==================================================

def validate_password(password: str) -> list[str]:
    """Validate the registration password policy."""

    errors = []

    if len(password) < MIN_PASSWORD_LENGTH:
        errors.append(
            "Password must contain at least 8 characters."
        )

    if len(password) > MAX_PASSWORD_LENGTH:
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
# Password Strength Estimation
# ==================================================

def estimate_password_strength(
    password: str,
    email: str = "",
) -> dict:
    """
    Estimate password strength using zxcvbn.

    Detects predictable patterns, dictionary words,
    repeated sequences, and commonly used passwords.
    """

    if not password:
        return {
            "score": 0,
            "label": "",
            "color": "#dc3545",
            "segments": 0,
            "feedback": "",
        }

    user_inputs = []

    if email:
        email_name = email.split("@")[0]

        if email_name:
            user_inputs.append(email_name)

    result = zxcvbn(
        password,
        user_inputs=user_inputs,
    )

    score = result["score"]

    strength_levels = {
        0: ("Weak", "#dc3545", 1),
        1: ("Weak", "#dc3545", 1),
        2: ("Medium", "#f59e0b", 2),
        3: ("Strong", "#16a34a", 3),
        4: ("Very Strong", "#087f5b", 4),
    }

    label, color, segments = strength_levels[score]

    feedback_data = result.get("feedback", {})

    warning = feedback_data.get("warning", "")

    suggestions = feedback_data.get(
        "suggestions",
        [],
    )

    feedback_parts = []

    if warning:
        feedback_parts.append(warning)

    if suggestions:
        feedback_parts.extend(suggestions[:2])

    feedback = " ".join(feedback_parts)

    return {
        "score": score,
        "label": label,
        "color": color,
        "segments": segments,
        "feedback": feedback,
    }


# ==================================================
# Password Strength Indicator
# ==================================================

def show_password_strength(
    password: str,
    email: str = "",
) -> None:
    """
    Display a four-segment password-strength indicator.

    Intended for registration, password reset,
    and password change.
    """

    if not password:
        return

    result = estimate_password_strength(
        password=password,
        email=email,
    )

    color = result["color"]
    label = result["label"]
    segments = result["segments"]

    bars = ""

    for index in range(4):

        background = (
            color
            if index < segments
            else "#e5e7eb"
        )

        bars += (
            f'<div style="flex:1;height:9px;'
            f'background:{background};'
            f'border-radius:6px;"></div>'
        )

    st.markdown(
        f"""
        <div style="margin-top:12px;margin-bottom:12px;">

            <div style="
                font-weight:700;
                color:#172c52;
                margin-bottom:9px;
            ">
                Password strength
            </div>

            <div style="
                display:flex;
                gap:5px;
                width:100%;
            ">
                {bars}
            </div>

            <div style="
                color:{color};
                font-weight:700;
                margin-top:9px;
            ">
                {label} password
            </div>

        </div>
        """,
        unsafe_allow_html=True,
    )

    if result["feedback"]:
        st.caption(
            html.unescape(result["feedback"])
        )

    errors = validate_password(password)

    if errors:
        st.caption(
            "The password must also satisfy all "
            "registration requirements."
        )