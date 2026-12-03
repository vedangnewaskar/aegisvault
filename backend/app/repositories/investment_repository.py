
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from sqlalchemy import select

from app.models import (
    Portfolio,
    InvestmentAsset,
    InvestmentHolding,
    InvestmentTransaction,
    MarketPriceHistory,
    Dividend,
)


class InvestmentRepository:
    VALID_ASSET_TYPES = {
        "stock", "mutual_fund", "etf", "bond",
        "gold", "fixed_deposit", "other",
    }

    def __init__(self, database_manager):
        self.database_manager = database_manager

    @staticmethod
    def _decimal(value, field, allow_zero=False):
        try:
            result = Decimal(str(value))
        except (InvalidOperation, TypeError, ValueError):
            raise ValueError(f"{field} must be a valid decimal.")

        if not result.is_finite():
            raise ValueError(f"{field} must be finite.")

        if result < 0 or (result == 0 and not allow_zero):
            raise ValueError(f"{field} must be positive.")

        return result

    @staticmethod
    def _currency(value):
        if (
            not isinstance(value, str)
            or len(value) != 3
            or not value.isalpha()
        ):
            raise ValueError("Currency must be a 3-letter code.")
        return value.upper()

    def create_portfolio(self, name, currency_code="INR", description=None):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Portfolio name cannot be empty.")

        name = name.strip()
        if len(name) > 100:
            raise ValueError("Portfolio name cannot exceed 100 characters.")

        with self.database_manager.session() as session:
            existing = session.scalar(
                select(Portfolio).where(Portfolio.name == name)
            )
            if existing is not None:
                raise ValueError("Portfolio name already exists.")

            portfolio = Portfolio(
                id=str(uuid4()),
                name=name,
                description=description,
                currency_code=self._currency(currency_code),
                status="active",
            )
            session.add(portfolio)
            session.commit()
            return portfolio

    def create_asset(
        self,
        name,
        asset_type,
        symbol=None,
        isin=None,
        exchange=None,
        currency_code="INR",
        description=None,
    ):
        if asset_type not in self.VALID_ASSET_TYPES:
            raise ValueError("Invalid investment asset type.")

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Asset name cannot be empty.")

        with self.database_manager.session() as session:
            asset = InvestmentAsset(
                id=str(uuid4()),
                name=name.strip(),
                asset_type=asset_type,
                symbol=symbol,
                isin=isin,
                exchange=exchange,
                currency_code=self._currency(currency_code),
                description=description,
                status="active",
            )
            session.add(asset)
            session.commit()
            return asset

    def get_portfolio(self, portfolio_id):
        with self.database_manager.session() as session:
            return session.get(Portfolio, portfolio_id)

    def get_asset(self, asset_id):
        with self.database_manager.session() as session:
            return session.get(InvestmentAsset, asset_id)

    def list_portfolios(self, active_only=True):
        with self.database_manager.session() as session:
            statement = select(Portfolio)

            if active_only:
                statement = statement.where(Portfolio.status == "active")

            return list(
                session.scalars(statement.order_by(Portfolio.name)).all()
            )

    def list_assets(self, active_only=True, asset_type=None):
        with self.database_manager.session() as session:
            statement = select(InvestmentAsset)

            if active_only:
                statement = statement.where(InvestmentAsset.status == "active")

            if asset_type is not None:
                if asset_type not in self.VALID_ASSET_TYPES:
                    raise ValueError("Invalid asset type.")
                statement = statement.where(
                    InvestmentAsset.asset_type == asset_type
                )

            return list(
                session.scalars(statement.order_by(InvestmentAsset.name)).all()
            )

    def record_trade(
        self,
        portfolio_id,
        asset_id,
        transaction_type,
        quantity,
        price_per_unit,
        transaction_date,
        brokerage=Decimal("0"),
        other_charges=Decimal("0"),
        currency_code="INR",
        external_reference=None,
        notes=None,
    ):
        if transaction_type not in {"buy", "sell"}:
            raise ValueError("Transaction type must be buy or sell.")

        quantity = self._decimal(quantity, "Quantity")
        price = self._decimal(price_per_unit, "Price", allow_zero=True)
        brokerage = self._decimal(brokerage, "Brokerage", allow_zero=True)
        other_charges = self._decimal(
            other_charges, "Other charges", allow_zero=True
        )
        currency_code = self._currency(currency_code)

        if not isinstance(transaction_date, datetime):
            raise ValueError("Transaction date must be a datetime.")

        if transaction_date.tzinfo is None or transaction_date.utcoffset() is None:
            raise ValueError("Transaction date must be timezone-aware.")

        with self.database_manager.session() as session:
            portfolio = session.get(Portfolio, portfolio_id)
            asset = session.get(InvestmentAsset, asset_id)

            if portfolio is None or portfolio.status != "active":
                raise ValueError("Active portfolio not found.")

            if asset is None or asset.status != "active":
                raise ValueError("Active investment asset not found.")

            holding = session.scalar(
                select(InvestmentHolding).where(
                    InvestmentHolding.portfolio_id == portfolio_id,
                    InvestmentHolding.asset_id == asset_id,
                )
            )

            if transaction_type == "sell":
                if holding is None or holding.quantity < quantity:
                    raise ValueError("Insufficient holding quantity.")

            transaction = InvestmentTransaction(
                id=str(uuid4()),
                portfolio_id=portfolio_id,
                asset_id=asset_id,
                transaction_type=transaction_type,
                quantity=quantity,
                price_per_unit=price,
                brokerage=brokerage,
                other_charges=other_charges,
                currency_code=currency_code,
                transaction_date=transaction_date,
                external_reference=external_reference,
                notes=notes,
            )

            if holding is None:
                holding = InvestmentHolding(
                    id=str(uuid4()),
                    portfolio_id=portfolio_id,
                    asset_id=asset_id,
                    quantity=Decimal("0"),
                    average_cost_per_unit=Decimal("0"),
                    currency_code=currency_code,
                )
                session.add(holding)

            if transaction_type == "buy":
                old_quantity = holding.quantity
                new_quantity = old_quantity + quantity

                old_cost = old_quantity * holding.average_cost_per_unit
                purchase_cost = (
                    quantity * price + brokerage + other_charges
                )

                holding.quantity = new_quantity
                holding.average_cost_per_unit = (
                    old_cost + purchase_cost
                ) / new_quantity

            else:
                holding.quantity -= quantity

                if holding.quantity == 0:
                    holding.average_cost_per_unit = Decimal("0")

            session.add(transaction)
            session.commit()
            return transaction

    def list_holdings(self, portfolio_id):
        with self.database_manager.session() as session:
            statement = select(InvestmentHolding).where(
                InvestmentHolding.portfolio_id == portfolio_id
            ).order_by(InvestmentHolding.asset_id)

            return list(session.scalars(statement).all())

    def add_market_price(
        self,
        asset_id,
        price_date,
        price_type,
        close_price,
        currency_code="INR",
        data_source="manual",
        open_price=None,
        high_price=None,
        low_price=None,
        adjusted_close_price=None,
        volume=None,
        price_unit="per_unit",
    ):
        if not isinstance(price_date, date) or isinstance(price_date, datetime):
            raise ValueError("Price date must be a date.")

        if price_type not in {"ohlc", "nav", "spot", "valuation"}:
            raise ValueError("Invalid market price type.")

        close_price = self._decimal(close_price, "Close price")

        optional_prices = {}
        for field, value in {
            "open_price": open_price,
            "high_price": high_price,
            "low_price": low_price,
            "adjusted_close_price": adjusted_close_price,
        }.items():
            optional_prices[field] = (
                None if value is None else self._decimal(value, field)
            )

        if volume is not None:
            volume = self._decimal(volume, "Volume", allow_zero=True)

        with self.database_manager.session() as session:
            asset = session.get(InvestmentAsset, asset_id)
            if asset is None:
                raise ValueError("Investment asset not found.")

            price = MarketPriceHistory(
                id=str(uuid4()),
                asset_id=asset_id,
                price_date=price_date,
                price_type=price_type,
                close_price=close_price,
                currency_code=self._currency(currency_code),
                data_source=data_source,
                price_unit=price_unit,
                volume=volume,
                **optional_prices,
            )

            session.add(price)
            session.commit()
            return price

    def list_price_history(self, asset_id, start_date=None, end_date=None):
        with self.database_manager.session() as session:
            statement = select(MarketPriceHistory).where(
                MarketPriceHistory.asset_id == asset_id
            )

            if start_date is not None:
                statement = statement.where(
                    MarketPriceHistory.price_date >= start_date
                )

            if end_date is not None:
                statement = statement.where(
                    MarketPriceHistory.price_date <= end_date
                )

            statement = statement.order_by(MarketPriceHistory.price_date)
            return list(session.scalars(statement).all())

    def record_dividend(
        self,
        portfolio_id,
        asset_id,
        dividend_type,
        amount_per_unit,
        units_held,
        total_amount,
        tds_amount=Decimal("0"),
        currency_code="INR",
        declaration_date=None,
        record_date=None,
        payment_date=None,
        external_reference=None,
        notes=None,
    ):
        if dividend_type not in {"regular", "special", "interim", "final", "other"}:
            raise ValueError("Invalid dividend type.")

        amount_per_unit = self._decimal(
            amount_per_unit, "Amount per unit", allow_zero=True
        )
        units_held = self._decimal(units_held, "Units held")
        total_amount = self._decimal(
            total_amount, "Total amount", allow_zero=True
        )
        tds_amount = self._decimal(
            tds_amount, "TDS amount", allow_zero=True
        )

        if tds_amount > total_amount:
            raise ValueError("TDS cannot exceed total dividend.")

        with self.database_manager.session() as session:
            if session.get(Portfolio, portfolio_id) is None:
                raise ValueError("Portfolio not found.")

            if session.get(InvestmentAsset, asset_id) is None:
                raise ValueError("Investment asset not found.")

            dividend = Dividend(
                id=str(uuid4()),
                portfolio_id=portfolio_id,
                asset_id=asset_id,
                dividend_type=dividend_type,
                amount_per_unit=amount_per_unit,
                units_held=units_held,
                total_amount=total_amount,
                tds_amount=tds_amount,
                currency_code=self._currency(currency_code),
                declaration_date=declaration_date,
                record_date=record_date,
                payment_date=payment_date,
                external_reference=external_reference,
                notes=notes,
            )

            session.add(dividend)
            session.commit()
            return dividend

    def list_dividends(self, portfolio_id):
        with self.database_manager.session() as session:
            statement = select(Dividend).where(
                Dividend.portfolio_id == portfolio_id
            ).order_by(Dividend.payment_date)

            return list(session.scalars(statement).all())
