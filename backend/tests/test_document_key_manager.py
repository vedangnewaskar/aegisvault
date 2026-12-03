
import pytest
from cryptography.exceptions import InvalidTag

from app.core.key_manager import KeyManager
from app.services.document_key_manager import DocumentKeyManager


def create_manager():
    key_manager = KeyManager()
    key_manager.unlock(b"A" * 32)
    return key_manager, DocumentKeyManager(key_manager)


def test_generate_document_key():
    key_manager, manager = create_manager()

    try:
        first = manager.generate_document_key()
        second = manager.generate_document_key()

        assert len(first) == 32
        assert len(second) == 32
        assert first != second
    finally:
        key_manager.lock()


def test_wrap_and_unwrap_document_key():
    key_manager, manager = create_manager()

    try:
        document_key = manager.generate_document_key()

        wrapped = manager.wrap_document_key(document_key)
        unwrapped = manager.unwrap_document_key(wrapped)

        assert wrapped != document_key
        assert unwrapped == document_key
    finally:
        key_manager.lock()


def test_wrapped_key_is_randomized():
    key_manager, manager = create_manager()

    try:
        document_key = manager.generate_document_key()

        first = manager.wrap_document_key(document_key)
        second = manager.wrap_document_key(document_key)

        assert first != second
        assert manager.unwrap_document_key(first) == document_key
        assert manager.unwrap_document_key(second) == document_key
    finally:
        key_manager.lock()


def test_tampered_wrapped_key_is_rejected():
    key_manager, manager = create_manager()

    try:
        document_key = manager.generate_document_key()
        wrapped = manager.wrap_document_key(document_key)

        tampered = bytearray(wrapped)
        tampered[-1] ^= 1

        with pytest.raises(InvalidTag):
            manager.unwrap_document_key(bytes(tampered))
    finally:
        key_manager.lock()


def test_invalid_wrapped_key_format_is_rejected():
    key_manager, manager = create_manager()

    try:
        with pytest.raises(ValueError, match="Invalid wrapped document key"):
            manager.unwrap_document_key(b"invalid")
    finally:
        key_manager.lock()


def test_locked_vault_cannot_generate_document_key():
    key_manager, manager = create_manager()
    key_manager.lock()

    with pytest.raises(RuntimeError, match="Vault is locked"):
        manager.generate_document_key()


def test_locked_vault_cannot_wrap_document_key():
    key_manager, manager = create_manager()
    key_manager.lock()

    with pytest.raises(RuntimeError, match="Vault is locked"):
        manager.wrap_document_key(b"A" * 32)


def test_locked_vault_cannot_unwrap_document_key():
    key_manager, manager = create_manager()
    wrapped = manager.wrap_document_key(b"B" * 32)
    key_manager.lock()

    with pytest.raises(RuntimeError, match="Vault is locked"):
        manager.unwrap_document_key(wrapped)


def test_different_vault_keys_cannot_unwrap_document_key():
    first_key_manager, first_manager = create_manager()

    try:
        document_key = first_manager.generate_document_key()
        wrapped = first_manager.wrap_document_key(document_key)
    finally:
        first_key_manager.lock()

    second_key_manager = KeyManager()
    second_key_manager.unlock(b"C" * 32)
    second_manager = DocumentKeyManager(second_key_manager)

    try:
        with pytest.raises(InvalidTag):
            second_manager.unwrap_document_key(wrapped)
    finally:
        second_key_manager.lock()


def test_document_key_must_be_32_bytes():
    key_manager, manager = create_manager()

    try:
        with pytest.raises(ValueError, match="32 bytes"):
            manager.wrap_document_key(b"short")
    finally:
        key_manager.lock()
