
import os
from pathlib import Path

import sqlcipher3
from platformdirs import user_data_dir
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.pool import NullPool

from app.core.key_manager import KeyManager


DATABASE_KEY_PURPOSE = "database"
DATABASE_FILENAME = "aegisvault.db"
DATABASE_TIMEOUT_SECONDS = 30


def default_database_path() -> Path:
    """Return the cross-platform application database location."""

    return (
        Path(user_data_dir("AegisVault", appauthor=False))
        / "database"
        / DATABASE_FILENAME
    )


def _secure_directory(path: Path) -> None:
    """Restrict application-owned database directory permissions."""

    path.mkdir(parents=True, exist_ok=True)

    if os.name != "nt":
        os.chmod(path, 0o700)


def _secure_file(path: Path) -> None:
    """Restrict database file permissions on POSIX systems."""

    if os.name != "nt" and path.exists():
        os.chmod(path, 0o600)


def create_database_engine(
    key_manager: KeyManager,
    database_path: Path | str | None = None,
) -> Engine:
    """
    Create an SQLAlchemy engine backed by SQLCipher.

    Database keys are derived only when a connection is opened.
    Connections are not pooled and must be disposed when the
    vault is locked.
    """

    if not key_manager.is_unlocked:
        raise RuntimeError(
            "Vault must be unlocked before opening the database."
        )

    if database_path is None:
        path = default_database_path()
        _secure_directory(path.parent)
    else:
        path = Path(database_path)
        path.parent.mkdir(parents=True, exist_ok=True)

    # Restrict an existing database file before opening it.
    _secure_file(path)

    def create_encrypted_connection():
        if not key_manager.is_unlocked:
            raise RuntimeError("Vault is locked.")

        database_key = key_manager.derive_subkey(
            DATABASE_KEY_PURPOSE
        )

        connection = sqlcipher3.connect(
            str(path),
            timeout=DATABASE_TIMEOUT_SECONDS,
            check_same_thread=False,
        )

        try:
            # Restrict newly created database files immediately.
            _secure_file(path)

            # Apply encryption key before accessing database contents.
            connection.execute(
                f"PRAGMA key = \"x'{database_key.hex()}'\""
            )

            # Confirm SQLCipher is active.
            cipher_version = connection.execute(
                "PRAGMA cipher_version;"
            ).fetchone()

            if not cipher_version or not cipher_version[0]:
                raise RuntimeError("SQLCipher is not available.")

            # Protect sensitive SQLite memory allocations.
            connection.execute(
                "PRAGMA cipher_memory_security = ON;"
            )

            # Enforce relational integrity.
            connection.execute(
                "PRAGMA foreign_keys = ON;"
            )

            # Wait up to 30 seconds when another connection holds a lock.
            connection.execute(
                "PRAGMA busy_timeout = 30000;"
            )

            # Explicitly request full transaction durability.
            connection.execute(
                "PRAGMA synchronous = FULL;"
            )

            # Overwrite deleted database content where SQLite supports it.
            connection.execute(
                "PRAGMA secure_delete = ON;"
            )

            # Force database access to verify the encryption key.
            connection.execute(
                "SELECT count(*) FROM sqlite_master;"
            ).fetchone()

            return connection

        except Exception:
            connection.close()
            raise

    return create_engine(
        "sqlite+pysqlite://",
        creator=create_encrypted_connection,
        poolclass=NullPool,
        future=True,
    )
