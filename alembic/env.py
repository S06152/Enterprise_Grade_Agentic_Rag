from logging.config import fileConfig

from alembic import context

from src.backend.core.database.database import (
    Base,
    create_database_engine,
)

import src.backend.model_registry  # noqa: F401


# Alembic configuration
config = context.config


# Configure logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)


# SQLAlchemy metadata
target_metadata = Base.metadata


def run_migrations_online() -> None:
    """Run migrations using the configured PostgreSQL engine."""

    engine = create_database_engine()

    try:
        with engine.connect() as connection:

            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                compare_type=True,
            )

            with context.begin_transaction():
                context.run_migrations()

    finally:
        engine.dispose()


run_migrations_online()