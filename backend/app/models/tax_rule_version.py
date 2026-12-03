
from datetime import date, datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    JSON,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class TaxRuleVersion(Base):
    """Store versioned tax-rule configurations for reproducible calculations."""

    __tablename__ = "tax_rule_versions"

    __table_args__ = (
        UniqueConstraint(
            "financial_year",
            "tax_regime",
            "version",
            name="uq_tax_rule_year_regime_version",
        ),
        CheckConstraint(
            "length(financial_year) = 7",
            name="valid_tax_rule_financial_year_length",
        ),
        CheckConstraint(
            "tax_regime IN ('old', 'new', 'both')",
            name="valid_tax_rule_regime",
        ),
        CheckConstraint(
            "status IN ('draft', 'active', 'retired')",
            name="valid_tax_rule_status",
        ),
        CheckConstraint(
            "effective_to IS NULL OR effective_to >= effective_from",
            name="valid_tax_rule_effective_dates",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )

    financial_year: Mapped[str] = mapped_column(
        String(7),
        nullable=False,
        index=True,
    )

    tax_regime: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    version: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    rules_json: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
    )

    effective_from: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    effective_to: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    source_reference: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    notes: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="draft",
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
