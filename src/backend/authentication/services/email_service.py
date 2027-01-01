"""
Brevo transactional email service.

Used to send password-reset OTP emails through the
Brevo HTTPS API.

Security:
- API key is loaded from backend configuration.
- API credentials are never included in error messages.
- OTP values are never logged.
- HTTPS is used instead of SMTP.
"""

import logging
import re

import requests

from src.backend.core.config import get_settings


# ==================================================
# Logger
# ==================================================

logger = logging.getLogger(__name__)


# ==================================================
# Brevo Configuration
# ==================================================

BREVO_EMAIL_API_URL = (
    "https://api.brevo.com/v3/smtp/email"
)

EMAIL_REQUEST_TIMEOUT = 15


# ==================================================
# Email Service Exception
# ==================================================

class EmailDeliveryError(Exception):
    """Raised when an OTP email cannot be submitted to Brevo."""


# ==================================================
# Send Password Reset OTP
# ==================================================

def send_password_reset_otp(
    recipient_email: str,
    otp: str,
) -> None:
    """
    Send a six-digit password-reset OTP using Brevo.

    Args:
        recipient_email:
            Registered user's email address.

        otp:
            Securely generated six-digit OTP.

    Raises:
        EmailDeliveryError:
            If configuration is missing or email delivery
            cannot be submitted successfully.
    """

    settings = get_settings()

    # ==================================================
    # Validate Brevo Configuration
    # ==================================================

    if not settings.BREVO_API_KEY:
        logger.error("Brevo API key is not configured.")
        raise EmailDeliveryError(
            "Email service is not configured."
        )

    if not settings.EMAIL_FROM_ADDRESS:
        logger.error("Brevo sender email is not configured.")
        raise EmailDeliveryError(
            "Email service is not configured."
        )

    # ==================================================
    # Validate OTP Format
    # ==================================================

    expected_length = settings.OTP_LENGTH

    if not re.fullmatch(
        rf"[0-9]{{{expected_length}}}",
        otp,
    ):
        raise ValueError(
            "Invalid OTP format."
        )

    if not recipient_email or "@" not in recipient_email:
        raise ValueError(
            "Invalid recipient email."
        )

    # ==================================================
    # Email Content
    # ==================================================

    email_subject = (
        "Agentic RAG Platform - Password Reset OTP"
    )

    email_body = (
        "Hello,\n\n"
        "We received a request to reset your password "
        "for your Agentic RAG Platform account.\n\n"
        f"Your verification code is: {otp}\n\n"
        f"This code expires in "
        f"{settings.OTP_EXPIRE_MINUTES} minutes.\n\n"
        "If you did not request a password reset, "
        "please ignore this email.\n\n"
        "For security, do not share this code "
        "with anyone.\n\n"
        "Agentic RAG Platform"
    )

    # ==================================================
    # Brevo Request Payload
    # ==================================================

    payload = {
        "sender": {
            "name": settings.EMAIL_FROM_NAME,
            "email": settings.EMAIL_FROM_ADDRESS,
        },
        "to": [
            {
                "email": recipient_email,
            }
        ],
        "subject": email_subject,
        "textContent": email_body,
    }

    headers = {
        "accept": "application/json",
        "api-key": settings.BREVO_API_KEY,
        "content-type": "application/json",
    }

    # ==================================================
    # Send Email
    # ==================================================

    try:
        response = requests.post(
            BREVO_EMAIL_API_URL,
            headers=headers,
            json=payload,
            timeout=EMAIL_REQUEST_TIMEOUT,
        )

        response.raise_for_status()

        logger.info(
            "Password-reset OTP email accepted by Brevo."
        )

    except requests.exceptions.Timeout as exc:
        logger.error(
            "Brevo email request timed out."
        )

        raise EmailDeliveryError(
            "Email service temporarily unavailable."
        ) from exc

    except requests.exceptions.RequestException as exc:
        logger.error(
            "Brevo email request failed."
        )

        raise EmailDeliveryError(
            "Unable to submit password-reset email."
        ) from exc