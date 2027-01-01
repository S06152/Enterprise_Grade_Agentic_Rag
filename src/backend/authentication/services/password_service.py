import re

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from src.backend.core.security.security import (
    hash_password,
    verify_password,
)

from src.backend.model_registry import User


# ==================================================
# Validate New Password
# ==================================================

def validate_new_password(password: str) -> None:
    """Validate the new password policy."""

    if not 8 <= len(password) <= 20:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Password must contain 8-20 characters.",
        )

    if not re.search(r"[a-z]", password):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Password must contain a lowercase letter.",
        )

    if not re.search(r"[A-Z]", password):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Password must contain an uppercase letter.",
        )

    if not re.search(r"\d", password):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Password must contain a number.",
        )

    if not re.search(r"[^A-Za-z0-9]", password):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Password must contain a special character.",
        )


# ==================================================
# Change Password
# ==================================================

def change_user_password(
    db: Session,
    *,
    user: User,
    current_password: str,
    new_password: str,
) -> None:
    """Change the authenticated user's password."""

    if not verify_password(
        current_password,
        user.hashed_password,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )

    validate_new_password(new_password)

    if verify_password(
        new_password,
        user.hashed_password,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must differ from current password.",
        )

    try:
        user.hashed_password = hash_password(new_password)

        db.commit()

    except Exception:
        db.rollback()
        raise