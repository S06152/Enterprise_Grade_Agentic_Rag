from fastapi import HTTPException, status

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.rbac import (
    DocumentPermission,
    RoleName,
)

from backend.models import (
    Document,
    Permission,
    Role,
    RolePermission,
    User,
    UserRole,
)


def get_user_role(
    db: Session,
    user_id: str,
) -> str | None:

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

    return db.scalar(stmt)


def has_permission(
    db: Session,
    user_id: str,
    permission_name: str,
) -> bool:

    if permission_name not in {
        permission.value
        for permission in DocumentPermission
    }:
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
        .where(
            User.id == user_id,
            User.is_active.is_(True),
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

    return get_user_role(
        db,
        user_id,
    ) == RoleName.ADMIN.value


def get_authorized_document(
    db: Session,
    user_id: str,
    document_id: str,
    permission_name: str,
) -> Document:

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

    if permission_name not in {
        DocumentPermission.LIST.value,
        DocumentPermission.SEARCH.value,
    }:
        raise HTTPException(
            status_code=403,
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