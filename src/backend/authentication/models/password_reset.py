import uuid

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
)

from sqlalchemy.orm import Mapped, mapped_column

from src.backend.core.database.database import Base


# ==================================================
# Password Reset OTP Model
# ==================================================

class PasswordResetToken(Base):
    """
    Stores secure password-reset OTP metadata.

    Security features:
    - OTP stored as a keyed hash
    - OTP expiration
    - Verification attempt tracking
    - Single-use OTP
    - OTP verification status
    - Resend cooldown support
    """

    __tablename__ = "password_reset_tokens"

    # ==================================================
    # Primary Key
    # ==================================================

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )

    # ==================================================
    # Registered User
    # ==================================================

    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "users.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    # ==================================================
    # Secure OTP Hash
    # ==================================================

    token_hash: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        nullable=False,
    )

    # ==================================================
    # OTP Expiration
    # ==================================================

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )

    # ==================================================
    # OTP Verification Attempts
    # ==================================================

    attempts: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    # ==================================================
    # OTP Verification Status
    # ==================================================

    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )

    # ==================================================
    # OTP Used Timestamp
    # ==================================================

    used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # ==================================================
    # OTP Creation Timestamp
    # ==================================================

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )