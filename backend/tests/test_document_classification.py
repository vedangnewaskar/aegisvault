
import pytest

from app.core.encryption import generate_master_key
from app.core.key_manager import KeyManager
from app.core.database_manager import DatabaseManager
from app.core.migration_runner import upgrade_database
from app.repositories.document_repository import DocumentRepository


@pytest.fixture
def document_repository(tmp_path):
    key_manager = KeyManager(idle_timeout_seconds=120)
    key_manager.unlock(generate_master_key())

    database_manager = DatabaseManager(
        key_manager,
        database_path=tmp_path / "classification-test.db",
    )

    try:
        database_manager.open()
        upgrade_database(database_manager)

        yield DocumentRepository(database_manager)
    finally:
        database_manager.lock()


def create_document(repository, **overrides):
    data = {
        "name": "Bank Statement",
        "original_filename": "bank_statement_2026.pdf",
        "storage_key": "documents/test-document.enc",
        "file_size_bytes": 1024,
    }
    data.update(overrides)
    return repository.create(**data)


def test_classification_metadata_is_persisted(document_repository):
    document = create_document(
        document_repository,
        suggested_category="bank_statement",
        classification_confidence=0.95,
        classification_status="pending_review",
        classification_source="rule_based",
    )

    retrieved = document_repository.get_by_id(document.id)

    assert retrieved.suggested_category == "bank_statement"
    assert float(retrieved.classification_confidence) == 0.95
    assert retrieved.classification_status == "pending_review"
    assert retrieved.classification_source == "rule_based"


def test_classification_metadata_can_be_updated(document_repository):
    document = create_document(document_repository)

    updated = document_repository.update(
        document.id,
        suggested_category="credit_card_statement",
        classification_confidence=0.91,
        classification_source="ocr",
    )

    assert updated.suggested_category == "credit_card_statement"
    assert float(updated.classification_confidence) == 0.91
    assert updated.classification_source == "ocr"


def test_classification_can_be_confirmed(document_repository):
    document = create_document(
        document_repository,
        suggested_category="bank_statement",
        classification_confidence=0.95,
        classification_source="rule_based",
    )

    updated = document_repository.update(
        document.id,
        category="bank_statement",
        classification_status="confirmed",
    )

    assert updated.category == "bank_statement"
    assert updated.classification_status == "confirmed"


def test_updating_suggestion_does_not_overwrite_confirmed_category(
    document_repository,
):
    document = create_document(
        document_repository,
        category="bank_statement",
        suggested_category="bank_statement",
        classification_status="confirmed",
    )

    updated = document_repository.update(
        document.id,
        suggested_category="investment",
    )

    assert updated.category == "bank_statement"
    assert updated.suggested_category == "investment"
    assert updated.classification_status == "confirmed"


@pytest.mark.parametrize("confidence", [-0.01, 1.01, True])
def test_invalid_classification_confidence_is_rejected(
    document_repository,
    confidence,
):
    with pytest.raises(ValueError):
        create_document(
            document_repository,
            classification_confidence=confidence,
        )


def test_invalid_classification_status_is_rejected(document_repository):
    with pytest.raises(ValueError):
        create_document(
            document_repository,
            classification_status="automatically_approved",
        )


def test_invalid_classification_source_is_rejected(document_repository):
    with pytest.raises(ValueError):
        create_document(
            document_repository,
            classification_source="external_ai",
        )


def test_default_classification_status_is_pending_review(
    document_repository,
):
    document = create_document(document_repository)

    assert document.classification_status == "pending_review"
