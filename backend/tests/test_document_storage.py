
import pytest

from cryptography.exceptions import InvalidTag

from app.core.key_manager import KeyManager
from app.services.document_storage import DocumentStorage


def create_storage(tmp_path):
    key_manager = KeyManager()
    key_manager.unlock(b"A" * 32)

    storage = DocumentStorage(
        key_manager,
        tmp_path / "documents",
    )

    return key_manager, storage


def test_store_and_retrieve_document(tmp_path):
    key_manager, storage = create_storage(tmp_path)

    try:
        original = b"Confidential AegisVault document."

        stored = storage.store(original)

        retrieved = storage.retrieve(
            stored.storage_key,
            stored.wrapped_document_key,
        )

        assert retrieved == original
        assert stored.file_size_bytes == len(original)
    finally:
        key_manager.lock()


def test_document_is_not_stored_as_plaintext(tmp_path):
    key_manager, storage = create_storage(tmp_path)

    try:
        original = b"This document must remain encrypted."

        stored = storage.store(original)

        path = storage._document_path(stored.storage_key)
        encrypted_data = path.read_bytes()

        assert original not in encrypted_data
        assert encrypted_data != original
    finally:
        key_manager.lock()


def test_each_document_has_unique_storage_key(tmp_path):
    key_manager, storage = create_storage(tmp_path)

    try:
        first = storage.store(b"Document one")
        second = storage.store(b"Document two")

        assert first.storage_key != second.storage_key
        assert first.wrapped_document_key != second.wrapped_document_key
    finally:
        key_manager.lock()


def test_tampered_document_is_rejected(tmp_path):
    key_manager, storage = create_storage(tmp_path)

    try:
        stored = storage.store(b"Protected document")

        path = storage._document_path(stored.storage_key)
        encrypted_data = bytearray(path.read_bytes())

        encrypted_data[-1] ^= 1
        path.write_bytes(encrypted_data)

        with pytest.raises(InvalidTag):
            storage.retrieve(
                stored.storage_key,
                stored.wrapped_document_key,
            )
    finally:
        key_manager.lock()


def test_locked_vault_cannot_store_document(tmp_path):
    key_manager, storage = create_storage(tmp_path)
    key_manager.lock()

    with pytest.raises(RuntimeError, match="Vault is locked"):
        storage.store(b"Secret document")


def test_locked_vault_cannot_retrieve_document(tmp_path):
    key_manager, storage = create_storage(tmp_path)

    stored = storage.store(b"Secret document")
    key_manager.lock()

    with pytest.raises(RuntimeError, match="Vault is locked"):
        storage.retrieve(
            stored.storage_key,
            stored.wrapped_document_key,
        )


def test_invalid_storage_key_is_rejected(tmp_path):
    key_manager, storage = create_storage(tmp_path)

    try:
        with pytest.raises(ValueError, match="Invalid document storage key"):
            storage.retrieve(
                "../secret.txt",
                b"invalid",
            )
    finally:
        key_manager.lock()


def test_empty_document_is_rejected(tmp_path):
    key_manager, storage = create_storage(tmp_path)

    try:
        with pytest.raises(ValueError, match="non-empty bytes"):
            storage.store(b"")
    finally:
        key_manager.lock()


def test_delete_document(tmp_path):
    key_manager, storage = create_storage(tmp_path)

    try:
        stored = storage.store(b"Document to delete")

        path = storage._document_path(stored.storage_key)
        assert path.exists()

        storage.delete(stored.storage_key)

        assert not path.exists()
    finally:
        key_manager.lock()


def test_checksum_is_generated(tmp_path):
    import hashlib

    key_manager, storage = create_storage(tmp_path)

    try:
        original = b"Checksum verification"

        stored = storage.store(original)

        assert stored.checksum_sha256 == hashlib.sha256(
            original
        ).hexdigest()
    finally:
        key_manager.lock()
