from datetime import datetime, timezone
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)

from sqlalchemy.orm import Session

from backend.core.config import get_settings
from backend.core.database import get_db

from backend.core.auth_dependencies import (
    get_current_user,
)

from backend.core.security import (
    create_access_token,
    decode_access_token,
)

from backend.models import User

from backend.schemas.user import (
    UserRegisterRequest,
    UserRegisterResponse,
    UserLoginRequest,
    UserLoginResponse,
)

from backend.services.user_service import (
    register_user,
    authenticate_user,
)

from backend.services.document_access import (
    get_user_role,
)

from backend.services.token_service import (
    revoke_token,
)
from backend.schemas.password import (
    ChangePasswordRequest,
    ChangePasswordResponse,
)

from backend.services.password_service import (
    change_user_password,
)

# ==================================================
# Authentication Router
# ==================================================

router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Authentication"],
)


logout_bearer = HTTPBearer(auto_error=False)


# ==================================================
# User Registration
# ==================================================

@router.post(
    "/register",
    response_model=UserRegisterResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    request: UserRegisterRequest,
    db: Session = Depends(get_db),
) -> UserRegisterResponse:
    """Register a new user with the Employee role."""

    settings = get_settings()

    if not settings.REGISTRATION_ENABLED:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Registration is currently disabled.",
        )

    user = register_user(
        db=db,
        request=request,
    )

    return UserRegisterResponse(
        id=user.id,
        email=user.email,
        role="Employee",
        is_active=user.is_active,
        created_at=user.created_at,
    )


# ==================================================
# User Login
# ==================================================

@router.post(
    "/login",
    response_model=UserLoginResponse,
)
def login(
    request: UserLoginRequest,
    db: Session = Depends(get_db),
) -> UserLoginResponse:
    """Authenticate user and issue JWT access token."""

    user = authenticate_user(
        db=db,
        email=str(request.email),
        password=request.password,
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={
                "WWW-Authenticate": "Bearer",
            },
        )

    access_token = create_access_token(
        user_id=user.id,
    )

    settings = get_settings()

    return UserLoginResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=(
            settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        ),
    )


# ==================================================
# Current Authenticated User
# ==================================================

@router.get("/me")
def get_my_profile(
    current_user: Annotated[
        User,
        Depends(get_current_user),
    ],
    db: Annotated[
        Session,
        Depends(get_db),
    ],
):
    """Return authenticated user information."""

    role = get_user_role(
        db=db,
        user_id=current_user.id,
    )

    if role is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User role is not assigned.",
        )

    return {
        "id": current_user.id,
        "email": current_user.email,
        "role": role,
        "is_active": current_user.is_active,
    }


# ==================================================
# Secure Logout
# ==================================================

@router.post("/logout")
def logout(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(logout_bearer),
    ],
    current_user: Annotated[
        User,
        Depends(get_current_user),
    ],
    db: Annotated[
        Session,
        Depends(get_db),
    ],
):
    """Revoke the authenticated user's access token."""

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={
                "WWW-Authenticate": "Bearer",
            },
        )

    # Decode token already validated by get_current_user.
    payload = decode_access_token(
        credentials.credentials
    )

    token_id = payload["jti"]

    expires_at = datetime.fromtimestamp(
        payload["exp"],
        tz=timezone.utc,
    )

    revoke_token(
        db=db,
        jti=token_id,
        user_id=current_user.id,
        expires_at=expires_at,
    )

    return {
        "message": "Logout successful."
    }

# ==================================================
# Change Password
# ==================================================

@router.post(
    "/change-password",
    response_model=ChangePasswordResponse,
)
def change_password(
    request: ChangePasswordRequest,
    current_user: Annotated[
        User,
        Depends(get_current_user),
    ],
    db: Annotated[
        Session,
        Depends(get_db),
    ],
):
    """Change password for an authenticated user."""

    change_user_password(
        db=db,
        user=current_user,
        current_password=request.current_password,
        new_password=request.new_password,
    )

    return ChangePasswordResponse(
        message="Password changed successfully."
    )