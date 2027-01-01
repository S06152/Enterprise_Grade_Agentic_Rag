from redis import Redis

from src.backend.core.config import get_settings


def get_redis_client() -> Redis:
    """Create a Redis client using application configuration."""

    settings = get_settings()

    if not settings.REDIS_URL:
        raise RuntimeError(
            "REDIS_URL is not configured."
        )

    return Redis.from_url(
        settings.REDIS_URL,
        decode_responses=True,
        socket_connect_timeout=5,
        socket_timeout=5,
    )