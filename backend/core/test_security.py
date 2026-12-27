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

from backend.core.config import get_settings


bearer_scheme = HTTPBearer(auto_error=False)


async def require_test_admin(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
):

    settings = get_settings()

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    if not all(
        [
            settings.JWT_ISSUER,
            settings.JWT_AUDIENCE,
            settings.JWT_JWKS_URL,
        ]
    ):
        raise HTTPException(
            status_code=503,
            detail="JWT authentication is not configured.",
        )

    try:
        jwks_client = jwt.PyJWKClient(
            settings.JWT_JWKS_URL
        )

        signing_key = jwks_client.get_signing_key_from_jwt(
            credentials.credentials
        )

        payload = jwt.decode(
            credentials.credentials,
            signing_key.key,
            algorithms=["RS256"],
            audience=settings.JWT_AUDIENCE,
            issuer=settings.JWT_ISSUER,
            options={
                "require": [
                    "exp",
                    "iat",
                    "sub",
                ],
            },
        )

    except jwt.PyJWTError:
        raise HTTPException(
            status_code=401,
            detail="Invalid access token.",
        )

    roles = payload.get("roles", [])

    if (
        not isinstance(roles, list)
        or settings.ADMIN_ROLE not in roles
    ):
        raise HTTPException(
            status_code=403,
            detail="Administrator permission required.",
        )

    return payload