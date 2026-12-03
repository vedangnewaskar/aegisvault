
import threading
import time

import pytest
from sqlalchemy import text

from app.core.key_manager import KeyManager
from app.core.database_manager import DatabaseManager


def create_unlocked_manager(tmp_path):
    key_manager = KeyManager()
    key_manager.unlock(b"A" * 32)

    database_manager = DatabaseManager(
        key_manager,
        tmp_path / "manager.db",
    )

    return key_manager, database_manager


def test_database_manager_opens_database(tmp_path):
    key_manager, manager = create_unlocked_manager(tmp_path)

    manager.open()

    assert manager.is_open is True

    manager.lock()


def test_database_manager_creates_sessions(tmp_path):
    key_manager, manager = create_unlocked_manager(tmp_path)

    manager.open()

    with manager.session() as session:
        session.execute(
            text("CREATE TABLE accounts (id INTEGER PRIMARY KEY, name TEXT)")
        )

        session.execute(
            text("INSERT INTO accounts (name) VALUES ('Savings')")
        )

        session.commit()

        result = session.execute(
            text("SELECT name FROM accounts")
        ).scalar_one()

        assert result == "Savings"

    manager.lock()


def test_locked_vault_cannot_open_database(tmp_path):
    key_manager = KeyManager()
    manager = DatabaseManager(
        key_manager,
        tmp_path / "locked.db",
    )

    with pytest.raises(RuntimeError, match="Vault must be unlocked"):
        manager.open()


def test_closed_database_rejects_sessions(tmp_path):
    key_manager, manager = create_unlocked_manager(tmp_path)

    manager.open()
    manager.close()

    assert manager.is_open is False

    with pytest.raises(RuntimeError, match="Database is unavailable"):
        with manager.session():
            pass

    key_manager.lock()


def test_lock_closes_database_and_locks_vault(tmp_path):
    key_manager, manager = create_unlocked_manager(tmp_path)

    manager.open()
    manager.lock()

    assert manager.is_open is False
    assert key_manager.is_unlocked is False


def test_lock_waits_for_active_session(tmp_path):
    key_manager, manager = create_unlocked_manager(tmp_path)

    manager.open()

    session_started = threading.Event()
    allow_session_to_finish = threading.Event()
    lock_finished = threading.Event()

    def active_session():
        with manager.session():
            session_started.set()
            allow_session_to_finish.wait(timeout=5)

    def lock_database():
        manager.lock()
        lock_finished.set()

    session_thread = threading.Thread(target=active_session)
    session_thread.start()

    assert session_started.wait(timeout=2)

    lock_thread = threading.Thread(target=lock_database)
    lock_thread.start()

    # Give the lock thread time to begin waiting.
    time.sleep(0.1)

    assert lock_finished.is_set() is False

    allow_session_to_finish.set()

    session_thread.join(timeout=3)
    lock_thread.join(timeout=3)

    assert not session_thread.is_alive()
    assert not lock_thread.is_alive()
    assert lock_finished.is_set()
    assert key_manager.is_unlocked is False


def test_new_sessions_rejected_while_locking(tmp_path):
    key_manager, manager = create_unlocked_manager(tmp_path)

    manager.open()

    session_started = threading.Event()
    allow_session_to_finish = threading.Event()

    def active_session():
        with manager.session():
            session_started.set()
            allow_session_to_finish.wait(timeout=5)

    session_thread = threading.Thread(target=active_session)
    session_thread.start()

    assert session_started.wait(timeout=2)

    lock_thread = threading.Thread(target=manager.lock)
    lock_thread.start()

    # Wait until the manager begins its closing phase.
    deadline = time.monotonic() + 2

    while not manager._closing and time.monotonic() < deadline:
        time.sleep(0.01)

    try:
        with pytest.raises(RuntimeError, match="Database is unavailable"):
            with manager.session():
                pass
    finally:
        allow_session_to_finish.set()

    session_thread.join(timeout=3)
    lock_thread.join(timeout=3)

    assert not session_thread.is_alive()
    assert not lock_thread.is_alive()
    assert key_manager.is_unlocked is False


def test_automatic_idle_lock_closes_database(tmp_path):
    key_manager = KeyManager(idle_timeout_seconds=0.3)
    key_manager.unlock(b"A" * 32)

    manager = DatabaseManager(
        key_manager,
        tmp_path / "automatic_lock.db",
    )

    manager.open()

    assert manager.is_open is True

    deadline = time.monotonic() + 3

    while key_manager.is_unlocked and time.monotonic() < deadline:
        time.sleep(0.02)

    assert key_manager.is_unlocked is False
    assert manager.is_open is False

    with pytest.raises(RuntimeError, match="Database is unavailable"):
        with manager.session():
            pass



def test_concurrent_open_calls_are_serialized(tmp_path):
    key_manager, manager = create_unlocked_manager(tmp_path)

    barrier = threading.Barrier(5)
    errors = []

    def open_database():
        try:
            barrier.wait(timeout=5)
            manager.open()
        except Exception as exc:
            errors.append(exc)

    threads = [
        threading.Thread(target=open_database)
        for _ in range(5)
    ]

    for thread in threads:
        thread.start()

    for thread in threads:
        thread.join(timeout=10)

    assert all(not thread.is_alive() for thread in threads)
    assert errors == []
    assert manager.is_open

    manager.lock()


def test_session_counter_released_when_session_close_fails(
    tmp_path,
    monkeypatch,
):
    key_manager, manager = create_unlocked_manager(tmp_path)
    manager.open()

    class FailingSession:
        def rollback(self):
            pass

        def close(self):
            raise RuntimeError("Session cleanup failed")

    monkeypatch.setattr(
        manager,
        "_session_factory",
        lambda: FailingSession(),
    )

    with pytest.raises(RuntimeError, match="Session cleanup failed"):
        with manager.session():
            pass

    with manager._condition:
        assert manager._active_sessions == 0

    manager.lock()


def test_connection_counter_released_when_close_fails(
    tmp_path,
    monkeypatch,
):
    key_manager, manager = create_unlocked_manager(tmp_path)
    manager.open()

    class FailingConnection:
        def in_transaction(self):
            return False

        def close(self):
            raise RuntimeError("Connection cleanup failed")

    monkeypatch.setattr(
        manager._engine,
        "connect",
        lambda: FailingConnection(),
    )

    with pytest.raises(RuntimeError, match="Connection cleanup failed"):
        with manager.connection():
            pass

    with manager._condition:
        assert manager._active_sessions == 0

    manager.lock()
