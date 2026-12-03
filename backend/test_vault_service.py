
import base64
import json

import pytest

from app.core.encryption import unwrap_master_key
from app.core.recovery import unwrap_master_key_with_recovery_key
from app.services.vault_service import initialize_vault
from app.services.vault_service import change_vault_password
from app.services.vault_service import lock_vault
from app.services.vault_service import confirm_recovery_key

from app.services.vault_service import (
    unlock_vault,
    unlock_vault_with_recovery_key,
)

def decode_wrapper(wrapper):
    return {
        key: base64.b64decode(value)
        for key, value in wrapper.items()
    }


def test_vault_initialization(tmp_path):
    metadata_path = tmp_path / "vault.json"

    recovery_key = initialize_vault(
        "test-password-123",
        metadata_path,
    )

    assert len(recovery_key) == 52
    assert metadata_path.exists()


def test_vault_metadata_does_not_contain_plaintext_keys(tmp_path):
    metadata_path = tmp_path / "vault.json"

    recovery_key = initialize_vault(
        "test-password-123",
        metadata_path,
    )

    contents = metadata_path.read_text()

    assert recovery_key not in contents
    assert "test-password-123" not in contents


def test_both_wrappers_protect_same_master_key(tmp_path):
    metadata_path = tmp_path / "vault.json"

    recovery_key = initialize_vault(
        "test-password-123",
        metadata_path,
    )

    metadata = json.loads(metadata_path.read_text())

    password_wrapper = decode_wrapper(
        metadata["password_wrapper"]
    )

    recovery_wrapper = decode_wrapper(
        {
            key: value
            for key, value in metadata["recovery_wrapper"].items()
            if key != "kdf"
        }
    )

    password_master_key = unwrap_master_key(
        password_wrapper,
        "test-password-123",
    )

    recovery_master_key = unwrap_master_key_with_recovery_key(
        recovery_wrapper,
        recovery_key,
    )

    assert password_master_key == recovery_master_key


def test_existing_vault_cannot_be_overwritten(tmp_path):
    metadata_path = tmp_path / "vault.json"

    initialize_vault("test-password-123", metadata_path)

    with pytest.raises(FileExistsError):
        initialize_vault("another-password-456", metadata_path)


def test_empty_password_is_rejected(tmp_path):
    with pytest.raises(ValueError):
        initialize_vault("", tmp_path / "vault.json")


from app.core.key_manager import KeyManager
from app.services.vault_service import unlock_vault


def test_vault_unlock_with_correct_password(tmp_path):
    metadata_path = tmp_path / "vault.json"

    initialize_vault("test-password-123", metadata_path)

    manager = KeyManager()

    unlock_vault(
        "test-password-123",
        manager,
        metadata_path,
    )

    assert manager.is_unlocked is True


def test_vault_rejects_wrong_password(tmp_path):
    metadata_path = tmp_path / "vault.json"

    initialize_vault("test-password-123", metadata_path)

    manager = KeyManager()

    with pytest.raises(ValueError, match="Incorrect vault password"):
        unlock_vault(
            "wrong-password",
            manager,
            metadata_path,
        )

    assert manager.is_unlocked is False


def test_unlock_fails_if_vault_does_not_exist(tmp_path):
    manager = KeyManager()

    with pytest.raises(FileNotFoundError):
        unlock_vault(
            "test-password-123",
            manager,
            tmp_path / "missing.json",
        )


from app.services.vault_service import unlock_vault_with_recovery_key


def test_recovery_key_unlocks_vault(tmp_path):
    metadata_path = tmp_path / "vault.json"

    recovery_key = initialize_vault(
        "test-password-123",
        metadata_path,
    )

    manager = KeyManager()

    unlock_vault_with_recovery_key(
        recovery_key,
        manager,
        metadata_path,
    )

    assert manager.is_unlocked is True


def test_wrong_recovery_key_is_rejected(tmp_path):
    metadata_path = tmp_path / "vault.json"

    initialize_vault("test-password-123", metadata_path)

    manager = KeyManager()

    with pytest.raises(ValueError, match="Invalid recovery key"):
        unlock_vault_with_recovery_key(
            "INVALID-RECOVERY-KEY",
            manager,
            metadata_path,
        )

    assert manager.is_unlocked is False



def test_password_change_accepts_new_password(tmp_path):
    metadata_path = tmp_path / "vault.json"

    initialize_vault("old-password-123", metadata_path)

    change_vault_password(
        "old-password-123",
        "new-password-456",
        metadata_path,
    )

    manager = KeyManager()

    unlock_vault(
        "new-password-456",
        manager,
        metadata_path,
    )

    assert manager.is_unlocked is True


def test_old_password_stops_working(tmp_path):
    metadata_path = tmp_path / "vault.json"

    initialize_vault("old-password-123", metadata_path)

    change_vault_password(
        "old-password-123",
        "new-password-456",
        metadata_path,
    )

    manager = KeyManager()

    with pytest.raises(ValueError, match="Incorrect vault password"):
        unlock_vault(
            "old-password-123",
            manager,
            metadata_path,
        )

    assert manager.is_unlocked is False


