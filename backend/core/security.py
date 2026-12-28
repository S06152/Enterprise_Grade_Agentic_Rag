import uuid
from pwdlib import PasswordHash
from datetime import datetime, timedelta, timezone

import jwt

from backend.core.config import get_settings

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Hash a password using Argon2."""

    return password_hash.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:
    """Verify a password against its stored hash."""

    return password_hash.verify(
        plain_password,
        hashed_password,
    )

def create_access_token(user_id: str) -> str:
    """Generate a signed JWT with a unique token ID."""

    settings = get_settings()

    if not settings.JWT_SECRET_KEY:
        raise RuntimeError(
            "JWT configuration is missing."
        )

    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user_id),
        "jti": str(uuid.uuid4()),
        "iat": now,
        "nbf": now,
        "exp": now + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        ),
        "type": "access",
    }

    return jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm="HS256",
    )


def decode_access_token(token: str) -> dict:
    """Validate and decode an access token."""

    settings = get_settings()

    if not settings.JWT_SECRET_KEY:
        raise RuntimeError(
            "JWT configuration is missing."
        )

    payload = jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=["HS256"],
        options={
            "require": [
                "sub",
                "jti",
                "iat",
                "nbf",
                "exp",
            ],
        },
    )

    if payload.get("type") != "access":
        raise jwt.InvalidTokenError(
            "Invalid token type."
        )

    if not isinstance(payload.get("sub"), str):
        raise jwt.InvalidTokenError(
            "Invalid token subject."
        )

    if not isinstance(payload.get("jti"), str):
        raise jwt.InvalidTokenError(
            "Invalid token identifier."
        )

    return payload