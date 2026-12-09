
import base64
import json
import os
import tempfile
from cryptography.exceptions import InvalidTag
from app.core.key_manager import KeyManager
from pathlib import Path
import hmac 
from platformdirs import user_data_dir


from app.core.encryption import (
    generate_master_key,
    wrap_master_key,
    ARGON2_TIME_COST,
    ARGON2_MEMORY_COST,
    ARGON2_PARALLELISM,
)
from app.core.recovery import (
    generate_recovery_key,
    wrap_master_key_with_recovery_key,
    ARGON2_TIME_COST as RECOVERY_TIME_COST,
    ARGON2_MEMORY_COST as RECOVERY_MEMORY_COST,
    ARGON2_PARALLELISM as RECOVERY_PARALLELISM,
)


FORMAT_VERSION = 1


def _encode_wrapper(wrapper: dict) -> dict:
    """Convert encrypted key metadata from bytes to Base64 strings."""

    return {
        key: base64.b64encode(value).decode("ascii")
        for key, value in wrapper.items()
    }


def _default_metadata_path():
    return (
        Path(user_data_dir("AegisVault", appauthor=False))
        / "vault.json"
    )


def _save_metadata(metadata: dict, path: Path) -> None:
    """Save metadata atomically with restrictive file permissions."""

    path.parent.mkdir(parents=True, exist_ok=True)
    os.chmod(path.parent, 0o700)

    if path.exists():
        raise FileExistsError("An AegisVault vault already exists.")

    file_descriptor, temporary_name = tempfile.mkstemp(
        prefix=".vault-",
        suffix=".tmp",
        dir=path.parent,
    )

    try:
        os.fchmod(file_descriptor, 0o600)

        with os.fdopen(
            file_descriptor,
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(metadata, file, indent=4)
            file.flush()
            os.fsync(file.fileno())

        os.replace(temporary_name, path)
        os.chmod(path, 0o600)

    except Exception:
        try:
            os.close(file_descriptor)
        except OSError:
            pass

        if os.path.exists(temporary_name):
            os.unlink(temporary_name)

        raise


def initialize_vault(
    password: str,
    metadata_path: Path | None = None,
) -> str:
    """
    Initialize a new encrypted AegisVault.

    Returns the recovery key. The caller must display it securely
    and require the user to confirm that it has been saved.
    """

    if not isinstance(password, str) or not password:
        raise ValueError("Vault password cannot be empty.")

    path = (
        Path(metadata_path)
        if metadata_path is not None
        else _default_metadata_path()
    )

    if path.exists():
        raise FileExistsError("An AegisVault vault already exists.")

    master_key = generate_master_key()
    recovery_key = generate_recovery_key()

    password_wrapper = wrap_master_key(
        master_key,
        password,
    )

    recovery_wrapper = wrap_master_key_with_recovery_key(
        master_key,
        recovery_key,
    )

    metadata = {
        "format_version": FORMAT_VERSION,
        "key_algorithm": "AES-256-GCM",
        "recovery_key_confirmed": False,
        "kdf": {
            "algorithm": "Argon2id",
            "time_cost": ARGON2_TIME_COST,
            "memory_cost": ARGON2_MEMORY_COST,
            "parallelism": ARGON2_PARALLELISM,
        },
        "password_wrapper": _encode_wrapper(password_wrapper),
        "recovery_wrapper": {
            **_encode_wrapper(recovery_wrapper),
            "kdf": {
                "algorithm": "Argon2id",
                "time_cost": RECOVERY_TIME_COST,
                "memory_cost": RECOVERY_MEMORY_COST,
                "parallelism": RECOVERY_PARALLELISM,
            },
        },
    }

    _save_metadata(metadata, path)

    return recovery_key


def unlock_vault(
    password: str,
    key_manager: KeyManager,
    metadata_path: Path | None = None,
) -> None:
    """Unlock the vault using its password."""

    path = (
        Path(metadata_path)
        if metadata_path is not None
        else _default_metadata_path()
    )

    if not path.exists():
        raise FileNotFoundError("AegisVault has not been initialized.")

    with path.open("r", encoding="utf-8") as file:
        metadata = json.load(file)

    if metadata.get("format_version") != FORMAT_VERSION:
        raise ValueError("Unsupported vault format version.")

    wrapper_data = metadata["password_wrapper"]

    wrapper = {
        key: base64.b64decode(value, validate=True)
        for key, value in wrapper_data.items()
    }

    from app.core.encryption import unwrap_master_key

    try:
        master_key = unwrap_master_key(wrapper, password)
    except InvalidTag:
        raise ValueError("Incorrect vault password.") from None

    key_manager.unlock(master_key)


def unlock_vault_with_recovery_key(
    recovery_key: str,
    key_manager: KeyManager,
    metadata_path: Path | None = None,
) -> None:
    """Unlock the vault using its recovery key."""

    path = (
        Path(metadata_path)
        if metadata_path is not None
        else _default_metadata_path()
    )

    if not path.exists():
        raise FileNotFoundError("AegisVault has not been initialized.")

    with path.open("r", encoding="utf-8") as file:
        metadata = json.load(file)

    if metadata.get("format_version") != FORMAT_VERSION:
        raise ValueError("Unsupported vault format version.")

    wrapper_data = metadata["recovery_wrapper"]

    wrapper = {
        key: base64.b64decode(value, validate=True)
        for key, value in wrapper_data.items()
        if key != "kdf"
    }

    from app.core.recovery import unwrap_master_key_with_recovery_key

    try:
        master_key = unwrap_master_key_with_recovery_key(
            wrapper,
            recovery_key,
        )
    except Exception as exc:
        raise ValueError("Invalid recovery key.") from exc

    key_manager.unlock(master_key)


def _replace_metadata(metadata: dict, path: Path) -> None:
    """Atomically replace existing vault metadata."""

    path.parent.mkdir(parents=True, exist_ok=True)
    os.chmod(path.parent, 0o700)

    file_descriptor, temporary_name = tempfile.mkstemp(
        prefix=".vault-",
        suffix=".tmp",
        dir=path.parent,
    )

    try:
        os.fchmod(file_descriptor, 0o600)

        with os.fdopen(
            file_descriptor,
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(metadata, file, indent=4)
            file.flush()
            os.fsync(file.fileno())

        os.replace(temporary_name, path)
        os.chmod(path, 0o600)

    except Exception:
        try:
            os.close(file_descriptor)
        except OSError:
            pass

        if os.path.exists(temporary_name):
            os.unlink(temporary_name)

        raise

from cryptography.exceptions import InvalidTag


def confirm_recovery_key(
    recovery_key: str,
    confirmation: str,
    metadata_path: Path | None = None,
) -> bool:
    """Verify the recovery key and persist confirmation."""

    if not isinstance(recovery_key, str) or not isinstance(confirmation, str):
        return False

    if not hmac.compare_digest(recovery_key, confirmation):
        return False

    path = (
        Path(metadata_path)
        if metadata_path is not None
        else _default_metadata_path()
    )

    if not path.exists():
        raise FileNotFoundError("AegisVault has not been initialized.")

    with path.open("r", encoding="utf-8") as file:
        metadata = json.load(file)

    if metadata.get("format_version") != FORMAT_VERSION:
        raise ValueError("Unsupported vault format version.")

    wrapper_data = metadata["recovery_wrapper"]

    wrapper = {
        key: base64.b64decode(value, validate=True)
        for key, value in wrapper_data.items()
        if key != "kdf"
    }

    from app.core.recovery import unwrap_master_key_with_recovery_key

    try:
        unwrap_master_key_with_recovery_key(wrapper, recovery_key)
    except Exception:
        return False

    updated_metadata = dict(metadata)
    updated_metadata["recovery_key_confirmed"] = True

    _replace_metadata(updated_metadata, path)

    return True


def change_vault_password(
    current_password: str,
    new_password: str,
    metadata_path: Path | None = None,
) -> None:
    """Change the vault password without changing the master key."""

    if not isinstance(current_password, str) or not current_password:
        raise ValueError("Current password cannot be empty.")

    if not isinstance(new_password, str) or not new_password:
        raise ValueError("New password cannot be empty.")

    path = (
        Path(metadata_path)
        if metadata_path is not None
        else _default_metadata_path()
    )

    if not path.exists():
        raise FileNotFoundError("AegisVault has not been initialized.")

    with path.open("r", encoding="utf-8") as file:
        metadata = json.load(file)

    if metadata.get("format_version") != FORMAT_VERSION:
        raise ValueError("Unsupported vault format version.")

    wrapper_data = metadata["password_wrapper"]

    wrapper = {
        key: base64.b64decode(value, validate=True)
        for key, value in wrapper_data.items()
    }

    from app.core.encryption import unwrap_master_key

    try:
        master_key = unwrap_master_key(
            wrapper,
            current_password,
        )
    except InvalidTag:
        raise ValueError("Incorrect current password.") from None

    new_wrapper = wrap_master_key(
        master_key,
        new_password,
    )

    updated_metadata = dict(metadata)
    updated_metadata["password_wrapper"] = _encode_wrapper(
        new_wrapper
    )

    updated_metadata["kdf"] = {
        "algorithm": "Argon2id",
        "time_cost": ARGON2_TIME_COST,
        "memory_cost": ARGON2_MEMORY_COST,
        "parallelism": ARGON2_PARALLELISM,
    }

    _replace_metadata(updated_metadata, path)

def lock_vault(key_manager: KeyManager) -> None:
    """Lock the vault and clear its active master key."""

    key_manager.lock()



def get_vault_metadata_status(
    metadata_path: Path | None = None,
) -> dict:
    """Return non-secret vault setup metadata."""

    path = (
        Path(metadata_path)
        if metadata_path is not None
        else _default_metadata_path()
    )

    if not path.exists():
        return {
            "initialized": False,
            "recovery_key_confirmed": False,
            "database_initialized": False,
        }

    with path.open("r", encoding="utf-8") as file:
        metadata = json.load(file)

    if metadata.get("format_version") != FORMAT_VERSION:
        raise ValueError("Unsupported vault format version.")

    return {
        "initialized": True,
        "recovery_key_confirmed": bool(
            metadata.get("recovery_key_confirmed", False)
        ),
        "database_initialized": bool(
            metadata.get("database_initialized", False)
        ),
    }


def mark_database_initialized(
    metadata_path: Path | None = None,
) -> None:
    """Persist database setup completion after migrations succeed."""

    path = (
        Path(metadata_path)
        if metadata_path is not None
        else _default_metadata_path()
    )

    if not path.exists():
        raise FileNotFoundError("AegisVault has not been initialized.")

    with path.open("r", encoding="utf-8") as file:
        metadata = json.load(file)

    if metadata.get("format_version") != FORMAT_VERSION:
        raise ValueError("Unsupported vault format version.")

    if not metadata.get("recovery_key_confirmed", False):
        raise ValueError("Recovery key must be confirmed first.")

    updated_metadata = dict(metadata)
    updated_metadata["database_initialized"] = True

    _replace_metadata(updated_metadata, path)
