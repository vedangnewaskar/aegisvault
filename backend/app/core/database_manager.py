
from contextlib import contextmanager
from threading import Condition, RLock

from sqlalchemy.orm import Session, sessionmaker

from app.core.database import create_database_engine
from app.core.key_manager import KeyManager


class DatabaseManager:
    """Manage encrypted database lifecycle and active connections."""

    def __init__(self, key_manager: KeyManager, database_path=None):
        self._key_manager = key_manager
        self._database_path = database_path

        self._engine = None
        self._session_factory = None

        self._condition = Condition()
        self._lifecycle_lock = RLock()
        self._active_sessions = 0
        self._closing = False

        self._key_manager.set_before_lock_callback(self.close)

    @property
    def is_open(self) -> bool:
        with self._condition:
            return (
                self._engine is not None
                and not self._closing
                and self._key_manager.is_unlocked
            )

    def open(self):
        """Open the encrypted database safely."""

        with self._lifecycle_lock:
            if not self._key_manager.is_unlocked:
                raise RuntimeError("Vault must be unlocked.")

            self.close()

            engine = create_database_engine(
                self._key_manager,
                self._database_path,
            )

            try:
                if not self._key_manager.is_unlocked:
                    raise RuntimeError(
                        "Vault was locked while opening the database."
                    )

                factory = sessionmaker(
                    bind=engine,
                    class_=Session,
                    expire_on_commit=False,
                )

                with self._condition:
                    self._engine = engine
                    self._session_factory = factory

            except BaseException:
                engine.dispose()
                raise

    @contextmanager
    def session(self):
        """Provide a short-lived, managed database session."""

        with self._condition:
            if (
                self._closing
                or self._engine is None
                or self._session_factory is None
                or not self._key_manager.is_unlocked
            ):
                raise RuntimeError(
                    "Database is unavailable. Unlock the vault first."
                )

            self._active_sessions += 1
            factory = self._session_factory

        session = None

        try:
            session = factory()

            if not self._key_manager.is_unlocked:
                raise RuntimeError("Vault is locked.")

            yield session

            if not self._key_manager.is_unlocked:
                raise RuntimeError(
                    "Vault was locked during database access."
                )

        except BaseException:
            if session is not None:
                try:
                    session.rollback()
                except Exception:
                    pass
            raise

        finally:
            try:
                if session is not None:
                    session.close()
            finally:
                with self._condition:
                    self._active_sessions -= 1
                    self._condition.notify_all()

    def close(self):
        """Wait for active operations and dispose of the engine."""

        with self._lifecycle_lock:
            with self._condition:
                self._closing = True

                while self._active_sessions > 0:
                    self._condition.wait()

                engine = self._engine

                self._engine = None
                self._session_factory = None

            try:
                if engine is not None:
                    engine.dispose()
            finally:
                with self._condition:
                    self._closing = False
                    self._condition.notify_all()

    def lock(self):
        """Close database access before locking the vault."""

        self.close()
        self._key_manager.lock()

    @contextmanager
    def connection(self):
        """Provide a managed connection for migrations and tooling."""

        with self._condition:
            if (
                self._closing
                or self._engine is None
                or not self._key_manager.is_unlocked
            ):
                raise RuntimeError(
                    "Database is unavailable. Unlock the vault first."
                )

            self._active_sessions += 1
            engine = self._engine

        connection = None

        try:
            connection = engine.connect()

            if not self._key_manager.is_unlocked:
                raise RuntimeError("Vault is locked.")

            yield connection

            if not self._key_manager.is_unlocked:
                raise RuntimeError(
                    "Vault was locked during database access."
                )

        except BaseException:
            if connection is not None:
                try:
                    if connection.in_transaction():
                        connection.rollback()
                except Exception:
                    pass
            raise

        finally:
            try:
                if connection is not None:
                    connection.close()
            finally:
                with self._condition:
                    self._active_sessions -= 1
                    self._condition.notify_all()
