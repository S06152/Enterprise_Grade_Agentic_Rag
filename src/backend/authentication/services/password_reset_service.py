"""
Email OTP-based password reset service.

Security features:
- Cryptographically secure numeric OTP
- HMAC-SHA256 hashing
- OTP expiration
- Maximum verification attempts
- Resend cooldown
- PostgreSQL row locking
- Single-use reset authorization
- Existing password policy validation
- Argon2 password hashing
- JWT token-version invalidation
"""

import hashlib
import hmac
import secrets
import uuid

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.backend.core.config import get_settings

from src.backend.core.security.security import (
    hash_password,
    verify_password,
)

from src.backend.authentication.models.user import User

from src.backend.authentication.models.password_reset import (
    PasswordResetToken,
)

from src.backend.authentication.services.password_service import (
    validate_new_password,
)


# ==================================================
# Service Exceptions
# ==================================================

class PasswordResetError(Exception):
    """Base password-reset exception."""


class InvalidOTPError(PasswordResetError):
    """Invalid or expired OTP."""


class OTPAttemptsExceededError(PasswordResetError):
    """Maximum OTP verification attempts exceeded."""


class OTPCooldownError(PasswordResetError):
    """OTP resend cooldown is active."""


class InvalidResetTokenError(PasswordResetError):
    """Invalid or expired reset authorization."""


# ==================================================
# UTC Time Utilities
# ==================================================

def utc_now() -> datetime:
    """Return current UTC datetime."""

    return datetime.now(timezone.utc)


def ensure_utc(value: datetime) -> datetime:
    """Normalize datetime values to UTC."""

    if value.tzinfo is None:
        return value.replace(
            tzinfo=timezone.utc,
        )

    return value.astimezone(
        timezone.utc,
    )


# ==================================================
# OTP Secret Configuration
# ==================================================

def get_otp_secret() -> bytes:
    """Retrieve the configured OTP hashing secret."""

    settings = get_settings()

    secret = settings.OTP_HASH_SECRET

    if not secret or len(secret) < 32:
        raise PasswordResetError(
            "OTP hashing configuration is invalid."
        )

    return secret.encode("utf-8")


# ==================================================
# Generate Secure OTP
# ==================================================

def generate_otp() -> str:
    """Generate a secure numeric OTP."""

    settings = get_settings()

    return "".join(
        str(secrets.randbelow(10))
        for _ in range(settings.OTP_LENGTH)
    )


# ==================================================
# Secure HMAC Hashing
# ==================================================

