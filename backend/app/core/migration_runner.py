
from pathlib import Path

from alembic import command
from alembic.config import Config

from app.core.database_manager import DatabaseManager


def _get_alembic_config() -> Config:
    """Load the project's Alembic configuration."""

    backend_directory = Path(__file__).resolve().parents[2]
    alembic_ini = backend_directory / "alembic.ini"

    if not alembic_ini.exists():
        raise FileNotFoundError(
            f"Alembic configuration not found: {alembic_ini}"
        )

    return Config(str(alembic_ini))


def create_migration(
    database_manager: DatabaseManager,
    message: str,
) -> None:
    """Generate a migration using an existing SQLCipher connection."""

    if not isinstance(message, str) or not message.strip():
        raise ValueError("Migration message cannot be empty.")

    config = _get_alembic_config()

    with database_manager.connection() as connection:
        config.attributes["connection"] = connection

        # Apply all existing migrations to the temporary database.
        command.upgrade(config, "head")

        # Generate the next migration from model differences.
        command.revision(
            config,
            message=message.strip(),
            autogenerate=True,
        )


def upgrade_database(
    database_manager: DatabaseManager,
    revision: str = "head",
) -> None:
    """Apply migrations using an existing SQLCipher connection."""

    config = _get_alembic_config()

    with database_manager.connection() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, revision)


def downgrade_database(
    database_manager: DatabaseManager,
    revision: str = "base",
) -> None:
    """Roll back migrations using an existing SQLCipher connection."""

    config = _get_alembic_config()

    with database_manager.connection() as connection:
        config.attributes["connection"] = connection
        command.downgrade(config, revision)
