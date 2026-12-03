
import re
from datetime import datetime
from uuid import uuid4

from sqlalchemy import select

from app.models import Document


class DocumentRepository:
    VALID_STATUSES = {"active", "archived", "deleted"}

    VALID_CLASSIFICATION_STATUSES = {
        "pending_review",
        "confirmed",
        "rejected",
    }

    VALID_CLASSIFICATION_SOURCES = {
        "rule_based",
        "ocr",
        "manual",
    }

    VALID_CLOUD_BACKUP_PROVIDERS = {
        "google_drive",
    }

    def __init__(self, database_manager):
        self.database_manager = database_manager

    @staticmethod
    def _validate_text(value, field, maximum, allow_empty=False):
        if not isinstance(value, str):
            raise ValueError(f"{field} must be a string.")

        value = value.strip()

        if not value and not allow_empty:
            raise ValueError(f"{field} cannot be empty.")

        if len(value) > maximum:
            raise ValueError(f"{field} cannot exceed {maximum} characters.")

        return value

    @staticmethod
    def _validate_checksum(value):
        if value is None:
            return None

        if not isinstance(value, str) or not re.fullmatch(
            r"[a-fA-F0-9]{64}", value
        ):
            raise ValueError(
                "Checksum must be a 64-character SHA-256 hex digest."
            )

        return value.lower()

    @staticmethod
    def _validate_wrapped_document_key(value):
        if value is None:
            return None

        if not isinstance(value, bytes) or len(value) < 37:
            raise ValueError("Invalid wrapped document key.")

        return value

    @staticmethod
    def _validate_confidence(value):
        if value is None:
            return None

        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not 0 <= value <= 1
        ):
            raise ValueError(
                "Classification confidence must be between 0 and 1."
            )

        return round(value, 3)

    @staticmethod
    def _validate_classification_status(value):
        if (
            not isinstance(value, str)
            or value not in DocumentRepository.VALID_CLASSIFICATION_STATUSES
        ):
            raise ValueError("Invalid classification status.")

        return value

    @staticmethod
    def _validate_classification_source(value):
        if value is None:
            return None

        if (
            not isinstance(value, str)
            or value not in DocumentRepository.VALID_CLASSIFICATION_SOURCES
        ):
            raise ValueError("Invalid classification source.")

        return value

    @staticmethod
    def _validate_cloud_backup_file_id(value):
        if value is None:
            return None

        return DocumentRepository._validate_text(
            value, "Cloud backup file ID", 255
        )

    @staticmethod
    def _validate_cloud_backup_provider(value):
        if value is None:
            return None

        if (
            not isinstance(value, str)
            or value not in DocumentRepository.VALID_CLOUD_BACKUP_PROVIDERS
        ):
            raise ValueError("Invalid cloud backup provider.")

        return value

    @staticmethod
    def _validate_cloud_backup_at(value):
        if value is None:
            return None

        if not isinstance(value, datetime):
            raise ValueError("Cloud backup timestamp must be a datetime.")

        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(
                "Cloud backup timestamp must be timezone-aware."
            )

        return value

    def create(
        self,
        name,
        original_filename,
        storage_key,
        file_size_bytes,
        wrapped_document_key=None,
        mime_type=None,
        category=None,
        encryption_format="AEGISDOC1",
        checksum_sha256=None,
        expiry_date=None,
        suggested_category=None,
        classification_confidence=None,
        classification_status="pending_review",
        classification_source=None,
    ):
        name = self._validate_text(name, "Name", 255)
        original_filename = self._validate_text(
            original_filename, "Original filename", 255
        )
        storage_key = self._validate_text(storage_key, "Storage key", 500)
        encryption_format = self._validate_text(
            encryption_format, "Encryption format", 30
        )

        if (
            not isinstance(file_size_bytes, int)
            or isinstance(file_size_bytes, bool)
            or file_size_bytes <= 0
        ):
            raise ValueError("File size must be a positive integer.")

        wrapped_document_key = self._validate_wrapped_document_key(
            wrapped_document_key
        )

        if mime_type is not None:
            mime_type = self._validate_text(mime_type, "MIME type", 100)

        if category is not None:
            category = self._validate_text(category, "Category", 100)

        if suggested_category is not None:
            suggested_category = self._validate_text(
                suggested_category, "Suggested category", 100
            )

        classification_confidence = self._validate_confidence(
            classification_confidence
        )

        classification_status = self._validate_classification_status(
            classification_status
        )

        classification_source = self._validate_classification_source(
            classification_source
        )

        checksum_sha256 = self._validate_checksum(checksum_sha256)

        with self.database_manager.session() as session:
            existing = session.scalar(
                select(Document).where(Document.storage_key == storage_key)
            )

            if existing is not None:
                raise ValueError("Storage key already exists.")

            document = Document(
                id=str(uuid4()),
                name=name,
                original_filename=original_filename,
                storage_key=storage_key,
                wrapped_document_key=wrapped_document_key,
                file_size_bytes=file_size_bytes,
                mime_type=mime_type,
                category=category,
                suggested_category=suggested_category,
                classification_confidence=classification_confidence,
                classification_status=classification_status,
                classification_source=classification_source,
                encryption_format=encryption_format,
                checksum_sha256=checksum_sha256,
                expiry_date=expiry_date,
                version=1,
                status="active",
            )

            session.add(document)
            session.commit()
            return document

    def get_by_id(self, document_id, include_deleted=False):
        with self.database_manager.session() as session:
            document = session.get(Document, document_id)

            if (
                document is not None
                and document.status == "deleted"
                and not include_deleted
            ):
                return None

            return document

    def list_documents(
        self,
        category=None,
        status="active",
        include_deleted=False,
    ):
        if status is not None and status not in self.VALID_STATUSES:
            raise ValueError("Invalid document status.")

        with self.database_manager.session() as session:
            statement = select(Document)

            if status is not None:
                statement = statement.where(Document.status == status)
            elif not include_deleted:
                statement = statement.where(Document.status != "deleted")

            if category is not None:
                statement = statement.where(Document.category == category)

            return list(
                session.scalars(
                    statement.order_by(Document.created_at.desc())
                ).all()
            )

    def update(self, document_id, **updates):
        allowed = {
            "name",
            "category",
            "mime_type",
            "expiry_date",
            "checksum_sha256",
            "suggested_category",
            "classification_confidence",
            "classification_status",
            "classification_source",
            "cloud_backup_file_id",
            "cloud_backup_provider",
            "cloud_backup_at",
        }

        invalid = set(updates) - allowed

        if invalid:
            raise ValueError(f"Unsupported fields: {sorted(invalid)}")

        if not updates:
            raise ValueError("At least one update is required.")

        if "name" in updates:
            updates["name"] = self._validate_text(
                updates["name"], "Name", 255
            )

        if "category" in updates and updates["category"] is not None:
            updates["category"] = self._validate_text(
                updates["category"], "Category", 100
            )

        if "mime_type" in updates and updates["mime_type"] is not None:
            updates["mime_type"] = self._validate_text(
                updates["mime_type"], "MIME type", 100
            )

        if (
            "suggested_category" in updates
            and updates["suggested_category"] is not None
        ):
            updates["suggested_category"] = self._validate_text(
                updates["suggested_category"],
                "Suggested category",
                100,
            )

        if "classification_confidence" in updates:
            updates["classification_confidence"] = (
                self._validate_confidence(
                    updates["classification_confidence"]
                )
            )

        if "classification_status" in updates:
            updates["classification_status"] = (
                self._validate_classification_status(
                    updates["classification_status"]
                )
            )

        if "classification_source" in updates:
            updates["classification_source"] = (
                self._validate_classification_source(
                    updates["classification_source"]
                )
            )

        if "checksum_sha256" in updates:
            updates["checksum_sha256"] = self._validate_checksum(
                updates["checksum_sha256"]
            )

        if "cloud_backup_file_id" in updates:
            updates["cloud_backup_file_id"] = (
                self._validate_cloud_backup_file_id(
                    updates["cloud_backup_file_id"]
                )
            )

        if "cloud_backup_provider" in updates:
            updates["cloud_backup_provider"] = (
                self._validate_cloud_backup_provider(
                    updates["cloud_backup_provider"]
                )
            )

        if "cloud_backup_at" in updates:
            updates["cloud_backup_at"] = (
                self._validate_cloud_backup_at(
                    updates["cloud_backup_at"]
                )
            )

        with self.database_manager.session() as session:
            document = session.get(Document, document_id)

            if document is None or document.status == "deleted":
                raise ValueError("Active document not found.")

            for field, value in updates.items():
                setattr(document, field, value)

            session.commit()
            return document

    def archive(self, document_id):
        return self._change_status(document_id, "archived")

    def restore(self, document_id):
        return self._change_status(document_id, "active")

    def soft_delete(self, document_id):
        return self._change_status(document_id, "deleted")

    def _change_status(self, document_id, status):
        with self.database_manager.session() as session:
            document = session.get(Document, document_id)

            if document is None:
                raise ValueError("Document not found.")

            if document.status == "deleted" and status != "deleted":
                raise ValueError(
                    "Deleted document cannot be restored through metadata."
                )

            document.status = status
            session.commit()
            return document
