from sqlalchemy import select
from sqlalchemy.orm import Session

from src.backend.authorization.services.rbac import RoleName

from src.backend.model_registry import (
    Role,
    User,
    UserRole,
)


def assign_default_employee_role(
    db: Session,
    user: User,
) -> None:
    """Assign the Employee role to a newly registered user."""

    employee_role = db.scalar(
        select(Role).where(
            Role.name == RoleName.EMPLOYEE.value
        )
    )

    if employee_role is None:
        raise RuntimeError(
            "Employee role has not been initialized."
        )

    # Ensure the new user's ID is generated.
    db.flush()

    if not user.id:
        raise RuntimeError(
            "User ID has not been generated."
        )

    assignment = UserRole(
        user_id=user.id,
        role_id=employee_role.id,
    )

    db.add(assignment)