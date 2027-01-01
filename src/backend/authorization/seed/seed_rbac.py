import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.backend.core.database.database import create_database_engine
from src.backend.authorization.services.rbac import (
    RoleName,
    DocumentPermission,
    PERMISSION_DESCRIPTIONS,
)

from src.backend.model_registry import (
    Role,
    Permission,
    RolePermission,
)


def get_or_create_role(
    db: Session,
    role_name: str,
) -> Role:

    role = db.scalar(
        select(Role).where(
            Role.name == role_name
        )
    )

    if role is None:
        role = Role(
            id=str(uuid.uuid4()),
            name=role_name,
            description=f"{role_name} application role",
        )

        db.add(role)
        db.flush()

    return role


def get_or_create_permission(
    db: Session,
    permission_name: str,
    description: str,
) -> Permission:

    permission = db.scalar(
        select(Permission).where(
            Permission.name == permission_name
        )
    )

    if permission is None:
        permission = Permission(
            id=str(uuid.uuid4()),
            name=permission_name,
            description=description,
        )

        db.add(permission)
        db.flush()

    return permission


def seed_roles_and_permissions() -> None:

    engine = create_database_engine()

    try:
        with Session(engine) as db:

            with db.begin():

                admin_role = get_or_create_role(
                    db,
                    RoleName.ADMIN.value,
                )

                employee_role = get_or_create_role(
                    db,
                    RoleName.EMPLOYEE.value,
                )

                roles = [
                    admin_role,
                    employee_role,
                ]

                for permission_enum in DocumentPermission:

                    permission = get_or_create_permission(
                        db,
                        permission_enum.value,
                        PERMISSION_DESCRIPTIONS[
                            permission_enum
                        ],
                    )

                    for role in roles:

                        existing = db.get(
                            RolePermission,
                            (
                                role.id,
                                permission.id,
                            ),
                        )

                        if existing is None:

                            db.add(
                                RolePermission(
                                    role_id=role.id,
                                    permission_id=permission.id,
                                )
                            )

        print("RBAC initialization completed successfully.")

    finally:
        engine.dispose()


if __name__ == "__main__":
    seed_roles_and_permissions()