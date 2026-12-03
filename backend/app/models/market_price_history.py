
from datetime import datetime, timezone, date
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


class MarketPriceHistory(Base):
    """Store historical market prices and NAV values for investment assets."""

    __tablename__ = "market_price_history"

    __table_args__ = (
        UniqueConstraint(
            "asset_id",
            "price_date",
            "price_type",
            "data_source",
            name="uq_market_price_asset_date_type_source",
        ),
        CheckConstraint(
            "price_type IN ('ohlc', 'nav', 'spot', 'valuation')",
            name="valid_market_price_type",
        ),
        CheckConstraint(
            "close_price > 0",
            name="positive_market_close_price",
        ),
        CheckConstraint(
            "open_price IS NULL OR open_price > 0",
            name="positive_market_open_price",
        ),
        CheckConstraint(
            "high_price IS NULL OR high_price > 0",
            name="positive_market_high_price",
        ),
        CheckConstraint(
            "low_price IS NULL OR low_price > 0",
            name="positive_market_low_price",
        ),
        CheckConstraint(
            "adjusted_close_price IS NULL OR adjusted_close_price > 0",
            name="positive_adjusted_close_price",
        ),
        CheckConstraint(
            "volume IS NULL OR volume >= 0",
            name="nonnegative_market_volume",
        ),
        CheckConstraint(
            "high_price IS NULL OR low_price IS NULL OR high_price >= low_price",
            name="market_high_not_below_low",
        ),
        CheckConstraint(
            "high_price IS NULL OR open_price IS NULL OR high_price >= open_price",
            name="market_high_not_below_open",
        ),
        CheckConstraint(
            "high_price IS NULL OR high_price >= close_price",
            name="market_high_not_below_close",
        ),
        CheckConstraint(
            "low_price IS NULL OR open_price IS NULL OR low_price <= open_price",
            name="market_low_not_above_open",
        ),
        CheckConstraint(
            "low_price IS NULL OR low_price <= close_price",
            name="market_low_not_above_close",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )

    asset_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("investment_assets.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    price_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
    )

    price_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    open_price: Mapped[Decimal | None] = mapped_column(
        Numeric(20, 4),
        nullable=True,
    )

    high_price: Mapped[Decimal | None] = mapped_column(
        Numeric(20, 4),
        nullable=True,
    )

    low_price: Mapped[Decimal | None] = mapped_column(
        Numeric(20, 4),
        nullable=True,
    )

    close_price: Mapped[Decimal] = mapped_column(
        Numeric(20, 4),
        nullable=False,
    )

    adjusted_close_price: Mapped[Decimal | None] = mapped_column(
        Numeric(20, 4),
        nullable=True,
    )

    volume: Mapped[Decimal | None] = mapped_column(
        Numeric(24, 4),
        nullable=True,
    )

    currency_code: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="INR",
    )

    price_unit: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="per_unit",
    )

    data_source: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="manual",
    )

    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