def test_recovery_key_survives_password_change(tmp_path):
    metadata_path = tmp_path / "vault.json"

    recovery_key = initialize_vault(
        "old-password-123",
        metadata_path,
    )

    change_vault_password(
        "old-password-123",
        "new-password-456",
        metadata_path,
    )

    manager = KeyManager()

    unlock_vault_with_recovery_key(
        recovery_key,
        manager,
        metadata_path,
    )

    assert manager.is_unlocked is True


def test_wrong_current_password_does_not_change_vault(tmp_path):
    metadata_path = tmp_path / "vault.json"

    initialize_vault("old-password-123", metadata_path)

    original_metadata = metadata_path.read_bytes()

    with pytest.raises(ValueError, match="Incorrect current password"):
        change_vault_password(
            "wrong-password",
            "new-password-456",
            metadata_path,
        )

    assert metadata_path.read_bytes() == original_metadata


def test_lock_vault_clears_active_key(tmp_path):
    metadata_path = tmp_path / "vault.json"

    initialize_vault("test-password-123", metadata_path)

    manager = KeyManager()

    unlock_vault(
        "test-password-123",
        manager,
        metadata_path,
    )

    assert manager.is_unlocked is True

    lock_vault(manager)

    assert manager.is_unlocked is False


def test_locked_vault_cannot_derive_subkeys(tmp_path):
    metadata_path = tmp_path / "vault.json"

    initialize_vault("test-password-123", metadata_path)

    manager = KeyManager()

    unlock_vault(
        "test-password-123",
        manager,
        metadata_path,
    )

    lock_vault(manager)

    with pytest.raises(RuntimeError, match="Vault is locked"):
        manager.derive_subkey("database")


def test_lock_does_not_delete_vault_metadata(tmp_path):
    metadata_path = tmp_path / "vault.json"

    initialize_vault("test-password-123", metadata_path)

    manager = KeyManager()
    unlock_vault("test-password-123", manager, metadata_path)

    lock_vault(manager)

    assert metadata_path.exists()


def test_recovery_key_confirmation_succeeds(tmp_path):
    metadata_path = tmp_path / "vault.json"

    recovery_key = initialize_vault(
        "test-password-123",
        metadata_path,
    )

    result = confirm_recovery_key(
        recovery_key,
        recovery_key,
        metadata_path,
    )

    assert result is True

    with metadata_path.open("r", encoding="utf-8") as file:
        metadata = json.load(file)

    assert metadata["recovery_key_confirmed"] is True


def test_recovery_key_confirmation_rejects_mismatch(tmp_path):
    metadata_path = tmp_path / "vault.json"

    recovery_key = initialize_vault(
        "test-password-123",
        metadata_path,
    )

    result = confirm_recovery_key(
        recovery_key,
        "WRONG-RECOVERY-KEY",
        metadata_path,
    )

    assert result is False

    with metadata_path.open("r", encoding="utf-8") as file:
        metadata = json.load(file)

    assert metadata["recovery_key_confirmed"] is False


def test_recovery_key_confirmation_rejects_invalid_matching_key(tmp_path):
    metadata_path = tmp_path / "vault.json"

    initialize_vault("test-password-123", metadata_path)

    result = confirm_recovery_key(
        "INVALID-KEY",
        "INVALID-KEY",
        metadata_path,
    )

    assert result is False



def test_complete_vault_lifecycle(tmp_path):
    metadata_path = tmp_path / "vault.json"
    manager = KeyManager()

    # 1. Initialize the vault.
    recovery_key = initialize_vault(
        "old-password-123",
        metadata_path,
    )

    assert metadata_path.exists()

    # 2. Unlock using the original password.
    unlock_vault(
        "old-password-123",
        manager,
        metadata_path,
    )

    assert manager.is_unlocked is True

    # 3. Derive a database subkey.
    original_subkey = manager.derive_subkey("database")

    assert len(original_subkey) == 32

    # 4. Lock the vault.
    lock_vault(manager)

    assert manager.is_unlocked is False

    # 5. Verify that a locked vault cannot derive keys.
    with pytest.raises(RuntimeError, match="Vault is locked"):
        manager.derive_subkey("database")

    # 6. Unlock using the recovery key.
    unlock_vault_with_recovery_key(
        recovery_key,
        manager,
        metadata_path,
    )

    assert manager.is_unlocked is True

    # The recovery key must unlock the same master key.
    recovered_subkey = manager.derive_subkey("database")

    assert recovered_subkey == original_subkey

    lock_vault(manager)

    # 7. Change the vault password.
    change_vault_password(
        "old-password-123",
        "new-password-456",
        metadata_path,
    )

    # 8. Verify the new password works.
    unlock_vault(
        "new-password-456",
        manager,
        metadata_path,
    )

    assert manager.is_unlocked is True

    lock_vault(manager)

    # 9. Verify the old password no longer works.
    with pytest.raises(ValueError, match="Incorrect vault password"):
        unlock_vault(
            "old-password-123",
            manager,
            metadata_path,
        )

    assert manager.is_unlocked is False
