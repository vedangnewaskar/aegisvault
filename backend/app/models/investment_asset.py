
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import CheckConstraint, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class InvestmentAsset(Base):
    """Represent an investment instrument."""

    __tablename__ = "investment_assets"

    __table_args__ = (
        CheckConstraint(
            "asset_type IN ('stock', 'mutual_fund', 'etf', "
            "'bond', 'gold', 'fixed_deposit', 'other')",
            name="valid_investment_asset_type",
        ),
        CheckConstraint(
            "status IN ('active', 'inactive')",
            name="valid_investment_asset_status",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )

    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    asset_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    symbol: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        index=True,
    )

    isin: Mapped[str | None] = mapped_column(
        String(12),
        nullable=True,
        index=True,
    )

    exchange: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    currency_code: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="INR",
    )

    description: Mapped[str | None] = mapped_column(
        String(1000),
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
