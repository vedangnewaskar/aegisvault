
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
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class TaxLot(Base):
    """Track individual investment purchase lots for FIFO cost-basis accounting."""

    __tablename__ = "tax_lots"

    __table_args__ = (
        UniqueConstraint(
            "source_transaction_id",
            name="uq_tax_lot_source_transaction",
        ),
        CheckConstraint(
            "original_quantity > 0",
            name="positive_tax_lot_original_quantity",
        ),
        CheckConstraint(
            "remaining_quantity >= 0",
            name="nonnegative_tax_lot_remaining_quantity",
        ),
        CheckConstraint(
            "remaining_quantity <= original_quantity",
            name="tax_lot_remaining_within_original",
        ),
        CheckConstraint(
            "purchase_price_per_unit >= 0",
            name="nonnegative_tax_lot_purchase_price",
        ),
        CheckConstraint(
            "acquisition_charges >= 0",
            name="nonnegative_tax_lot_acquisition_charges",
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

    source_transaction_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("investment_transactions.id", ondelete="RESTRICT"),
        nullable=True,
    )

    purchase_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
    )

    original_quantity: Mapped[Decimal] = mapped_column(
        Numeric(24, 8),
        nullable=False,
    )

    remaining_quantity: Mapped[Decimal] = mapped_column(
        Numeric(24, 8),
        nullable=False,
    )

    purchase_price_per_unit: Mapped[Decimal] = mapped_column(
        Numeric(20, 4),
        nullable=False,
    )

    acquisition_charges: Mapped[Decimal] = mapped_column(
        Numeric(20, 4),
        nullable=False,
        default=Decimal("0"),
    )

    currency_code: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="INR",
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
