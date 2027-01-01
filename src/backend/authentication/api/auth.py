from datetime import datetime, timezone
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    status,
)

from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.backend.core.config import get_settings
from src.backend.core.database.database import get_db

from src.backend.authentication.dependencies.auth_dependencies import (
    get_current_user,
)

from src.backend.core.security.security import (
    create_access_token,
    decode_access_token,
)

from src.backend.model_registry import User

from src.backend.authentication.schemas.user import (
    UserRegisterRequest,
    UserRegisterResponse,
    UserLoginRequest,
    UserLoginResponse,
)

from src.backend.authentication.services.user_service import (
    register_user,
    authenticate_user,
)

from src.backend.documents.services.document_access import (
    get_user_role,
)

from src.backend.authentication.services.token_service import (
    revoke_token,
)

from src.backend.authentication.schemas.password import (
    ChangePasswordRequest,
    ChangePasswordResponse,
)

from src.backend.authentication.services.password_service import (
    change_user_password,
)

# ==================================================
# Email OTP Password Reset Schemas
# ==================================================

from src.backend.authentication.schemas.password_reset import (
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    VerifyResetOTPRequest,
    VerifyResetOTPResponse,
    ResetPasswordRequest,
    ResetPasswordResponse,
)

# ==================================================
# Brevo Email Service
# ==================================================

from src.backend.authentication.services.email_service import (
    send_password_reset_otp,
    EmailDeliveryError,
)

# ==================================================
# Password Reset Service
# ==================================================

from src.backend.authentication.services.password_reset_service import (
    create_password_reset_otp,
    verify_password_reset_otp,
    reset_password_with_token,
    invalidate_pending_reset_otp,
    InvalidOTPError,
    OTPAttemptsExceededError,
    OTPCooldownError,
    InvalidResetTokenError,
    PasswordResetError,
)

# ==================================================
# Redis OTP Rate Limiting
# ==================================================

from src.backend.authentication.services.otp_rate_limit import (
    limit_forgot_password,
    limit_verify_otp,
    limit_reset_password,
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
        token_version=user.token_version,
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


# ==================================================
# Forgot Password - Request Email OTP
# ==================================================

@router.post(
    "/forgot-password",
    response_model=ForgotPasswordResponse,
)
def forgot_password(
    request: ForgotPasswordRequest,
    http_request: Request,
    db: Session = Depends(get_db),
) -> ForgotPasswordResponse:
    """Request a password-reset OTP."""

    generic_message = (
        "If the email is registered, "
        "a verification code will be sent."
    )

    email = str(request.email).strip().lower()

    # ==================================================
    # Redis Rate Limiting
    # ==================================================

    limit_forgot_password(
        request=http_request,
        email=email,
    )

    # ==================================================
    # Find Registered Active User
    # ==================================================

    user = db.execute(
        select(User).where(
            User.email == email,
            User.is_active.is_(True),
        )
    ).scalar_one_or_none()

    if user is None:
        return ForgotPasswordResponse(
            message=generic_message
        )

    # ==================================================
    # Create Secure OTP
    # ==================================================

    try:
        otp = create_password_reset_otp(
            db=db,
            user_id=user.id,
        )

    except OTPCooldownError:
        # Do not reveal account existence.
        return ForgotPasswordResponse(
            message=generic_message
        )

    except PasswordResetError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Password recovery is temporarily unavailable."
            ),
        )

    # ==================================================
    # Send OTP Through Brevo
    # ==================================================

    try:
        send_password_reset_otp(
            recipient_email=user.email,
            otp=otp,
        )

    except EmailDeliveryError:
        # Invalidate the pending OTP after delivery failure.
        invalidate_pending_reset_otp(
            db=db,
            user_id=user.id,
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Password recovery is temporarily unavailable."
            ),
        )

    return ForgotPasswordResponse(
        message=generic_message
    )


# ==================================================
# Forgot Password - Verify Email OTP
# ==================================================

@router.post(
    "/verify-reset-otp",
    response_model=VerifyResetOTPResponse,
)
def verify_reset_otp(
    request: VerifyResetOTPRequest,
    http_request: Request,
    db: Session = Depends(get_db),
) -> VerifyResetOTPResponse:
    """Verify OTP and issue password-reset authorization."""

    email = str(request.email).strip().lower()

    # ==================================================
    # Redis Rate Limiting
    # ==================================================

    limit_verify_otp(
        request=http_request,
        email=email,
    )

    # ==================================================
    # Find Registered Active User
    # ==================================================

    user = db.execute(
        select(User).where(
            User.email == email,
            User.is_active.is_(True),
        )
    ).scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification code.",
        )

    # ==================================================
    # Verify OTP
    # ==================================================

    try:
        reset_token = verify_password_reset_otp(
            db=db,
            user_id=user.id,
            otp=request.otp,
        )

    except (
        InvalidOTPError,
        OTPAttemptsExceededError,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification code.",
        )

    return VerifyResetOTPResponse(
        message="OTP verified successfully.",
        reset_token=reset_token,
    )


# ==================================================
# Forgot Password - Reset Password
# ==================================================

@router.post(
    "/reset-password",
    response_model=ResetPasswordResponse,
)
def reset_password(
    request: ResetPasswordRequest,
    http_request: Request,
    db: Session = Depends(get_db),
) -> ResetPasswordResponse:
    """Reset password using verified authorization."""

    # ==================================================
    # Redis Rate Limiting
    # ==================================================

    limit_reset_password(
        request=http_request,
    )

    # ==================================================
    # Reset Password
    # ==================================================

    try:
        reset_password_with_token(
            db=db,
            reset_token=request.reset_token,
            new_password=request.new_password,
        )

    except InvalidResetTokenError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Invalid or expired password-reset authorization."
            ),
        )

    except PasswordResetError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    return ResetPasswordResponse(
        message=(
            "Password reset successfully. "
            "Please log in using your new password."
        )
    )