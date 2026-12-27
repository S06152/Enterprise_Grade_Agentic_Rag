from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    APP_NAME: str = "Agentic RAG Platform"
    APP_VERSION: str = "0.1.0"

    ENVIRONMENT: str = "development"

    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str | None = None
    REDIS_URL: str | None = None

    JWT_ISSUER: str | None = None
    JWT_AUDIENCE: str | None = None
    JWT_JWKS_URL: str | None = None

    ADMIN_ROLE: str = "admin"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()