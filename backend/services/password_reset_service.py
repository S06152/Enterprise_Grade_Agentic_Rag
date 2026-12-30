"""
Email OTP password-reset service.

Uses:
- Secure numeric OTP generation
- HMAC-SHA256 OTP hashing
- PostgreSQL row locking
- OTP expiration and attempt limits
- Single-use reset authorization
- Existing Argon2 password hashing
"""

import hashlib
import hmac
import secrets
import uuid

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session
from streamlit import user

from backend.core.config import get_settings
from backend.core.security import hash_password
from backend.models.user import User
from backend.models.password_reset import PasswordResetToken


# ==================================================
# Exceptions
# ==================================================

class PasswordResetError(Exception):
    pass


class InvalidOTPError(PasswordResetError):
    pass


class OTPAttemptsExceededError(PasswordResetError):
    pass


class OTPCooldownError(PasswordResetError):
    pass


class InvalidResetTokenError(PasswordResetError):
    pass


# ==================================================
# Time Utilities
# ==================================================

def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc)


# ==================================================
# Configuration
# ==================================================

def get_otp_secret() -> bytes:
    settings = get_settings()

    secret = settings.OTP_HASH_SECRET

    if not secret or len(secret) < 32:
        raise PasswordResetError(
            "OTP_HASH_SECRET is not configured securely."
        )

    return secret.encode("utf-8")


# ==================================================
# OTP Generation
# ==================================================

def generate_otp() -> str:
    settings = get_settings()

    length = settings.OTP_LENGTH

    return "".join(
        str(secrets.randbelow(10))
        for _ in range(length)
    )


# ==================================================
# Secure HMAC Hashing
# ==================================================

def hash_secret(
    value: str,
    purpose: str,
    record_id: str,
) -> str:

    message = (
        f"{purpose}:{record_id}:{value}"
    ).encode("utf-8")

    return hmac.new(
        get_otp_secret(),
        message,
        hashlib.sha256,
    ).hexdigest()


# ==================================================
# Create Password Reset OTP
# ==================================================

def create_password_reset_otp(
    db: Session,
    user_id: str,
) -> str:
    """
    Create an OTP for an existing user.

    The caller is responsible for sending the OTP
    through the email service.

    Returns the plaintext OTP only to the caller.
    """

    settings = get_settings()
    now = utc_now()

    try:
        user = db.execute(
            select(User)
            .where(
                User.id == user_id,
                User.is_active.is_(True),
            )
            .with_for_update()
        ).scalar_one_or_none()

        if user is None:
            raise PasswordResetError(
                "User not found or inactive."
            )

        records = db.execute(
            select(PasswordResetToken)
            .where(
                PasswordResetToken.user_id == user_id,
                PasswordResetToken.used_at.is_(None),
            )
            .with_for_update()
        ).scalars().all()

        cooldown = timedelta(
            seconds=settings.OTP_RESEND_COOLDOWN_SECONDS
        )

        for record in records:
            if (
                not record.is_verified
                and now - ensure_utc(record.created_at) < cooldown
            ):
                raise OTPCooldownError(
                    "Please wait before requesting another OTP."
                )

        for record in records:
            record.used_at = now

        otp = generate_otp()
        record_id = str(uuid.uuid4())

        record = PasswordResetToken(
            id=record_id,
            user_id=user_id,
            token_hash=hash_secret(
                otp,
                "password-reset-otp",
                record_id,
            ),
            expires_at=now + timedelta(
                minutes=settings.OTP_EXPIRE_MINUTES
            ),
            attempts=0,
            is_verified=False,
            created_at=now,
        )

        db.add(record)
        db.commit()

        return otp

    except Exception:
        db.rollback()
        raise


# ==================================================
# Verify OTP
# ==================================================

