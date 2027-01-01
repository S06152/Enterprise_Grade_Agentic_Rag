"""
Redis-based rate limiting for password recovery.

Protects:
- Forgot Password
- OTP verification
- Password reset

Uses:
- Atomic Redis counters
- Expiring rate-limit windows
- Hashed account identifiers
- Fail-closed behavior
"""

import hashlib
import hmac
import logging

from functools import lru_cache

import redis

from fastapi import HTTPException, Request, status

from src.backend.core.config import get_settings


logger = logging.getLogger(__name__)


# ==================================================
# Redis Client
# ==================================================

@lru_cache
def get_redis_client() -> redis.Redis:

    settings = get_settings()

    if not settings.REDIS_URL:
        raise RuntimeError(
            "REDIS_URL is not configured."
        )

    return redis.Redis.from_url(
        settings.REDIS_URL,
        socket_connect_timeout=3,
        socket_timeout=3,
        decode_responses=True,
    )


# ==================================================
# Atomic Redis Rate Limiter
# ==================================================

RATE_LIMIT_SCRIPT = """
local count = redis.call("INCR", KEYS[1])

if count == 1 then
    redis.call("EXPIRE", KEYS[1], ARGV[1])
end

return count
"""


# ==================================================
# Rate Limit Exceptions
# ==================================================

def rate_limit_exceeded() -> HTTPException:

    return HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail=(
            "Too many requests. "
            "Please try again later."
        ),
    )


def rate_limit_unavailable() -> HTTPException:

    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail=(
            "Password recovery is temporarily unavailable."
        ),
    )


# ==================================================
# Secure Identifier Hashing
# ==================================================

def hash_identifier(value: str) -> str:
    """
    Hash identifiers before storing them in Redis.

    Prevents raw email addresses from appearing
    in Redis rate-limit keys.
    """

    settings = get_settings()

    secret = settings.OTP_HASH_SECRET

    if not secret or len(secret) < 32:
        raise RuntimeError(
            "OTP_HASH_SECRET is not configured securely."
        )

    return hmac.new(
        secret.encode("utf-8"),
        value.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


# ==================================================
# Client IP
# ==================================================

def get_client_ip(request: Request) -> str:
    """
    Obtain the client address recognized by ASGI.

    Do not directly trust user-supplied
    X-Forwarded-For headers.
    """

    if request.client is None:
        raise rate_limit_unavailable()

    return request.client.host


# ==================================================
# Apply Rate Limit
# ==================================================

def apply_rate_limit(
    *,
    key: str,
    limit: int,
    window_seconds: int,
) -> None:

    try:
        client = get_redis_client()

        count = client.eval(
            RATE_LIMIT_SCRIPT,
            1,
            key,
            window_seconds,
        )

    except (redis.RedisError, RuntimeError):
        logger.error(
            "Password recovery rate limiter unavailable."
        )
        raise rate_limit_unavailable()

    if int(count) > limit:
        raise rate_limit_exceeded()


# ==================================================
# Forgot Password Rate Limit
# ==================================================

def limit_forgot_password(
    request: Request,
    email: str,
) -> None:

    ip = get_client_ip(request)

    normalized_email = email.strip().lower()

    email_hash = hash_identifier(
        normalized_email
    )

    ip_hash = hash_identifier(ip)

    # Five requests per IP per 15 minutes
    apply_rate_limit(
        key=f"otp:forgot:ip:{ip_hash}",
        limit=5,
        window_seconds=900,
    )

    # Three requests per email per hour
    apply_rate_limit(
        key=f"otp:forgot:email:{email_hash}",
        limit=3,
        window_seconds=3600,
    )


# ==================================================
# Verify OTP Rate Limit
# ==================================================

def limit_verify_otp(
    request: Request,
    email: str,
) -> None:

    ip = get_client_ip(request)

    email_hash = hash_identifier(
        email.strip().lower()
    )

    ip_hash = hash_identifier(ip)

    # Ten verification requests per IP
    # per 15 minutes
    apply_rate_limit(
        key=f"otp:verify:ip:{ip_hash}",
        limit=10,
        window_seconds=900,
    )

    # Additional account-level protection
    apply_rate_limit(
        key=f"otp:verify:email:{email_hash}",
        limit=10,
        window_seconds=900,
    )


# ==================================================
# Reset Password Rate Limit
# ==================================================

def limit_reset_password(
    request: Request,
) -> None:

    ip = get_client_ip(request)

    ip_hash = hash_identifier(ip)

    apply_rate_limit(
        key=f"otp:reset:ip:{ip_hash}",
        limit=10,
        window_seconds=900,
    )