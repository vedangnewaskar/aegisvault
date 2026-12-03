from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    JSON,
    Numeric,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class DocumentExtractedRecord(Base):
    """Store structured information extracted from an encrypted document."""

    __tablename__ = "document_extracted_records"

    __table_args__ = (
        CheckConstraint(
            "record_type IN "
            "('bank_transaction', 'invoice', 'receipt', "
            "'policy', 'identity', 'property', 'other')",
            name="valid_extracted_record_type",
        ),
        CheckConstraint(
            "review_status IN ('pending', 'confirmed', 'rejected')",
            name="valid_extracted_record_review_status",
        ),
        CheckConstraint(
            "confidence IS NULL OR "
            "(confidence >= 0 AND confidence <= 1)",
            name="valid_extracted_record_confidence",
        ),
        CheckConstraint(
            "source_page IS NULL OR source_page > 0",
            name="valid_extracted_record_source_page",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )

    document_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("documents.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    record_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    extracted_data: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
    )

    extraction_engine: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    extraction_version: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    source_page: Mapped[int | None] = mapped_column(
        nullable=True,
    )

    confidence: Mapped[float | None] = mapped_column(
        Numeric(5, 4),
        nullable=True,
    )

    review_status: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="pending",
        index=True,
    )

    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )