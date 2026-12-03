
from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Numeric,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Transaction(Base):
    """Represent an individual movement of money."""

    __tablename__ = "transactions"

    __table_args__ = (
        CheckConstraint(
            "transaction_type IN ('income', 'expense', 'transfer')",
            name="valid_transaction_type",
        ),
        CheckConstraint(
            "direction IN ('inflow', 'outflow')",
            name="valid_transaction_direction",
        ),
        CheckConstraint(
            "amount > 0",
            name="positive_transaction_amount",
        ),
        CheckConstraint(
            """
            (transaction_type = 'income' AND direction = 'inflow')
            OR
            (transaction_type = 'expense' AND direction = 'outflow')
            OR
            (transaction_type = 'transfer')
            """,
            name="valid_transaction_direction_for_type",
        ),
        CheckConstraint(
            """
            (transaction_type = 'transfer' AND transfer_group_id IS NOT NULL)
            OR
            (transaction_type != 'transfer' AND transfer_group_id IS NULL)
            """,
            name="valid_transfer_group",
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
        ForeignKey("categories.id", ondelete = "RESTRICT"),
        nullable = True,
        index = True,
    )

    transaction_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    direction: Mapped[str] = mapped_column(
        String(10),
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

    description: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    transfer_group_id: Mapped[str | None] = mapped_column(
        String(36),
        nullable=True,
        index=True,
    )

    transaction_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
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
