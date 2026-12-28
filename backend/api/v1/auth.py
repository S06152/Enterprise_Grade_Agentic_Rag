from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from sqlalchemy.orm import Session

from backend.core.config import get_settings
from backend.core.database import get_db

from backend.schemas.user import (
    UserRegisterRequest,
    UserRegisterResponse,
)

from backend.services.user_service import (
    register_user,
)

from backend.core.security import create_access_token
from backend.schemas.user import (
    UserLoginRequest,
    UserLoginResponse,
)
from backend.services.user_service import authenticate_user
router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=UserRegisterResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    request: UserRegisterRequest,
    db: Session = Depends(get_db),
):

    settings = get_settings()

    if not settings.REGISTRATION_ENABLED:
        raise HTTPException(
            status_code=503,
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

@router.post(
    "/login",
    response_model=UserLoginResponse,
)
def login(
    request: UserLoginRequest,
    db: Session = Depends(get_db),
):

    user = authenticate_user(
        db=db,
        email=str(request.email),
        password=request.password,
    )

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
        )

    access_token = create_access_token(
        user_id=user.id
    )

    settings = get_settings()

    return UserLoginResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=(
            settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        ),
    )