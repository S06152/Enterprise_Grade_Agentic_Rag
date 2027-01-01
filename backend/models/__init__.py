"""
SQLAlchemy model registration.

Import models here so that Alembic can discover
their metadata through Base.metadata.
"""

from backend.models.user import User
from backend.models.role import Role
from backend.models.permission import Permission
from backend.models.user_role import UserRole
from backend.models.role_permission import RolePermission
from backend.models.document import Document
from backend.models.document_version import DocumentVersion
from backend.models.password_reset import PasswordResetToken
from backend.models.revoked_token import RevokedToken
from backend.models.document_chunk import DocumentChunk
from backend.models.ingestion_job import IngestionJob

__all__ = [
    "User",
    "Role",
    "Permission",
    "UserRole",
    "RolePermission",
    "Document",
    "DocumentVersion",
    "PasswordResetToken",
    "RevokedToken",
    "DocumentChunk",
    "IngestionJob"
]