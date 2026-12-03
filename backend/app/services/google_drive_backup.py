
from datetime import datetime, timezone

from app.services import google_drive


class GoogleDriveBackupService:
    """Manage encrypted document backups using Google Drive."""

    def __init__(self, storage, repository, drive_service=None):
        self.storage = storage
        self.repository = repository
        self.drive_service = drive_service

    def backup_document(self, document_id: str) -> str:
        """Upload an encrypted local document to Google Drive."""

        if not self.storage.key_manager.is_unlocked:
            raise RuntimeError("Vault is locked.")

        document = self.repository.get_by_id(document_id)

        if document is None:
            raise ValueError("Document not found.")

        encrypted_data = self.storage.read_encrypted(
            document.storage_key
        )

        file_id = google_drive.upload_encrypted_document(
            encrypted_data,
            service=self.drive_service,
        )

        self.repository.update(
            document_id,
            cloud_backup_file_id=file_id,
            cloud_backup_provider="google_drive",
            cloud_backup_at=datetime.now(timezone.utc),
        )

        return file_id

    def restore_document(self, document_id: str) -> None:
        """Download, verify and restore an encrypted document."""

        if not self.storage.key_manager.is_unlocked:
            raise RuntimeError("Vault is locked.")

        document = self.repository.get_by_id(document_id)

        if document is None:
            raise ValueError("Document not found.")

        if document.cloud_backup_provider != "google_drive":
            raise ValueError("Document has no Google Drive backup.")

        if not document.cloud_backup_file_id:
            raise ValueError("Google Drive backup file ID is missing.")

        if document.wrapped_document_key is None:
            raise ValueError("Document has no wrapped encryption key.")

        if not document.checksum_sha256:
            raise ValueError("Document checksum is missing.")

        encrypted_data = google_drive.download_encrypted_document(
            document.cloud_backup_file_id,
            service=self.drive_service,
        )

        self.storage.restore_encrypted(
            storage_key=document.storage_key,
            encrypted_data=encrypted_data,
            wrapped_document_key=document.wrapped_document_key,
            expected_checksum=document.checksum_sha256,
        )
