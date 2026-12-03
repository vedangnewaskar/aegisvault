
import hashlib
import hmac

from datetime import date

from app.repositories.document_repository import DocumentRepository
from app.services.document_storage import DocumentStorage


class DocumentVaultService:
    """Coordinate encrypted document storage and SQLCipher metadata."""

    def __init__(
        self,
        storage: DocumentStorage,
        repository: DocumentRepository,
    ):
        self.storage = storage
        self.repository = repository

    def save_document(
        self,
        data: bytes,
        name: str,
        original_filename: str,
        mime_type: str | None = None,
        category: str | None = None,
        expiry_date: date | None = None,
    ):
        """Encrypt a document, store it, and persist its metadata."""

        stored = self.storage.store(data)

        try:
            document = self.repository.create(
                name=name,
                original_filename=original_filename,
                storage_key=stored.storage_key,
                wrapped_document_key=stored.wrapped_document_key,
                file_size_bytes=stored.file_size_bytes,
                mime_type=mime_type,
                category=category,
                encryption_format="AEGISDOC1",
                checksum_sha256=stored.checksum_sha256,
                expiry_date=expiry_date,
            )

            return document

        except Exception:
            # Best-effort cleanup if metadata persistence fails.
            try:
                self.storage.delete(stored.storage_key)
            except Exception:
                pass

            raise

    def retrieve_document(self, document_id: str) -> bytes:
        """Retrieve, decrypt, and verify a stored document."""

        if not self.storage.key_manager.is_unlocked:
            raise RuntimeError("Vault is locked.")

        document = self.repository.get_by_id(document_id)

        if document is None:
            raise ValueError("Document not found.")

        if document.wrapped_document_key is None:
            raise ValueError(
                "Document has no wrapped encryption key."
            )

        data = self.storage.retrieve(
            document.storage_key,
            document.wrapped_document_key,
        )

        if document.checksum_sha256 is not None:
            actual_checksum = hashlib.sha256(data).hexdigest()

            if not hmac.compare_digest(
                actual_checksum,
                document.checksum_sha256,
            ):
                raise ValueError("Document checksum verification failed.")

        return data
