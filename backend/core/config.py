from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # Application configuration
    APP_NAME: str = "Agentic RAG Platform"
    APP_VERSION: str = "0.1.0"

    ENVIRONMENT: str = "development"

    API_V1_PREFIX: str = "/api/v1"

    # Database configuration
    DATABASE_URL: str | None = None

    # Redis configuration
    REDIS_URL: str | None = None

    # JWT authentication configuration
    JWT_ISSUER: str | None = None
    JWT_AUDIENCE: str | None = None
    JWT_JWKS_URL: str | None = None

    # Role configuration
    ADMIN_ROLE: str = "admin"
    REGISTRATION_ENABLED: bool = False

    JWT_SECRET_KEY: str | None = None
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    SMTP_HOST: str | None = None
    SMTP_PORT: int = 587
    SMTP_USERNAME: str | None = None
    SMTP_PASSWORD: str | None = None
    SMTP_FROM_EMAIL: str | None = None

    FRONTEND_URL: str | None = None

    # Environment configuration
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()