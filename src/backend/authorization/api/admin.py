from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
)

from sqlalchemy.orm import Session

from src.backend.core.database.database import get_db

from src.backend.authorization.dependencies.rbac_dependencies import (
    require_admin,
)

from src.backend.model_registry import User

from src.backend.authorization.schemas.admin import (
    AdminUserResponse,
    UserRoleUpdateRequest,
    UserRoleUpdateResponse,
)

from src.backend.authorization.services.role_management import (
    list_registered_users,
    change_user_role,
)


# ==================================================
# Admin Router
# ==================================================

router = APIRouter(
    prefix="/api/v1/admin",
    tags=["Administration"],
    dependencies=[
        Depends(require_admin),
    ],
)


# ==================================================
# List Registered Users
# ==================================================

@router.get(
    "/users",
    response_model=list[AdminUserResponse],
)
def get_registered_users(
    db: Annotated[
        Session,
        Depends(get_db),
    ],
):
    """
    List registered users and their assigned roles.

    Admin privileges are required.
    """

    return list_registered_users(
        db=db,
    )


# ==================================================
# Change User Role
# ==================================================

@router.patch(
    "/users/{user_id}/role",
    response_model=UserRoleUpdateResponse,
)
def update_user_role(
    user_id: str,
    request: UserRoleUpdateRequest,
    current_user: Annotated[
        User,
        Depends(require_admin),
    ],
    db: Annotated[
        Session,
        Depends(get_db),
    ],
):
    """
    Change a user's role.

    Admin privileges are required.
    The final active Admin cannot be demoted.
    """

    return change_user_role(
        db=db,
        actor_user_id=current_user.id,
        target_user_id=user_id,
        new_role_name=request.role,
    )