def verify_password_reset_otp(
    db: Session,
    user_id: str,
    otp: str,
) -> str:
    """
    Verify OTP and issue a short-lived,
    single-use password-reset authorization.
    """

    settings = get_settings()
    now = utc_now()

    if (
        len(otp) != settings.OTP_LENGTH
        or not otp.isascii()
        or not otp.isdigit()
    ):
        raise InvalidOTPError(
            "Invalid verification code."
        )

    try:
        user = db.execute(
            select(User)
            .where(
                User.id == user_id,
                User.is_active.is_(True),
            )
            .with_for_update()
        ).scalar_one_or_none()

        if user is None:
            raise InvalidOTPError(
                "Invalid or expired verification code."
            )

        record = db.execute(
            select(PasswordResetToken)
            .where(
                PasswordResetToken.user_id == user_id,
                PasswordResetToken.used_at.is_(None),
                PasswordResetToken.is_verified.is_(False),
            )
            .order_by(
                PasswordResetToken.created_at.desc()
            )
            .with_for_update()
        ).scalars().first()

        if record is None:
            raise InvalidOTPError(
                "Invalid or expired verification code."
            )

        if ensure_utc(record.expires_at) <= now:
            record.used_at = now
            db.commit()

            raise InvalidOTPError(
                "Invalid or expired verification code."
            )

        if record.attempts >= settings.OTP_MAX_ATTEMPTS:
            record.used_at = now
            db.commit()

            raise OTPAttemptsExceededError(
                "Maximum OTP attempts exceeded."
            )

        expected_hash = hash_secret(
            otp,
            "password-reset-otp",
            record.id,
        )

        if not hmac.compare_digest(
            record.token_hash,
            expected_hash,
        ):
            record.attempts += 1

            if record.attempts >= settings.OTP_MAX_ATTEMPTS:
                record.used_at = now

            db.commit()

            raise InvalidOTPError(
                "Invalid or expired verification code."
            )

        # Generate reset authorization
        token_secret = secrets.token_urlsafe(48)

        reset_token = (
            f"{record.id}.{token_secret}"
        )

        record.token_hash = hash_secret(
            token_secret,
            "password-reset-authorization",
            record.id,
        )

        record.is_verified = True

        record.expires_at = now + timedelta(
            minutes=settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES
        )

        db.commit()

        return reset_token

    except Exception:
        db.rollback()
        raise


# ==================================================
# Reset Password
# ==================================================

def reset_password_with_token(
    db: Session,
    reset_token: str,
    new_password: str,
) -> None:
    """
    Update the password and consume the reset
    authorization in one database transaction.

    Password policy validation must be performed
    by the API/service before calling this function.
    """

    now = utc_now()

    try:
        record_id, token_secret = reset_token.split(".", 1)

        uuid.UUID(record_id)

        if not token_secret:
            raise ValueError("Empty token")

    except (ValueError, AttributeError):
        raise InvalidResetTokenError(
            "Invalid password-reset authorization."
        )

    try:
        record = db.execute(
            select(PasswordResetToken)
            .where(
                PasswordResetToken.id == record_id,
            )
            .with_for_update()
        ).scalar_one_or_none()

        if (
            record is None
            or not record.is_verified
            or record.used_at is not None
            or ensure_utc(record.expires_at) <= now
        ):
            raise InvalidResetTokenError(
                "Invalid or expired reset authorization."
            )

        expected_hash = hash_secret(
            token_secret,
            "password-reset-authorization",
            record.id,
        )

        if not hmac.compare_digest(
            record.token_hash,
            expected_hash,
        ):
            raise InvalidResetTokenError(
                "Invalid password-reset authorization."
            )

        user = db.execute(
            select(User)
            .where(
                User.id == record.user_id,
                User.is_active.is_(True),
            )
            .with_for_update()
        ).scalar_one_or_none()

        if user is None:
            raise InvalidResetTokenError(
                "Invalid password-reset authorization."
            )

        # Use the application's existing Argon2 function.
        user.hashed_password = hash_password(new_password)

        # Invalidate all previously issued JWT access tokens
        user.token_version += 1

        # Consume reset authorization.
        record.used_at = now

        # Invalidate other outstanding reset records.
        other_records = db.execute(
            select(PasswordResetToken)
            .where(
                PasswordResetToken.user_id == user.id,
                PasswordResetToken.id != record.id,
                PasswordResetToken.used_at.is_(None),
            )
            .with_for_update()
        ).scalars().all()

        for other_record in other_records:
            other_record.used_at = now

        # Atomic password update and token consumption.
        db.commit()

    except Exception:
        db.rollback()
        raise