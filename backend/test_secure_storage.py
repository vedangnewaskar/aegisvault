
import pytest

from app.core import secure_storage
from app.core.secure_storage import (
    SecureStorageError,
    store_secret,
    retrieve_secret,
    delete_secret,
)


class FakeSecureBackend:
    __module__ = "keyring.backends.SecretService"

    priority = 1

    def __init__(self):
        self.secrets = {}

    def set_password(self, service, username, secret):
        self.secrets[(service, username)] = secret

    def get_password(self, service, username):
        return self.secrets.get((service, username))

    def delete_password(self, service, username):
        if (service, username) not in self.secrets:
            raise secure_storage.keyring.errors.PasswordDeleteError

        del self.secrets[(service, username)]


def test_store_and_retrieve_secret(monkeypatch):
    backend = FakeSecureBackend()

    monkeypatch.setattr(
        secure_storage,
        "_get_secure_backend",
        lambda: backend,
    )

    store_secret("AegisVault", "test_user", "secret123")

    assert retrieve_secret("AegisVault", "test_user") == "secret123"


def test_delete_secret(monkeypatch):
    backend = FakeSecureBackend()

    monkeypatch.setattr(
        secure_storage,
        "_get_secure_backend",
        lambda: backend,
    )

    store_secret("AegisVault", "test_user", "secret123")
    delete_secret("AegisVault", "test_user")

    assert retrieve_secret("AegisVault", "test_user") is None


def test_missing_secret_can_be_deleted_safely(monkeypatch):
    backend = FakeSecureBackend()

    monkeypatch.setattr(
        secure_storage,
        "_get_secure_backend",
        lambda: backend,
    )

    delete_secret("AegisVault", "missing_user")


def test_unsupported_backend_is_rejected(monkeypatch):
    class UnsupportedBackend:
        __module__ = "some.file.backend"
        priority = 1

    monkeypatch.setattr(
        secure_storage.keyring,
        "get_keyring",
        lambda: UnsupportedBackend(),
    )

    with pytest.raises(SecureStorageError):
        secure_storage._get_secure_backend()


def test_empty_secret_is_rejected():
    with pytest.raises(ValueError):
        store_secret("AegisVault", "test_user", "")


def test_empty_service_is_rejected():
    with pytest.raises(ValueError):
        retrieve_secret("", "test_user")
