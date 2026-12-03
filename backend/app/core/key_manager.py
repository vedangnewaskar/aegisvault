
import threading

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF


KEY_SIZE = 32
DEFAULT_IDLE_TIMEOUT_SECONDS = 300


class KeyManager:
    """Manage the active Vault Master Key in memory."""

    def __init__(
        self,
        idle_timeout_seconds: float = DEFAULT_IDLE_TIMEOUT_SECONDS,
    ):
        if idle_timeout_seconds <= 0:
            raise ValueError("Idle timeout must be greater than zero.")

        self._master_key = None
        self._idle_timeout_seconds = idle_timeout_seconds
        self._idle_timer = None
        self._timer_generation = 0
        self._state_lock = threading.RLock()
        self._locking = False
        self._before_lock_callback = None

    @property
    def is_unlocked(self) -> bool:
        with self._state_lock:
            return self._master_key is not None and not self._locking

    def set_before_lock_callback(self, callback) -> None:
        """Register cleanup to run before the master key is cleared."""

        with self._state_lock:
            self._before_lock_callback = callback

    def unlock(self, master_key: bytes) -> None:
        if len(master_key) != KEY_SIZE:
            raise ValueError("Master key must be exactly 32 bytes.")

        with self._state_lock:
            if self._locking:
                raise RuntimeError("Vault is currently locking.")

            if self._master_key is not None:
                raise RuntimeError("Vault is already unlocked.")

            self._master_key = bytearray(master_key)
            self._schedule_idle_lock_locked()

    def derive_subkey(self, purpose: str) -> bytes:
        with self._state_lock:
            if self._master_key is None or self._locking:
                raise RuntimeError("Vault is locked.")

            return HKDF(
                algorithm=hashes.SHA256(),
                length=KEY_SIZE,
                salt=None,
                info=f"AegisVault-v1-{purpose}".encode("utf-8"),
            ).derive(bytes(self._master_key))

    def record_activity(self) -> None:
        """Reset the idle timer after authenticated user activity."""

        with self._state_lock:
            if self._master_key is None or self._locking:
                raise RuntimeError("Vault is locked.")

            self._schedule_idle_lock_locked()

    def _schedule_idle_lock_locked(self) -> None:
        if self._idle_timer is not None:
            self._idle_timer.cancel()

        self._timer_generation += 1
        generation = self._timer_generation

        self._idle_timer = threading.Timer(
            self._idle_timeout_seconds,
            self._automatic_lock,
            args=(generation,),
        )

        self._idle_timer.daemon = True
        self._idle_timer.start()

    def _automatic_lock(self, generation: int) -> None:
        """Lock only if this timer is still the current timer."""

        self._perform_lock(expected_generation=generation)

    def _perform_lock(self, expected_generation=None) -> None:
        with self._state_lock:
            if self._master_key is None or self._locking:
                return

            # Check the timer generation and begin locking atomically.
            if (
                expected_generation is not None
                and expected_generation != self._timer_generation
            ):
                return

            self._locking = True
            self._timer_generation += 1

            if self._idle_timer is not None:
                self._idle_timer.cancel()
                self._idle_timer = None

            callback = self._before_lock_callback

        try:
            if callback is not None:
                callback()
        finally:
            with self._state_lock:
                self._clear_master_key_locked()
                self._locking = False

    def _clear_master_key_locked(self) -> None:
        if self._idle_timer is not None:
            self._idle_timer.cancel()
            self._idle_timer = None

        if self._master_key is not None:
            for index in range(len(self._master_key)):
                self._master_key[index] = 0

            self._master_key = None

    def lock(self) -> None:
        """Close dependent resources and clear the master key."""

        self._perform_lock()
