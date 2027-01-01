from typing import Annotated

import jwt

from fastapi import (
    Depends,
    HTTPException,
    status,
)

from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)

from sqlalchemy.orm import Session

from src.backend.core.database.database import get_db
from src.backend.core.security.security import decode_access_token

from src.backend.model_registry import User

from src.backend.authentication.services.token_service import (
    is_token_revoked,
)


# ==================================================
# Bearer Authentication
# ==================================================

bearer_scheme = HTTPBearer(auto_error=False)


# ==================================================
# Authentication Error
# ==================================================

def authentication_error(
    detail: str = "Invalid or expired token.",
) -> HTTPException:

    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={
            "WWW-Authenticate": "Bearer",
        },
    )


# ==================================================
# Current Authenticated User
# ==================================================

def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
    db: Annotated[
        Session,
        Depends(get_db),
    ],
) -> User:
    """
    Validate JWT, check token revocation,
    and retrieve the authenticated user.
    """

    # Step 1: Verify Bearer token
    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
    ):
        raise authentication_error(
            "Authentication required."
        )

    # Step 2: Decode and validate JWT
    try:
        payload = decode_access_token(
            credentials.credentials
        )

        user_id = payload.get("sub")
        token_id = payload.get("jti")

        if not isinstance(user_id, str) or not user_id:
            raise jwt.InvalidTokenError(
                "Invalid token subject."
            )

        if not isinstance(token_id, str) or not token_id:
            raise jwt.InvalidTokenError(
                "Invalid token identifier."
            )

    except jwt.InvalidTokenError:
        raise authentication_error()

    # Step 3: Check token revocation
    if is_token_revoked(
        db=db,
        jti=token_id,
    ):
        raise authentication_error(
            "Token has been revoked."
        )

    # Step 4: Retrieve authenticated user
    user = db.get(
        User,
        user_id,
    )

    if user is None or not user.is_active:
        raise authentication_error(
            "User is unavailable."
        )
    
    # ==================================================
    # Validate User-Level Token Version
    # ==================================================

    token_version = payload.get("token_version")

    if (
        type(token_version) is not int
        or token_version != user.token_version
    ):
        raise authentication_error(
            "Session expired. Please log in again."
        )

    return user