from sqlalchemy.orm import configure_mappers

from src.backend.core.database.database import Base

import src.backend.model_registry  # noqa: F401


EXPECTED_TABLES = {
    "users",
    "roles",
    "permissions",
    "user_roles",
    "role_permissions",
    "documents",
    "password_reset_tokens",
}


def validate_models() -> dict:
    """Validate registered SQLAlchemy ORM models."""

    # Validate ORM mapper configuration.
    configure_mappers()

    # Resolve foreign-key dependencies.
    Base.metadata.sorted_tables

    registered_tables = set(
        Base.metadata.tables.keys()
    )

    missing_tables = EXPECTED_TABLES - registered_tables

    unexpected_tables = registered_tables - EXPECTED_TABLES

    if missing_tables or unexpected_tables:
        raise RuntimeError(
            "SQLAlchemy model registration mismatch. "
            f"Missing: {sorted(missing_tables)}; "
            f"Unexpected: {sorted(unexpected_tables)}"
        )

    return {
        "status": "healthy",
        "registered_models": len(registered_tables),
        "tables": sorted(registered_tables),
    }