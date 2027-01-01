import uuid

from datetime import datetime, timedelta, timezone

import jwt

from pwdlib import PasswordHash

from src.backend.core.config import get_settings


# ==================================================
# Password Hashing Configuration
# ==================================================

password_hash = PasswordHash.recommended()


# ==================================================
# Hash Password
# ==================================================

def hash_password(password: str) -> str:
    """
    Hash a password using Argon2.
    """

    return password_hash.hash(password)


# ==================================================
# Verify Password
# ==================================================

def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:
    """
    Verify a password against its stored hash.
    """

    return password_hash.verify(
        plain_password,
        hashed_password,
    )


# ==================================================
# Create JWT Access Token
# ==================================================

def create_access_token(user_id: str,token_version: int) -> str:
    """
    Generate a signed JWT access token.

    Claims:
        sub: User identifier
        jti: Unique token identifier
        iat: Issued-at timestamp
        nbf: Not-before timestamp
        exp: Expiration timestamp
        type: Access-token type
    """

    settings = get_settings()

    if not settings.JWT_SECRET_KEY:
        raise RuntimeError(
            "JWT configuration is missing."
        )

    now = datetime.now(timezone.utc)

    expires_at = now + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "jti": str(uuid.uuid4()),
        "iat": now,
        "nbf": now,
        "exp": expires_at,
        "type": "access",
        "token_version": token_version,
    }

    return jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm="HS256",
    )


# ==================================================
# Decode and Validate JWT Access Token
# ==================================================

def decode_access_token(token: str) -> dict:
    """
    Decode and validate a JWT access token.

    Validates:
        - JWT signature
        - HS256 signing algorithm
        - Required claims
        - Token expiration
        - Not-before timestamp
        - Access-token type
        - User identifier
        - Unique token identifier
    """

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
                "token_version",
            ],
        },
    )

    # Validate access-token type
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError(
            "Invalid token type."
        )

    # Validate user identifier
    user_id = payload.get("sub")

    if (
        not isinstance(user_id, str)
        or not user_id
    ):
        raise jwt.InvalidTokenError(
            "Invalid token subject."
        )

    # Validate unique token identifier
    token_id = payload.get("jti")

    if (
        not isinstance(token_id, str)
        or not token_id
    ):
        raise jwt.InvalidTokenError(
            "Invalid token identifier."
        )
    # Validate token version
    token_version = payload.get("token_version")

    if (
        type(token_version) is not int
        or token_version < 0
    ):
        raise jwt.InvalidTokenError(
            "Invalid token version."
        )

    return payload