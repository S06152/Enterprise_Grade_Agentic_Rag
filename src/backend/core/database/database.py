from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import (
    DeclarativeBase,
    Session,
    sessionmaker,
)

from src.backend.core.config import get_settings


settings = get_settings()


class Base(DeclarativeBase):
    """Base class for SQLAlchemy ORM models."""
    pass


def create_database_engine() -> Engine:
    """Create the PostgreSQL database engine."""

    if not settings.DATABASE_URL:
        raise RuntimeError(
            "DATABASE_URL is not configured."
        )

    database_url = settings.DATABASE_URL

    if database_url.startswith("postgresql://"):
        database_url = database_url.replace(
            "postgresql://",
            "postgresql+psycopg://",
            1,
        )

    return create_engine(
        database_url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
        pool_timeout=10,
    )


engine = (
    create_database_engine()
    if settings.DATABASE_URL
    else None
)


SessionLocal = (
    sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )
    if engine is not None
    else None
)


def get_db() -> Generator[Session, None, None]:
    """Provide a database session."""

    if SessionLocal is None:
        raise RuntimeError(
            "Database connection is not configured."
        )

    with SessionLocal() as session:
        yield session


def check_database_connection() -> bool:
    """Verify PostgreSQL connectivity."""

    if engine is None:
        return False

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return True

    except Exception:
        return False