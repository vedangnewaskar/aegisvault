
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Dividend(Base):
    """Record dividend and distribution income from investments."""

    __tablename__ = "dividends"

    __table_args__ = (
        CheckConstraint(
            "dividend_type IN ('regular', 'special', 'interim', 'final', 'other')",
            name="valid_dividend_type",
        ),
        CheckConstraint(
            "amount_per_unit >= 0",
            name="nonnegative_dividend_per_unit",
        ),
        CheckConstraint(
            "units_held > 0",
            name="positive_dividend_units",
        ),
        CheckConstraint(
            "total_amount >= 0",
            name="nonnegative_dividend_total",
        ),
        CheckConstraint(
            "tds_amount >= 0",
            name="nonnegative_dividend_tds",
        ),
        CheckConstraint(
            "tds_amount <= total_amount",
            name="dividend_tds_within_total",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )

    portfolio_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("portfolios.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    asset_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("investment_assets.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    dividend_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="regular",
    )

    amount_per_unit: Mapped[Decimal] = mapped_column(
        Numeric(20, 4),
        nullable=False,
    )

    units_held: Mapped[Decimal] = mapped_column(
        Numeric(24, 8),
        nullable=False,
    )

    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(20, 4),
        nullable=False,
    )

    tds_amount: Mapped[Decimal] = mapped_column(
        Numeric(20, 4),
        nullable=False,
        default=Decimal("0"),
    )

    currency_code: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="INR",
    )

    declaration_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    record_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    payment_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    external_reference: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    notes: Mapped[str | None] = mapped_column(
        String(500),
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
