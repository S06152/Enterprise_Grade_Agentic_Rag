from fastapi import HTTPException, status

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.backend.authorization.services.rbac import (
    DocumentPermission,
    RoleName,
)

from src.backend.model_registry import (
    Document,
    Permission,
    Role,
    RolePermission,
    User,
    UserRole,
)


ALLOWED_DOCUMENT_PERMISSIONS = {
    permission.value
    for permission in DocumentPermission
}

SINGLE_DOCUMENT_PERMISSIONS = {
    DocumentPermission.VIEW.value,
    DocumentPermission.UPDATE.value,
    DocumentPermission.DELETE.value,
}

COLLECTION_PERMISSIONS = {
    DocumentPermission.LIST.value,
    DocumentPermission.SEARCH.value,
}


def get_user_role(
    db: Session,
    user_id: str,
) -> str | None:
    """Retrieve the active user's assigned role."""

    stmt = (
        select(Role.name)
        .join(
            UserRole,
            UserRole.role_id == Role.id,
        )
        .join(
            User,
            User.id == UserRole.user_id,
        )
        .where(
            User.id == user_id,
            User.is_active.is_(True),
        )
    )

    role = db.scalar(stmt)

    if role not in {
        RoleName.ADMIN.value,
        RoleName.EMPLOYEE.value,
    }:
        return None

    return role


def has_permission(
    db: Session,
    user_id: str,
    permission_name: str,
) -> bool:
    """Check whether the active user has a permission."""

    if permission_name not in ALLOWED_DOCUMENT_PERMISSIONS:
        return False

    stmt = (
        select(Permission.id)
        .join(
            RolePermission,
            RolePermission.permission_id == Permission.id,
        )
        .join(
            UserRole,
            UserRole.role_id == RolePermission.role_id,
        )
        .join(
            User,
            User.id == UserRole.user_id,
        )
        .join(
            Role,
            Role.id == UserRole.role_id,
        )
        .where(
            User.id == user_id,
            User.is_active.is_(True),
            Role.name.in_(
                [
                    RoleName.ADMIN.value,
                    RoleName.EMPLOYEE.value,
                ]
            ),
            Permission.name == permission_name,
        )
        .limit(1)
    )

    return db.scalar(stmt) is not None


def require_permission(
    db: Session,
    user_id: str,
    permission_name: str,
) -> None:
    """Reject users without the required permission."""

    if not has_permission(
        db,
        user_id,
        permission_name,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permission denied.",
        )


def is_admin(
    db: Session,
    user_id: str,
) -> bool:
    """Check whether the active user is an Admin."""

    return (
        get_user_role(db, user_id)
        == RoleName.ADMIN.value
    )


def get_authorized_document(
    db: Session,
    user_id: str,
    document_id: str,
    permission_name: str,
) -> Document:
    """Retrieve a document only when access is authorized."""

    if permission_name not in SINGLE_DOCUMENT_PERMISSIONS:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid document operation.",
        )

    require_permission(
        db,
        user_id,
        permission_name,
    )

    stmt = select(Document).where(
        Document.id == document_id
    )

    if not is_admin(db, user_id):
        stmt = stmt.where(
            Document.owner_user_id == user_id
        )

    document = db.scalar(stmt)

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    return document


def get_authorized_documents_query(
    db: Session,
    user_id: str,
    permission_name: str,
):
    """Build an owner-filtered document query."""

    if permission_name not in COLLECTION_PERMISSIONS:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid document operation.",
        )

    require_permission(
        db,
        user_id,
        permission_name,
    )

    stmt = select(Document)

    if not is_admin(db, user_id):
        stmt = stmt.where(
            Document.owner_user_id == user_id
        )

    return stmt