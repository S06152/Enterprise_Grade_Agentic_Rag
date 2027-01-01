"""
Enterprise Grade Agentic RAG Platform

Central SQLAlchemy Model Registry

Responsibilities:
- Register all existing SQLAlchemy models
- Make models discoverable by Alembic
- Preserve existing database table mappings
- Support feature-based module organization

Important:
- All models must use the same SQLAlchemy Base.
- This file does not create database tables.
- This file does not execute database migrations.
"""

# ============================================================
# Authentication Models
# ============================================================

from backend.authentication.models.user import User

from backend.authentication.models.password_reset import (
    PasswordResetToken,
)

from backend.authentication.models.revoked_token import (
    RevokedToken,
)


# ============================================================
# Authorization Models
# ============================================================

from backend.authorization.models.role import Role

from backend.authorization.models.permission import Permission

from backend.authorization.models.user_role import UserRole

from backend.authorization.models.role_permission import (
    RolePermission,
)


# ============================================================
# Document Models
# ============================================================

from backend.documents.models.document import Document

from backend.documents.models.document_version import (
    DocumentVersion,
)


# ============================================================
# Ingestion Models
# ============================================================

from backend.ingestion.models.document_chunk import (
    DocumentChunk,
)

from backend.ingestion.models.ingestion_job import (
    IngestionJob,
)


# ============================================================
# Export Registered Models
# ============================================================

__all__ = [
    "User",
    "PasswordResetToken",
    "RevokedToken",
    "Role",
    "Permission",
    "UserRole",
    "RolePermission",
    "Document",
    "DocumentVersion",
    "DocumentChunk",
    "IngestionJob",
]