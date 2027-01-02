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

from src.backend.authentication.models.user import User

from src.backend.authentication.models.password_reset import (
    PasswordResetToken,
)

from src.backend.authentication.models.revoked_token import (
    RevokedToken,
)


# ============================================================
# Authorization Models
# ============================================================

from src.backend.authorization.models.role import Role

from src.backend.authorization.models.permission import Permission

from src.backend.authorization.models.user_role import UserRole

from src.backend.authorization.models.role_permission import (
    RolePermission,
)


# ============================================================
# Document Models
# ============================================================

from src.backend.documents.models.document import Document

from src.backend.documents.models.document_version import (
    DocumentVersion,
)


# ============================================================
# Ingestion Models
# ============================================================

from src.backend.ingestion.models.document_chunk import (
    DocumentChunk,
)

from src.backend.ingestion.models.ingestion_job import (
    IngestionJob,
)
from src.backend.vector_store.models.document_embedding import (
    DocumentEmbedding,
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
    "DocumentEmbedding"
]