def hash_secret(
    value: str,
    purpose: str,
    record_id: str,
) -> str:
    """Create a purpose-separated HMAC-SHA256 hash."""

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
    Generate and store a password-reset OTP.

    The plaintext OTP is returned only for
    immediate delivery through the email service.
    """

    settings = get_settings()

    try:
        # Serialize OTP creation for the same user.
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

        now = utc_now()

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

        # Enforce resend cooldown.
        for record in records:

            if record.is_verified:
                continue

            created_at = ensure_utc(
                record.created_at
            )

            if now - created_at < cooldown:
                raise OTPCooldownError(
                    "Please wait before requesting another OTP."
                )

        # Invalidate previous OTPs and reset authorizations.
        for record in records:
            record.used_at = now

        otp = generate_otp()

        record_id = str(uuid.uuid4())

        record = PasswordResetToken(
            id=record_id,
            user_id=user_id,
            token_hash=hash_secret(
                value=otp,
                purpose="password-reset-otp",
                record_id=record_id,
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
# Invalidate OTP After Email Delivery Failure
# ==================================================

def invalidate_pending_reset_otp(
    db: Session,
    user_id: str,
) -> None:
    """
    Invalidate pending OTPs after email delivery failure.

    The caller should invoke this when Brevo
    rejects the OTP email.
    """

    try:
        # Keep the same locking order as OTP creation.
        user = db.execute(
            select(User)
            .where(User.id == user_id)
            .with_for_update()
        ).scalar_one_or_none()

        if user is None:
            db.rollback()
            return

        records = db.execute(
            select(PasswordResetToken)
            .where(
                PasswordResetToken.user_id == user_id,
                PasswordResetToken.used_at.is_(None),
                PasswordResetToken.is_verified.is_(False),
            )
            .with_for_update()
        ).scalars().all()

        now = utc_now()

        for record in records:
            record.used_at = now

        db.commit()

    except Exception:
        db.rollback()
        raise


# ==================================================
# Verify Password Reset OTP
# ==================================================

def verify_password_reset_otp(
    db: Session,
    user_id: str,
    otp: str,
) -> str:
    """
    Verify OTP and issue a short-lived,
    single-use reset authorization.
    """

    settings = get_settings()

    if (
        len(otp) != settings.OTP_LENGTH
        or not otp.isascii()
        or not otp.isdigit()
    ):
        raise InvalidOTPError(
            "Invalid verification code."
        )

    error_type = None
    reset_token = None

    try:
        # Serialize verification for this user.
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

        now = utc_now()

        # Check expiration.
        if ensure_utc(record.expires_at) <= now:

            record.used_at = now

            error_type = InvalidOTPError

        # Check maximum attempts.
        elif record.attempts >= settings.OTP_MAX_ATTEMPTS:

            record.used_at = now

            error_type = OTPAttemptsExceededError

        else:
            expected_hash = hash_secret(
                value=otp,
                purpose="password-reset-otp",
                record_id=record.id,
            )

            valid = hmac.compare_digest(
                record.token_hash,
                expected_hash,
            )

            if not valid:

                record.attempts += 1

                if record.attempts >= settings.OTP_MAX_ATTEMPTS:
                    record.used_at = now

                    error_type = OTPAttemptsExceededError

                else:
                    error_type = InvalidOTPError

            else:
                # OTP is valid.
                # Replace OTP with reset authorization.
                token_secret = secrets.token_urlsafe(48)

                reset_token = (
                    f"{record.id}.{token_secret}"
                )

                record.token_hash = hash_secret(
                    value=token_secret,
                    purpose="password-reset-authorization",
                    record_id=record.id,
                )

                record.is_verified = True

                record.expires_at = now + timedelta(
                    minutes=(
                        settings
                        .PASSWORD_RESET_TOKEN_EXPIRE_MINUTES
                    )
                )

        # Commit attempt tracking or token issuance.
        db.commit()

    except Exception:
        db.rollback()
        raise

    # Raise only after database changes are committed.
    if error_type is OTPAttemptsExceededError:
        raise OTPAttemptsExceededError(
            "Maximum OTP verification attempts exceeded."
        )

    if error_type is InvalidOTPError:
        raise InvalidOTPError(
            "Invalid or expired verification code."
        )

    if reset_token is None:
        raise InvalidOTPError(
            "Invalid or expired verification code."
        )

    return reset_token


# ==================================================
# Reset Password Using Verified Authorization
# ==================================================

def reset_password_with_token(
    db: Session,
    reset_token: str,
    new_password: str,
) -> None:
    """
    Validate reset authorization and update password.

    Password update, JWT version increment,
    and reset-token consumption are committed
    in one database transaction.
    """

    # ==================================================
    # Validate Reset Token Format
    # ==================================================

    try:
        record_id, token_secret = reset_token.split(
            ".",
            1,
        )

        uuid.UUID(record_id)

        if not token_secret:
            raise ValueError(
                "Missing token secret."
            )

    except (ValueError, AttributeError):
        raise InvalidResetTokenError(
            "Invalid password-reset authorization."
        )

    # ==================================================
    # Validate New Password Policy
    # ==================================================

    validate_new_password(new_password)

    try:
        # Lock the reset authorization record.
        record = db.execute(
            select(PasswordResetToken)
            .where(
                PasswordResetToken.id == record_id,
            )
            .with_for_update()
        ).scalar_one_or_none()

        now = utc_now()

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
            value=token_secret,
            purpose="password-reset-authorization",
            record_id=record.id,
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

        # ==================================================
        # Prevent Password Reuse
        # ==================================================

        if verify_password(
            new_password,
            user.hashed_password,
        ):
            raise PasswordResetError(
                "New password must differ from current password."
            )

        # ==================================================
        # Update Password Using Argon2
        # ==================================================

        user.hashed_password = hash_password(
            new_password
        )

        # ==================================================
        # Invalidate Existing JWT Sessions
        # ==================================================

        user.token_version += 1

        # ==================================================
        # Consume Reset Authorization
        # ==================================================

        record.used_at = now

        # ==================================================
        # Invalidate Other Reset Records
        # ==================================================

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

        # ==================================================
        # Commit All Changes Atomically
        # ==================================================

        db.commit()

    except Exception:
        db.rollback()
        raise