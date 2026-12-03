
import pytest

from app.services.document_classifier import DocumentClassifier


@pytest.fixture
def classifier():
    return DocumentClassifier()


def test_classifies_bank_statement_from_filename(classifier):
    result = classifier.classify("bank_statement_account_statement_2026.pdf")

    assert result.suggested_category == "bank_statement"
    assert result.confidence >= 0.80
    assert result.requires_review is False


def test_classifies_credit_card_from_extracted_text(classifier):
    result = classifier.classify(
        "document.pdf",
        extracted_text=(
            "Credit Card Statement. "
            "Total Amount Due. Minimum Amount Due. "
            "Credit Limit."
        ),
    )

    assert result.suggested_category == "credit_card_statement"
    assert result.requires_review is False


def test_classifies_identity_document(classifier):
    result = classifier.classify("aadhaar_card.pdf")

    assert result.suggested_category == "identity"
    assert "aadhaar" in result.matched_keywords


def test_classifies_insurance_document(classifier):
    result = classifier.classify(
        "policy.pdf",
        extracted_text=(
            "Insurance Policy. Policy Number. "
            "Premium. Sum Insured."
        ),
    )

    assert result.suggested_category == "insurance"


def test_classifies_tax_document(classifier):
    result = classifier.classify(
        "form16.pdf",
        extracted_text="Income Tax Return. Assessment Year.",
    )

    assert result.suggested_category == "tax"


def test_unknown_document_requires_review(classifier):
    result = classifier.classify("random_file.pdf")

    assert result.suggested_category is None
    assert result.confidence == 0.0
    assert result.requires_review is True


def test_ambiguous_document_requires_review(classifier):
    result = classifier.classify(
        "financial_document.pdf",
        extracted_text=(
            "Bank Statement. Account Statement. "
            "Insurance Policy. Policy Number."
        ),
    )

    assert result.suggested_category is not None
    assert result.requires_review is True


def test_empty_filename_is_rejected(classifier):
    with pytest.raises(ValueError, match="filename"):
        classifier.classify("")


def test_invalid_extracted_text_is_rejected(classifier):
    with pytest.raises(ValueError, match="Extracted text"):
        classifier.classify("document.pdf", extracted_text=123)
