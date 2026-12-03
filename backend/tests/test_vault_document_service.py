
import hashlib

import pytest

from app.core.encryption import generate_master_key
from app.core.key_manager import KeyManager
from app.core.database_manager import DatabaseManager
from app.core.migration_runner import upgrade_database
from app.repositories.document_repository import DocumentRepository
from app.services.document_storage import DocumentStorage
from app.services.vault_document_service import DocumentVaultService


@pytest.fixture
def vault_components(tmp_path):
    key_manager = KeyManager(idle_timeout_seconds=120)
    key_manager.unlock(generate_master_key())

    database_manager = DatabaseManager(
        key_manager,
        database_path=tmp_path / "vault-test.db",
    )

    database_manager.open()
    upgrade_database(database_manager)

    storage = DocumentStorage(
        key_manager,
        tmp_path / "documents",
    )

    repository = DocumentRepository(database_manager)

    service = DocumentVaultService(
        storage=storage,
        repository=repository,
    )

    yield service, storage, repository

    database_manager.lock()


def test_save_and_retrieve_document(vault_components):
    service, _, _ = vault_components

    original = b"Confidential financial document."

    document = service.save_document(
        data=original,
        name="Bank Statement",
        original_filename="statement.pdf",
        mime_type="application/pdf",
        category="bank_statement",
    )

    retrieved = service.retrieve_document(document.id)

    assert retrieved == original
    assert document.name == "Bank Statement"
    assert document.wrapped_document_key is not None


def test_document_metadata_is_persisted(vault_components):
    service, _, repository = vault_components

    document = service.save_document(
        data=b"Important document",
        name="Insurance Policy",
        original_filename="insurance.pdf",
        category="insurance",
    )

    retrieved = repository.get_by_id(document.id)

    assert retrieved is not None
    assert retrieved.storage_key == document.storage_key
    assert retrieved.wrapped_document_key == document.wrapped_document_key
    assert retrieved.checksum_sha256 == hashlib.sha256(
        b"Important document"
    ).hexdigest()


def test_failed_metadata_persistence_cleans_encrypted_file(
    vault_components,
    monkeypatch,
):
    service, storage, repository = vault_components

    def fail_create(**kwargs):
        raise RuntimeError("Simulated database failure.")

    monkeypatch.setattr(repository, "create", fail_create)

    with pytest.raises(RuntimeError, match="Simulated database failure"):
        service.save_document(
            data=b"Document that must be cleaned up",
            name="Test Document",
            original_filename="test.pdf",
        )

    files = list(storage.storage_directory.glob("*.aegis"))

    assert files == []


def test_retrieval_rejects_missing_document(vault_components):
    service, _, _ = vault_components

    with pytest.raises(ValueError, match="Document not found"):
        service.retrieve_document("non-existent-id")


def test_retrieval_rejects_checksum_mismatch(vault_components):
    service, _, repository = vault_components

    document = service.save_document(
        data=b"Original content",
        name="Test Document",
        original_filename="test.pdf",
    )

    repository.update(
        document.id,
        checksum_sha256="0" * 64,
    )

    with pytest.raises(
        ValueError,
        match="checksum verification failed",
    ):
        service.retrieve_document(document.id)


def test_locked_vault_cannot_save_document(vault_components):
    service, storage, _ = vault_components

    storage.key_manager.lock()

    with pytest.raises(RuntimeError, match="Vault is locked"):
        service.save_document(
            data=b"Secret document",
            name="Locked Document",
            original_filename="locked.pdf",
        )


def test_locked_vault_cannot_retrieve_document(vault_components):
    service, storage, _ = vault_components

    document = service.save_document(
        data=b"Secret document",
        name="Test Document",
        original_filename="test.pdf",
    )

    storage.key_manager.lock()

    with pytest.raises(RuntimeError, match="Vault is locked"):
        service.retrieve_document(document.id)
