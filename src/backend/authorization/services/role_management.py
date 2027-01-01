from fastapi import HTTPException, status

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.backend.authorization.services.rbac import RoleName

from src.backend.model_registry import (
    Role,
    User,
    UserRole,
)

from src.backend.documents.services.document_access import is_admin


# ==================================================
# List Registered Users
# ==================================================

def list_registered_users(
    db: Session,
) -> list[dict]:
    """
    Retrieve registered users with their assigned roles.

    Admin authorization is enforced by the API dependency.
    """

    stmt = (
        select(
            User.id,
            User.email,
            Role.name.label("role"),
            User.is_active,
            User.created_at,
        )
        .join(
            UserRole,
            UserRole.user_id == User.id,
        )
        .join(
            Role,
            Role.id == UserRole.role_id,
        )
        .order_by(User.created_at.desc())
    )

    rows = db.execute(stmt).all()

    return [
        {
            "id": row.id,
            "email": row.email,
            "role": row.role,
            "is_active": row.is_active,
            "created_at": row.created_at,
        }
        for row in rows
    ]


# ==================================================
# Change User Role
# ==================================================

def change_user_role(
    db: Session,
    *,
    actor_user_id: str,
    target_user_id: str,
    new_role_name: str,
) -> dict:
    """
    Change a user's assigned role.

    Security requirements:
    - Only an active Admin can change roles.
    - Target user must exist and be active.
    - Only Admin and Employee roles are allowed.
    - The final active Admin cannot be demoted.
    - Concurrent role changes are serialized.
    """

    allowed_roles = {
        RoleName.ADMIN.value,
        RoleName.EMPLOYEE.value,
    }

    if new_role_name not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid role.",
        )

    try:
        # ==================================================
        # Step 1: Acquire shared role-management lock
        # ==================================================

        # All role changes through this service lock the
        # same Admin role row before modifying assignments.
        admin_role = db.scalar(
            select(Role)
            .where(
                Role.name == RoleName.ADMIN.value
            )
            .with_for_update()
        )

        if admin_role is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Admin role has not been initialized.",
            )

        # ==================================================
        # Step 2: Verify Admin authorization
        # ==================================================

        # Recheck authorization after acquiring the lock.
        # This prevents an Admin demoted by a concurrent
        # request from making another role change.
        if not is_admin(
            db=db,
            user_id=actor_user_id,
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin privileges required.",
            )

        # ==================================================
        # Step 3: Retrieve target user
        # ==================================================

        target_user = db.get(
            User,
            target_user_id,
        )

        if target_user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )

        if not target_user.is_active:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Inactive users cannot change roles.",
            )

        # ==================================================
        # Step 4: Retrieve requested role
        # ==================================================

        new_role = db.scalar(
            select(Role).where(
                Role.name == new_role_name
            )
        )

        if new_role is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Requested role is not initialized.",
            )

        # ==================================================
        # Step 5: Lock current role assignment
        # ==================================================

        assignment = db.scalar(
            select(UserRole)
            .where(
                UserRole.user_id == target_user_id
            )
            .with_for_update()
        )

        if assignment is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="User role assignment is missing.",
            )

        current_role = db.get(
            Role,
            assignment.role_id,
        )

        if current_role is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Current role is unavailable.",
            )

        previous_role_name = current_role.name

        # ==================================================
        # Step 6: Handle unchanged role
        # ==================================================

        if previous_role_name == new_role_name:
            result = {
                "user_id": target_user.id,
                "email": target_user.email,
                "previous_role": previous_role_name,
                "new_role": new_role_name,
                "message": "User already has the requested role.",
            }

            db.rollback()
            return result

        # ==================================================
        # Step 7: Protect the final active Admin
        # ==================================================

        if (
            previous_role_name == RoleName.ADMIN.value
            and new_role_name == RoleName.EMPLOYEE.value
        ):
            admin_count = db.scalar(
                select(func.count(UserRole.user_id))
                .join(
                    Role,
                    Role.id == UserRole.role_id,
                )
                .join(
                    User,
                    User.id == UserRole.user_id,
                )
                .where(
                    Role.name == RoleName.ADMIN.value,
                    User.is_active.is_(True),
                )
            )

            if admin_count is None or admin_count <= 1:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Cannot demote the final active Admin.",
                )

        # ==================================================
        # Step 8: Update role
        # ==================================================

        assignment.role_id = new_role.id

        db.commit()

        return {
            "user_id": target_user.id,
            "email": target_user.email,
            "previous_role": previous_role_name,
            "new_role": new_role_name,
            "message": "User role updated successfully.",
        }

    except Exception:
        db.rollback()
        raise