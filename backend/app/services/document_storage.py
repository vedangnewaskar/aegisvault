
import hashlib
import os
import re
import tempfile
import hmac
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from platformdirs import user_data_dir

from app.core.key_manager import KeyManager
from app.services.document_encryption import (
    encrypt_document,
    decrypt_document,
)
from app.services.document_key_manager import DocumentKeyManager


STORAGE_EXTENSION = ".aegis"


@dataclass(frozen=True)
class StoredDocument:
    """Metadata returned after securely storing a document."""

    storage_key: str
    wrapped_document_key: bytes
    file_size_bytes: int
    checksum_sha256: str


class DocumentStorage:
    """Store encrypted documents in local application storage."""

    def __init__(
        self,
        key_manager: KeyManager,
        storage_directory: Path | str | None = None,
    ):
        self.key_manager = key_manager
        self.document_key_manager = DocumentKeyManager(key_manager)

        self.storage_directory = (
            Path(storage_directory)
            if storage_directory is not None
            else (
                Path(user_data_dir("AegisVault", appauthor=False))
                / "documents"
                / "objects"
            )
        )

    def _ensure_storage_directory(self) -> None:
        self.storage_directory.mkdir(
            parents=True,
            exist_ok=True,
        )

        if os.name != "nt":
            os.chmod(self.storage_directory, 0o700)

    @staticmethod
    def _validate_storage_key(storage_key: str) -> str:
        if (
            not isinstance(storage_key, str)
            or not re.fullmatch(r"[a-f0-9]{32}", storage_key)
        ):
            raise ValueError("Invalid document storage key.")

        return storage_key

    def _document_path(self, storage_key: str) -> Path:
        storage_key = self._validate_storage_key(storage_key)

        return (
            self.storage_directory
            / f"{storage_key}{STORAGE_EXTENSION}"
        )

    def store(self, data: bytes) -> StoredDocument:
        """Encrypt and atomically store a document."""

        if not self.key_manager.is_unlocked:
            raise RuntimeError("Vault is locked.")

        if not isinstance(data, bytes) or not data:
            raise ValueError("Document data must be non-empty bytes.")

        document_key = self.document_key_manager.generate_document_key()

        encrypted_data = encrypt_document(
            data,
            document_key,
        )

        wrapped_document_key = (
            self.document_key_manager.wrap_document_key(document_key)
        )

        storage_key = uuid4().hex

        self._ensure_storage_directory()

        destination = self._document_path(storage_key)

        file_descriptor, temporary_name = tempfile.mkstemp(
            prefix=".document-",
            suffix=".tmp",
            dir=self.storage_directory,
        )

        try:
            if os.name != "nt":
                os.fchmod(file_descriptor, 0o600)

            with os.fdopen(file_descriptor, "wb") as file:
                file.write(encrypted_data)
                file.flush()
                os.fsync(file.fileno())

            os.replace(temporary_name, destination)

        except Exception:
            try:
                os.close(file_descriptor)
            except OSError:
                pass

            if os.path.exists(temporary_name):
                os.unlink(temporary_name)

            raise

        return StoredDocument(
            storage_key=storage_key,
            wrapped_document_key=wrapped_document_key,
            file_size_bytes=len(data),
            checksum_sha256=hashlib.sha256(data).hexdigest(),
        )

    def retrieve(
        self,
        storage_key: str,
        wrapped_document_key: bytes,
    ) -> bytes:
        """Retrieve and decrypt a locally stored document."""

        if not self.key_manager.is_unlocked:
            raise RuntimeError("Vault is locked.")

        path = self._document_path(storage_key)

        if not path.is_file():
            raise FileNotFoundError("Stored document was not found.")

        encrypted_data = path.read_bytes()

        document_key = self.document_key_manager.unwrap_document_key(
            wrapped_document_key
        )

        return decrypt_document(
            encrypted_data,
            document_key,
        )

    
    def read_encrypted(self, storage_key: str) -> bytes:
        """Read the encrypted document without decrypting it."""

        if not self.key_manager.is_unlocked:
            raise RuntimeError("Vault is locked.")

        path = self._document_path(storage_key)

        if not path.is_file():
            raise FileNotFoundError("Stored document was not found.")

        encrypted_data = path.read_bytes()

        if (
            len(encrypted_data) < 37
            or not encrypted_data.startswith(b"AEGISDOC1")
        ):
            raise ValueError("Invalid encrypted document format.")

        return encrypted_data

    def restore_encrypted(
        self,
        storage_key: str,
        encrypted_data: bytes,
        wrapped_document_key: bytes,
        expected_checksum: str,
    ) -> None:
        """Verify and atomically restore an encrypted document."""

        if not self.key_manager.is_unlocked:
            raise RuntimeError("Vault is locked.")

        if (
            not isinstance(encrypted_data, bytes)
            or len(encrypted_data) < 37
            or not encrypted_data.startswith(b"AEGISDOC1")
        ):
            raise ValueError("Invalid encrypted document format.")

        if (
            not isinstance(expected_checksum, str)
            or not re.fullmatch(r"[a-fA-F0-9]{64}", expected_checksum)
        ):
            raise ValueError("Invalid expected document checksum.")

        document_key = self.document_key_manager.unwrap_document_key(
            wrapped_document_key
        )

        plaintext = decrypt_document(
            encrypted_data,
            document_key,
        )

        actual_checksum = hashlib.sha256(plaintext).hexdigest()

        if not hmac.compare_digest(
            actual_checksum,
            expected_checksum.lower(),
        ):
            raise ValueError("Document checksum verification failed.")

        self._ensure_storage_directory()

        destination = self._document_path(storage_key)

        file_descriptor, temporary_name = tempfile.mkstemp(
            prefix=".restore-",
            suffix=".tmp",
            dir=self.storage_directory,
        )

        try:
            if os.name != "nt":
                os.fchmod(file_descriptor, 0o600)

            with os.fdopen(file_descriptor, "wb") as file:
                file.write(encrypted_data)
                file.flush()
                os.fsync(file.fileno())

            os.replace(temporary_name, destination)

        except Exception:
            try:
                os.close(file_descriptor)
            except OSError:
                pass

            if os.path.exists(temporary_name):
                os.unlink(temporary_name)

            raise




    def delete(self, storage_key: str) -> None:
        """Remove a document from local storage."""

        if not self.key_manager.is_unlocked:
            raise RuntimeError("Vault is locked.")

        path = self._document_path(storage_key)
        path.unlink(missing_ok=True)
