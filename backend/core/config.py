from functools import lru_cache

from pydantic import Field
from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)


class Settings(BaseSettings):
    """Centralized application configuration."""

    # ==================================================
    # Application Configuration
    # ==================================================

    APP_NAME: str = "Agentic RAG Platform"
    APP_VERSION: str = "0.1.0"

    ENVIRONMENT: str = "development"

    API_V1_PREFIX: str = "/api/v1"

    # ==================================================
    # Database Configuration
    # ==================================================

    DATABASE_URL: str | None = None

    # ==================================================
    # Redis Configuration
    # ==================================================

    REDIS_URL: str | None = None

    # ==================================================
    # JWT Authentication Configuration
    # ==================================================

    JWT_SECRET_KEY: str | None = None

    JWT_ALGORITHM: str = "HS256"

    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=30,
        ge=1,
        le=1440,
    )

    # Reserved for external identity-provider integration
    JWT_ISSUER: str | None = None
    JWT_AUDIENCE: str | None = None
    JWT_JWKS_URL: str | None = None

    # ==================================================
    # Role and Registration Configuration
    # ==================================================

    ADMIN_ROLE: str = "Admin"

    REGISTRATION_ENABLED: bool = False

    # ==================================================
    # SMTP Configuration
    # ==================================================

    SMTP_HOST: str | None = None
    SMTP_PORT: int = 587

    SMTP_USERNAME: str | None = None
    SMTP_PASSWORD: str | None = None
    SMTP_FROM_EMAIL: str | None = None

    # ==================================================
    # Frontend Configuration
    # ==================================================

    FRONTEND_URL: str | None = None

    # ==================================================
    # Environment Configuration
    # ==================================================

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""

    return Settings()