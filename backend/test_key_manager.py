
import pytest

from app.core.encryption import generate_master_key
from app.core.key_manager import KeyManager

import time
import pytest
from app.core.key_manager import (
    KeyManager,
    DEFAULT_IDLE_TIMEOUT_SECONDS,
)


def test_vault_starts_locked():
    manager = KeyManager()

    assert manager.is_unlocked is False


def test_unlock_vault():
    manager = KeyManager()
    manager.unlock(generate_master_key())

    assert manager.is_unlocked is True


def test_derive_independent_subkeys():
    manager = KeyManager()
    manager.unlock(generate_master_key())

    database_key = manager.derive_subkey("database")
    document_key = manager.derive_subkey("documents")

    assert len(database_key) == 32
    assert len(document_key) == 32
    assert database_key != document_key


def test_locked_vault_cannot_derive_keys():
    manager = KeyManager()

    with pytest.raises(RuntimeError):
        manager.derive_subkey("database")


def test_lock_vault():
    manager = KeyManager()
    manager.unlock(generate_master_key())

    manager.lock()

    assert manager.is_unlocked is False


def test_invalid_master_key_rejected():
    manager = KeyManager()

    with pytest.raises(ValueError):
        manager.unlock(b"invalid")


def test_default_idle_timeout_is_five_minutes():
    manager = KeyManager()

    assert manager._idle_timeout_seconds == 300


def test_vault_automatically_locks_after_inactivity():
    manager = KeyManager(idle_timeout_seconds=0.2)

    manager.unlock(b"x" * 32)

    assert manager.is_unlocked is True

    time.sleep(0.35)

    assert manager.is_unlocked is False

    with pytest.raises(RuntimeError, match="Vault is locked"):
        manager.derive_subkey("database")


def test_user_activity_resets_idle_timer():
    manager = KeyManager(idle_timeout_seconds=0.4)

    manager.unlock(b"x" * 32)

    time.sleep(0.25)
    manager.record_activity()

    time.sleep(0.25)

    assert manager.is_unlocked is True

    time.sleep(0.25)

    assert manager.is_unlocked is False
