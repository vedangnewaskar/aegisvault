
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


class TaxLotConsumption(Base):
    """Record how a sale consumes a specific investment purchase lot."""

    __tablename__ = "tax_lot_consumptions"

    __table_args__ = (
        UniqueConstraint(
            "tax_lot_id",
            "sale_transaction_id",
            name="uq_tax_lot_consumption_lot_sale",
        ),
        CheckConstraint(
            "quantity_consumed > 0",
            name="positive_consumed_quantity",
        ),
        CheckConstraint(
            "cost_basis >= 0",
            name="nonnegative_consumption_cost_basis",
        ),
        CheckConstraint(
            "sale_proceeds >= 0",
            name="nonnegative_consumption_sale_proceeds",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )

    tax_lot_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("tax_lots.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    sale_transaction_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("investment_transactions.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    sale_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
    )

    quantity_consumed: Mapped[Decimal] = mapped_column(
        Numeric(24, 8),
        nullable=False,
    )

    cost_basis: Mapped[Decimal] = mapped_column(
        Numeric(20, 4),
        nullable=False,
    )

    sale_proceeds: Mapped[Decimal] = mapped_column(
        Numeric(20, 4),
        nullable=False,
    )

    realized_gain: Mapped[Decimal] = mapped_column(
        Numeric(20, 4),
        nullable=False,
    )

    currency_code: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="INR",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
