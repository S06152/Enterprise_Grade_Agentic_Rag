from fastapi import HTTPException, status

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from src.backend.core.security.security import (
    hash_password,
    verify_password,
)

from src.backend.model_registry import User

from src.backend.authentication.schemas.user import UserRegisterRequest

from src.backend.authorization.services.role_service import (
    assign_default_employee_role,
)


# ==================================================
# User Registration
# ==================================================

def register_user(
    db: Session,
    request: UserRegisterRequest,
) -> User:
    """Register a new user and assign the Employee role."""

    email = str(request.email).strip().lower()

    existing_user = db.scalar(
        select(User).where(
            User.email == email
        )
    )

    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered.",
        )

    hashed_password = hash_password(
        request.password
    )

    try:
        user = User(
            email=email,
            hashed_password=hashed_password,
            is_active=True,
        )

        db.add(user)

        # Assign the Employee role.
        assign_default_employee_role(
            db=db,
            user=user,
        )

        # Persist the user and role together.
        db.commit()

        db.refresh(user)

        return user

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Registration could not be completed.",
        )

    except SQLAlchemyError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Registration service is unavailable.",
        )


# ==================================================
# User Authentication
# ==================================================

def authenticate_user(
    db: Session,
    email: str,
    password: str,
) -> User | None:
    """Authenticate an existing user."""

    normalized_email = email.strip().lower()

    user = db.scalar(
        select(User).where(
            User.email == normalized_email
        )
    )

    if user is None:
        return None

    if not user.is_active:
        return None

    if not verify_password(
        password,
        user.hashed_password,
    ):
        return None

    return user