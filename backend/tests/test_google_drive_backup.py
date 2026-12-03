
from datetime import datetime, timezone

import pytest
from cryptography.exceptions import InvalidTag

from app.core.database_manager import DatabaseManager
from app.core.encryption import generate_master_key
from app.core.key_manager import KeyManager
from app.core.migration_runner import upgrade_database
from app.repositories.document_repository import DocumentRepository
from app.services import google_drive
from app.services.document_storage import DocumentStorage
from app.services.google_drive_backup import GoogleDriveBackupService
from app.services.vault_document_service import DocumentVaultService


@pytest.fixture
def backup_components(tmp_path):
    key_manager = KeyManager(idle_timeout_seconds=120)
    key_manager.unlock(generate_master_key())

    database_manager = DatabaseManager(
        key_manager,
        database_path=tmp_path / "backup-test.db",
    )

    database_manager.open()
    upgrade_database(database_manager)

    storage = DocumentStorage(
        key_manager,
        tmp_path / "documents",
    )

    repository = DocumentRepository(database_manager)

    vault_service = DocumentVaultService(
        storage=storage,
        repository=repository,
    )

    backup_service = GoogleDriveBackupService(
        storage=storage,
        repository=repository,
    )

    yield vault_service, backup_service, storage, repository

    database_manager.lock()


def test_backup_uploads_only_encrypted_data(
    backup_components,
    monkeypatch,
):
    vault, backup, storage, repository = backup_components

    original = b"Confidential financial document."
    uploaded = {}

    document = vault.save_document(
        data=original,
        name="Bank Statement",
        original_filename="statement.pdf",
    )

    def fake_upload(encrypted_data, service=None):
        uploaded["data"] = encrypted_data
        return "mock-drive-file-id"

    monkeypatch.setattr(
        google_drive,
        "upload_encrypted_document",
        fake_upload,
    )

    file_id = backup.backup_document(document.id)

    assert file_id == "mock-drive-file-id"
    assert uploaded["data"].startswith(b"AEGISDOC1")
    assert original not in uploaded["data"]

    updated = repository.get_by_id(document.id)

    assert updated.cloud_backup_file_id == file_id
    assert updated.cloud_backup_provider == "google_drive"
    assert updated.cloud_backup_at is not None


def test_restore_downloads_and_verifies_document(
    backup_components,
    monkeypatch,
):
    vault, backup, storage, repository = backup_components

    original = b"Document to restore."

    document = vault.save_document(
        data=original,
        name="Insurance Policy",
        original_filename="policy.pdf",
    )

    encrypted_data = storage.read_encrypted(document.storage_key)

    repository.update(
        document.id,
        cloud_backup_file_id="mock-drive-file-id",
        cloud_backup_provider="google_drive",
        cloud_backup_at=datetime.now(timezone.utc),
    )

    storage.delete(document.storage_key)

    def fake_download(file_id, service=None):
        assert file_id == "mock-drive-file-id"
        return encrypted_data

    monkeypatch.setattr(
        google_drive,
        "download_encrypted_document",
        fake_download,
    )

    backup.restore_document(document.id)

    assert vault.retrieve_document(document.id) == original


def test_corrupt_backup_does_not_replace_local_document(
    backup_components,
    monkeypatch,
):
    vault, backup, storage, repository = backup_components

    original = b"Original local document."

    document = vault.save_document(
        data=original,
        name="Test Document",
        original_filename="test.pdf",
    )

    original_encrypted = storage.read_encrypted(
        document.storage_key
    )

    repository.update(
        document.id,
        cloud_backup_file_id="mock-drive-file-id",
        cloud_backup_provider="google_drive",
        cloud_backup_at=datetime.now(timezone.utc),
    )

    corrupted = bytearray(original_encrypted)
    corrupted[-1] ^= 1

    monkeypatch.setattr(
        google_drive,
        "download_encrypted_document",
        lambda file_id, service=None: bytes(corrupted),
    )

    with pytest.raises(InvalidTag):
        backup.restore_document(document.id)

    assert (
        storage.read_encrypted(document.storage_key)
        == original_encrypted
    )
    assert vault.retrieve_document(document.id) == original


def test_backup_rejects_locked_vault(backup_components):
    vault, backup, storage, _ = backup_components

    document = vault.save_document(
        data=b"Secret document",
        name="Locked Test",
        original_filename="locked.pdf",
    )

    storage.key_manager.lock()

    with pytest.raises(RuntimeError, match="Vault is locked"):
        backup.backup_document(document.id)


def test_backup_rejects_missing_document(backup_components):
    _, backup, _, _ = backup_components

    with pytest.raises(ValueError, match="Document not found"):
        backup.backup_document("missing-document-id")


def test_restore_rejects_missing_backup_metadata(
    backup_components,
):
    vault, backup, _, _ = backup_components

    document = vault.save_document(
        data=b"Document without backup",
        name="No Backup",
        original_filename="no-backup.pdf",
    )

    with pytest.raises(ValueError, match="no Google Drive backup"):
        backup.restore_document(document.id)
