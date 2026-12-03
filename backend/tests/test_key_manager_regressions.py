import threading

import pytest

from app.core.key_manager import KeyManager


@pytest.fixture
def key_manager():
    manager = KeyManager(idle_timeout_seconds=120)
    manager.unlock(b"a" * 32)

    yield manager

    manager.lock()


def test_master_key_must_be_32_bytes():
    manager = KeyManager()

    with pytest.raises(ValueError):
        manager.unlock(b"short")


def test_unlock_rejects_already_unlocked_vault(key_manager):
    original_subkey = key_manager.derive_subkey("database")

    with pytest.raises(RuntimeError):
        key_manager.unlock(b"b" * 32)

    assert key_manager.is_unlocked
    assert key_manager.derive_subkey("database") == original_subkey


def test_subkeys_are_different_for_different_purposes(key_manager):
    database_key = key_manager.derive_subkey("database")
    documents_key = key_manager.derive_subkey("documents")

    assert database_key != documents_key
    assert len(database_key) == 32
    assert len(documents_key) == 32


def test_lock_clears_master_key(key_manager):
    master_key_reference = key_manager._master_key

    key_manager.lock()

    assert not key_manager.is_unlocked
    assert master_key_reference == bytearray(32)


def test_lock_callback_runs_before_key_is_cleared():
    manager = KeyManager(idle_timeout_seconds=120)
    manager.unlock(b"a" * 32)

    callback_results = []

    def callback():
        callback_results.append(manager._master_key is not None)

    manager.set_before_lock_callback(callback)
    manager.lock()

    assert callback_results == [True]
    assert not manager.is_unlocked


def test_key_is_cleared_even_if_callback_fails():
    manager = KeyManager(idle_timeout_seconds=120)
    manager.unlock(b"a" * 32)

    def failing_callback():
        raise RuntimeError("Cleanup failed")

    manager.set_before_lock_callback(failing_callback)

    with pytest.raises(RuntimeError):
        manager.lock()

    assert not manager.is_unlocked
    assert manager._master_key is None


def test_old_timer_cannot_lock_after_new_activity(key_manager):
    old_generation = key_manager._timer_generation

    key_manager.record_activity()

    key_manager._automatic_lock(old_generation)

    assert key_manager.is_unlocked


def test_timer_race_does_not_lock_after_activity(key_manager, monkeypatch):
    old_generation = key_manager._timer_generation

    reached_lock = threading.Event()
    continue_lock = threading.Event()

    original_perform_lock = key_manager._perform_lock

    def delayed_lock(expected_generation=None):
        reached_lock.set()
        assert continue_lock.wait(timeout=5)

        return original_perform_lock(
            expected_generation=expected_generation
        )

    monkeypatch.setattr(
        key_manager,
        "_perform_lock",
        delayed_lock,
    )

    timer_thread = threading.Thread(
        target=key_manager._automatic_lock,
        args=(old_generation,),
    )

    timer_thread.start()

    assert reached_lock.wait(timeout=5)

    key_manager.record_activity()

    continue_lock.set()
    timer_thread.join(timeout=5)

    assert not timer_thread.is_alive()
    assert key_manager.is_unlocked