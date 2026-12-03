
import re
from dataclasses import dataclass


CATEGORY_KEYWORDS = {
    "identity": {
        "aadhaar", "passport", "pan card", "voter id",
        "driving licence", "driving license", "identity card",
    },
    "bank_statement": {
        "bank statement", "account statement",
        "opening balance", "closing balance",
        "transaction details", "available balance",
    },
    "credit_card_statement": {
        "credit card statement", "card statement",
        "minimum amount due", "total amount due",
        "credit limit", "payment due date",
    },
    "insurance": {
        "insurance policy", "policy number",
        "premium", "sum insured", "policyholder",
    },
    "property": {
        "sale deed", "property deed", "registration deed",
        "property agreement", "land ownership",
    },
    "investment": {
        "mutual fund", "portfolio statement",
        "demat account", "capital gains",
        "investment statement", "dividend",
    },
    "tax": {
        "income tax return", "form 16",
        "tax deduction", "assessment year",
        "tax payable", "gst return",
    },
}


@dataclass(frozen=True)
class ClassificationResult:
    suggested_category: str | None
    confidence: float
    requires_review: bool
    matched_keywords: tuple[str, ...]


class DocumentClassifier:
    """Suggest document categories using transparent keyword matching."""

    REVIEW_THRESHOLD = 0.80
    MINIMUM_EVIDENCE_SCORE = 6.0

    def classify(
        self,
        original_filename: str,
        extracted_text: str | None = None,
    ) -> ClassificationResult:

        if not isinstance(original_filename, str) or not original_filename.strip():
            raise ValueError("Original filename must be a non-empty string.")

        if extracted_text is not None and not isinstance(extracted_text, str):
            raise ValueError("Extracted text must be a string.")

        filename = self._normalize(original_filename)
        text = self._normalize(extracted_text or "")

        scores = {}
        matches = {}

        for category, keywords in CATEGORY_KEYWORDS.items():
            filename_matches = [
                keyword for keyword in keywords
                if self._contains_phrase(filename, keyword)
            ]

            text_matches = [
                keyword for keyword in keywords
                if self._contains_phrase(text, keyword)
            ]

            score = (
                len(filename_matches) * 3.0
                + len(text_matches) * 1.5
            )

            if score > 0:
                scores[category] = score
                matches[category] = tuple(
                    sorted(set(filename_matches + text_matches))
                )

        if not scores:
            return ClassificationResult(
                suggested_category=None,
                confidence=0.0,
                requires_review=True,
                matched_keywords=(),
            )

        ranked = sorted(
            scores.items(),
            key=lambda item: item[1],
            reverse=True,
        )

        best_category, best_score = ranked[0]
        second_score = ranked[1][1] if len(ranked) > 1 else 0.0

        evidence_strength = min(
            1.0,
            best_score / self.MINIMUM_EVIDENCE_SCORE,
        )

        dominance = (
            best_score / (best_score + second_score)
        )

        confidence = round(
            evidence_strength * dominance,
            2,
        )

        return ClassificationResult(
            suggested_category=best_category,
            confidence=confidence,
            requires_review=confidence < self.REVIEW_THRESHOLD,
            matched_keywords=matches[best_category],
        )

    @staticmethod
    def _normalize(value: str) -> str:
        return re.sub(
            r"[^a-z0-9]+",
            " ",
            value.lower(),
        ).strip()

    @staticmethod
    def _contains_phrase(text: str, phrase: str) -> bool:
        return f" {phrase} " in f" {text} "
