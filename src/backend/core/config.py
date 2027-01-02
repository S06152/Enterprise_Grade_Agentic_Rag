"""
Centralized application configuration.

Enterprise Grade Agentic RAG Platform

Phase 1:
    Application configuration

Phase 2:
    PostgreSQL
    JWT Authentication
    RBAC
    Redis
    Email OTP
    Password Reset

Phase 3:
    Supabase Document Storage
    Document Upload Configuration
"""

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
    # Phase 3 - Document Storage Provider
    # ==================================================

    # Supabase Storage Free is the selected
    # development document storage provider.

    DOCUMENT_STORAGE_PROVIDER: str = "supabase"

    # ==================================================
    # Phase 3 - Supabase Storage Configuration
    # ==================================================

    # Supabase Project URL.
    #
    # Example:
    # https://project-reference.supabase.co
    #
    # Do not include /rest/v1/.

    SUPABASE_URL: str | None = None

    # Server-side Supabase secret API key.
    #
    # Must be configured in Render environment.
    #
    # Never expose this key in Streamlit.

    SUPABASE_SECRET_KEY: str | None = None

    # Private bucket for original uploaded documents.

    DOCUMENT_STORAGE_BUCKET: str = (
        "enterprise-grade-agentic-rag-documents"
    )

    # ==================================================
    # Phase 3 - Document Upload Configuration
    # ==================================================

    # Supabase Free maximum file size: 50 MB.
    #
    # This is a configuration limit.
    # Actual request-size validation must also
    # be enforced in the upload service.

    MAX_UPLOAD_SIZE_MB: int = Field(
        default=50,
        ge=1,
        le=50,
    )

    # Supported formats from Phase 3 requirements.
    #
    # File extension validation alone is insufficient.
    #
    # MIME validation, file-content validation,
    # malware scanning and parsing safeguards
    # must be implemented separately.

    DOCUMENT_ALLOWED_EXTENSIONS: str = (
        "pdf,doc,docx,txt,csv,xls,xlsx,"
        "ppt,pptx,html,md,json,xml,png,jpg,jpeg"
    )

    # ==================================================
    # Environment Configuration
    # ==================================================

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

        # ==================================================
    # Phase 4 - Embedding Configuration
    # ==================================================

    # Approved Hugging Face embedding model.
    EMBEDDING_MODEL_NAME: str = (
        "sentence-transformers/all-MiniLM-L6-v2"
    )

    # Required embedding vector dimensions.
    EMBEDDING_DIMENSIONS: int = Field(
        default=384,
        ge=384,
        le=384,
    )

    # Number of documents processed in each embedding batch.
    EMBEDDING_BATCH_SIZE: int = Field(
        default=16,
        ge=1,
        le=128,
    )

    # Maximum embedding attempts, including the first attempt.
    EMBEDDING_MAX_RETRIES: int = Field(
        default=3,
        ge=1,
        le=5,
    )

    # Embedding model version identifier.
    EMBEDDING_MODEL_VERSION: str = "all-MiniLM-L6-v2"




# ==================================================
# Cached Settings
# ==================================================

@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""

    return Settings()