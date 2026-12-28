from fastapi import HTTPException, status

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from backend.core.rbac import RoleName
from backend.core.security import hash_password

from backend.models import (
    Role,
    User,
    UserRole,
)

from backend.schemas.user import (
    UserRegisterRequest,
)

from backend.core.security import verify_password
def register_user(
    db: Session,
    request: UserRegisterRequest,
) -> User:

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

    employee_role = db.scalar(
        select(Role).where(
            Role.name == RoleName.EMPLOYEE.value
        )
    )

    if employee_role is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Employee role is not configured.",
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

        # Generate the user's ID before role assignment.
        db.flush()

        user_role = UserRole(
            user_id=user.id,
            role_id=employee_role.id,
        )

        db.add(user_role)

        # Persist user and role assignment together.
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
    
def authenticate_user(
    db: Session,
    email: str,
    password: str,
) -> User | None:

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