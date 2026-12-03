
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class RecurringTransaction(Base):
    """Represent a scheduled recurring income or expense."""

    __tablename__ = "recurring_transactions"

    __table_args__ = (
        CheckConstraint(
            "transaction_type IN ('income', 'expense')",
            name="valid_recurring_transaction_type",
        ),
        CheckConstraint(
            "amount > 0",
            name="positive_recurring_amount",
        ),
        CheckConstraint(
            "frequency IN ('daily', 'weekly', 'monthly', 'yearly', 'custom')",
            name="valid_recurring_frequency",
        ),
        CheckConstraint(
            "end_date IS NULL OR end_date >= start_date",
            name="valid_recurring_date_range",
        ),
        CheckConstraint(
            "frequency != 'custom' OR custom_interval_days IS NOT NULL",
            name="custom_frequency_requires_interval",
        ),
        CheckConstraint(
            "custom_interval_days IS NULL OR custom_interval_days > 0",
            name="positive_custom_interval",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )

    account_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("accounts.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    category_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )

    transaction_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(20, 4),
        nullable=False,
    )

    currency_code: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="INR",
    )

    description: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )

    frequency: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    custom_interval_days: Mapped[int | None] = mapped_column(
        nullable=True,
    )

    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    end_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    next_execution_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    last_execution_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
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
