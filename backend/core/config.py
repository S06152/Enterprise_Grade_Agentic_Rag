from functools import lru_cache

from pydantic import Field

from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)


# ==================================================
# Application Settings
# ==================================================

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
    # Existing SMTP Configuration
    # ==================================================
    # Preserved for backward compatibility.
    # Brevo HTTPS API will be used for Email OTP.

    SMTP_HOST: str | None = None

    SMTP_PORT: int = 587

    SMTP_USERNAME: str | None = None

    SMTP_PASSWORD: str | None = None

    SMTP_FROM_EMAIL: str | None = None

    # ==================================================
    # Brevo Transactional Email Configuration
    # ==================================================

    BREVO_API_KEY: str | None = None

    EMAIL_FROM_ADDRESS: str | None = None

    EMAIL_FROM_NAME: str = "Agentic RAG Platform"

    # ==================================================
    # Email OTP Security Configuration
    # ==================================================

    OTP_LENGTH: int = Field(
        default=6,
        ge=6,
        le=8,
    )

    OTP_EXPIRE_MINUTES: int = Field(
        default=5,
        ge=1,
        le=15,
    )

    OTP_MAX_ATTEMPTS: int = Field(
        default=5,
        ge=1,
        le=10,
    )

    OTP_RESEND_COOLDOWN_SECONDS: int = Field(
        default=60,
        ge=30,
        le=300,
    )

    OTP_HASH_SECRET: str | None = None

    # ==================================================
    # Password Reset Authorization
    # ==================================================

    PASSWORD_RESET_TOKEN_EXPIRE_MINUTES: int = Field(
        default=5,
        ge=1,
        le=15,
    )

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


# ==================================================
# Cached Settings
# ==================================================

@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""

    return Settings()