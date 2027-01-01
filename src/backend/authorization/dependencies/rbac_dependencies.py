from typing import Annotated, Callable

from fastapi import Depends
from sqlalchemy.orm import Session

from src.backend.core.database.database import get_db

from src.backend.authentication.dependencies.auth_dependencies import (
    get_current_user,
)

from src.backend.authorization.services.rbac import (
    DocumentPermission,
)

from src.backend.model_registry import User

from src.backend.documents.services.document_access import (
    require_permission,
    is_admin,
)


# ==================================================
# Permission Dependency Factory
# ==================================================

def require_document_permission(
    permission: DocumentPermission,
) -> Callable:
    """
    Create a FastAPI dependency that requires
    a specific document permission.
    """

    def permission_dependency(
        current_user: Annotated[
            User,
            Depends(get_current_user),
        ],
        db: Annotated[
            Session,
            Depends(get_db),
        ],
    ) -> User:

        require_permission(
            db=db,
            user_id=current_user.id,
            permission_name=permission.value,
        )

        return current_user

    return permission_dependency


# ==================================================
# Admin-Only Dependency
# ==================================================

def require_admin(
    current_user: Annotated[
        User,
        Depends(get_current_user),
    ],
    db: Annotated[
        Session,
        Depends(get_db),
    ],
) -> User:
    """
    Require the authenticated user to have
    the Admin role.
    """

    from fastapi import HTTPException, status

    if not is_admin(
        db=db,
        user_id=current_user.id,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required.",
        )

    return current_user