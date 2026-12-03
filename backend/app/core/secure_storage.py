
import keyring


class SecureStorageError(RuntimeError):
    """Raised when a secure OS credential store is unavailable."""


# These are OS-backed credential stores supported by Python keyring.
SECURE_BACKEND_PREFIXES = (
    "keyring.backends.macOS",
    "keyring.backends.Windows",
    "keyring.backends.SecretService",
    "keyring.backends.kwallet",
)


def _get_secure_backend():
    """Return a supported OS-backed credential storage backend."""

    try:
        backend = keyring.get_keyring()
        backend_module = backend.__class__.__module__
        priority = backend.priority
    except Exception as exc:
        raise SecureStorageError(
            "Unable to access the system credential store."
        ) from exc

    supported = any(
        backend_module.startswith(prefix)
        for prefix in SECURE_BACKEND_PREFIXES
    )

    if not supported or priority <= 0:
        raise SecureStorageError(
            "No supported secure credential store is available."
        )

    return backend


def store_secret(service: str, username: str, secret: str) -> None:
    """Store a secret in the OS credential store."""

    if not service or not username or not secret:
        raise ValueError("Service, username and secret are required.")

    backend = _get_secure_backend()
    backend.set_password(service, username, secret)


def retrieve_secret(service: str, username: str) -> str | None:
    """Retrieve a secret from the OS credential store."""

    if not service or not username:
        raise ValueError("Service and username are required.")

    backend = _get_secure_backend()
    return backend.get_password(service, username)


def delete_secret(service: str, username: str) -> None:
    """Delete a secret from the OS credential store."""

    if not service or not username:
        raise ValueError("Service and username are required.")

    backend = _get_secure_backend()

    try:
        backend.delete_password(service, username)
    except keyring.errors.PasswordDeleteError:
        pass
