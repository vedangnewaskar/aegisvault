
import sqlite3

import pytest
import sqlcipher3
from sqlalchemy import text

from app.core.key_manager import KeyManager
from app.core.database import create_database_engine


def test_encrypted_database_creation(tmp_path):
    manager = KeyManager()
    manager.unlock(b"A" * 32)

    database_path = tmp_path / "test.db"

    engine = create_database_engine(
        manager,
        database_path,
    )

    try:
        with engine.connect() as connection:
            connection.execute(
                text("CREATE TABLE test_data (id INTEGER PRIMARY KEY, value TEXT)")
            )

            connection.execute(
                text("INSERT INTO test_data (value) VALUES ('secret data')")
            )

            connection.commit()

            result = connection.execute(
                text("SELECT value FROM test_data")
            ).scalar_one()

            assert result == "secret data"

    finally:
        engine.dispose()
        manager.lock()

    assert database_path.exists()


def test_database_is_not_plaintext_sqlite(tmp_path):
    manager = KeyManager()
    manager.unlock(b"B" * 32)

    database_path = tmp_path / "encrypted.db"

    engine = create_database_engine(
        manager,
        database_path,
    )

    try:
        with engine.connect() as connection:
            connection.execute(
                text("CREATE TABLE private_data (value TEXT)")
            )
            connection.execute(
                text("INSERT INTO private_data VALUES ('confidential')")
            )
            connection.commit()

    finally:
        engine.dispose()
        manager.lock()

    with sqlite3.connect(str(database_path)) as connection:
        with pytest.raises(sqlite3.DatabaseError):
            connection.execute(
                "SELECT * FROM sqlite_master"
            ).fetchall()


def test_locked_vault_cannot_create_database(tmp_path):
    manager = KeyManager()

    with pytest.raises(RuntimeError, match="Vault must be unlocked"):
        create_database_engine(
            manager,
            tmp_path / "locked.db",
        )


def test_database_rejects_wrong_encryption_key(tmp_path):
    database_path = tmp_path / "wrong_key.db"

    first_manager = KeyManager()
    first_manager.unlock(b"C" * 32)

    engine = create_database_engine(
        first_manager,
        database_path,
    )

    try:
        with engine.connect() as connection:
            connection.execute(
                text("CREATE TABLE protected_data (value TEXT)")
            )
            connection.commit()
    finally:
        engine.dispose()
        first_manager.lock()

    second_manager = KeyManager()
    second_manager.unlock(b"D" * 32)

    wrong_engine = create_database_engine(
        second_manager,
        database_path,
    )

    try:
        with pytest.raises(Exception):
            with wrong_engine.connect() as connection:
                connection.execute(
                    text("SELECT * FROM sqlite_master")
                ).fetchall()
    finally:
        wrong_engine.dispose()
        second_manager.lock()

def test_existing_engine_cannot_open_connection_after_vault_lock(tmp_path):
    manager = KeyManager()
    manager.unlock(b"E" * 32)

    engine = create_database_engine(
        manager,
        tmp_path / "lock_test.db",
    )

    # Lock after creating the engine.
    manager.lock()

    try:
        with pytest.raises(RuntimeError, match="Vault is locked"):
            engine.connect()
    finally:
        engine.dispose()