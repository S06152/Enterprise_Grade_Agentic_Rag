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