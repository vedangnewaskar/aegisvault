
from datetime import date, datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Integer,
    String,
    LargeBinary,
    Numeric
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Document(Base):
    """Store metadata for an encrypted vault document."""

    __tablename__ = "documents"

    __table_args__ = (
        CheckConstraint(
            "file_size_bytes > 0",
            name="positive_document_file_size",
        ),
        CheckConstraint(
            "version > 0",
            name="positive_document_version",
        ),
        CheckConstraint(
            "status IN ('active', 'archived', 'deleted')",
            name="valid_document_status",
        ),

        CheckConstraint(
            "classification_confidence IS NULL OR "
            "(classification_confidence >= 0 AND classification_confidence <= 1)",
            name="valid_document_classification_confidence",
        ),

        CheckConstraint(
            "classification_status IN ('pending_review', 'confirmed', 'rejected')",
            name="valid_document_classification_status",
        ),

        CheckConstraint(
            "classification_source IS NULL OR "
            "classification_source IN ('rule_based', 'ocr', 'manual')",
            name="valid_document_classification_source",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    original_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    storage_key: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        unique=True,
    )

    wrapped_document_key: Mapped[bytes | None] = mapped_column(
        LargeBinary,
        nullable = True,
    )

    mime_type: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    category: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    suggested_category: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    classification_confidence: Mapped[float | None] = mapped_column(
        Numeric(4, 3),
        nullable=True,
    )

    classification_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending_review",
    )

    classification_source: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    file_size_bytes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    encryption_format: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="AEGISDOC1",
    )

    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
    )

    checksum_sha256: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )

    cloud_backup_file_id: Mapped[str | None] = mapped_column(
        String(255),
        nullable = True,
    )

    cloud_backup_provider: Mapped[str | None] = mapped_column(
        String(30),
        nullable = True,
    )

    cloud_backup_at: Mapped[str | None] = mapped_column(
        DateTime(timezone = True),
        nullable = True,
    )

    expiry_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="active",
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
