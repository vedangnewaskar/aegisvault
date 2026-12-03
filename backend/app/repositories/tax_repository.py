
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from sqlalchemy import select

from app.models import (
    Portfolio,
    InvestmentAsset,
    InvestmentTransaction,
    TaxLot,
    TaxLotConsumption,
    TaxRuleVersion,
)


class TaxRepository:
    VALID_REGIMES = {"old", "new", "both"}
    VALID_RULE_STATUSES = {"draft", "active", "retired"}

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

    def create_tax_lot(
        self,
        portfolio_id,
        asset_id,
        purchase_date,
        original_quantity,
        purchase_price_per_unit,
        acquisition_charges=Decimal("0"),
        currency_code="INR",
        source_transaction_id=None,
        notes=None,
    ):
        if not isinstance(purchase_date, date) or isinstance(purchase_date, datetime):
            raise ValueError("Purchase date must be a date.")

        quantity = self._decimal(original_quantity, "Original quantity")
        price = self._decimal(
            purchase_price_per_unit, "Purchase price", allow_zero=True
        )
        charges = self._decimal(
            acquisition_charges, "Acquisition charges", allow_zero=True
        )

        with self.database_manager.session() as session:
            if session.get(Portfolio, portfolio_id) is None:
                raise ValueError("Portfolio not found.")

            if session.get(InvestmentAsset, asset_id) is None:
                raise ValueError("Investment asset not found.")

            if source_transaction_id is not None:
                transaction = session.get(
                    InvestmentTransaction, source_transaction_id
                )

                if (
                    transaction is None
                    or transaction.transaction_type != "buy"
                    or transaction.portfolio_id != portfolio_id
                    or transaction.asset_id != asset_id
                ):
                    raise ValueError("Source transaction must be a matching buy.")

                if transaction.quantity != quantity:
                    raise ValueError("Lot quantity must match its source transaction.")

            lot = TaxLot(
                id=str(uuid4()),
                portfolio_id=portfolio_id,
                asset_id=asset_id,
                source_transaction_id=source_transaction_id,
                purchase_date=purchase_date,
                original_quantity=quantity,
                remaining_quantity=quantity,
                purchase_price_per_unit=price,
                acquisition_charges=charges,
                currency_code=currency_code.upper(),
                notes=notes,
            )

            session.add(lot)
            session.commit()
            return lot

    def list_open_lots(self, portfolio_id, asset_id):
        with self.database_manager.session() as session:
            statement = select(TaxLot).where(
                TaxLot.portfolio_id == portfolio_id,
                TaxLot.asset_id == asset_id,
                TaxLot.remaining_quantity > 0,
            ).order_by(TaxLot.purchase_date, TaxLot.created_at)

            return list(session.scalars(statement).all())

    def consume_fifo(
        self,
        sale_transaction_id,
        sale_date,
        quantity,
        sale_price_per_unit,
        sale_charges=Decimal("0"),
    ):
        """Consume open lots in FIFO order and create realized gain records."""
        if not isinstance(sale_date, date) or isinstance(sale_date, datetime):
            raise ValueError("Sale date must be a date.")

        quantity = self._decimal(quantity, "Sale quantity")
        sale_price = self._decimal(
            sale_price_per_unit, "Sale price", allow_zero=True
        )
        sale_charges = self._decimal(
            sale_charges, "Sale charges", allow_zero=True
        )

        with self.database_manager.session() as session:
            sale = session.get(InvestmentTransaction, sale_transaction_id)

            if sale is None or sale.transaction_type != "sell":
                raise ValueError("A valid sale transaction is required.")

            if sale.quantity != quantity:
                raise ValueError("Sale quantity must match the transaction quantity.")

            already_processed = session.scalar(
                select(TaxLotConsumption.id).where(
                    TaxLotConsumption.sale_transaction_id == sale_transaction_id
                ).limit(1)
            )

            if already_processed is not None:
                raise ValueError("Sale transaction has already been tax-processed.")

            lots = list(
                session.scalars(
                    select(TaxLot).where(
                        TaxLot.portfolio_id == sale.portfolio_id,
                        TaxLot.asset_id == sale.asset_id,
                        TaxLot.remaining_quantity > 0,
                        TaxLot.purchase_date <= sale_date,
                    ).order_by(TaxLot.purchase_date, TaxLot.created_at)
                ).all()
            )

            available = sum(
                (lot.remaining_quantity for lot in lots),
                Decimal("0"),
            )

            if available < quantity:
                raise ValueError("Insufficient open tax-lot quantity.")

            remaining_to_consume = quantity
            remaining_sale_charges = sale_charges
            total_gross_proceeds = quantity * sale_price
            remaining_gross_proceeds = total_gross_proceeds
            records = []

            for index, lot in enumerate(lots):
                if remaining_to_consume == 0:
                    break

                consumed = min(lot.remaining_quantity, remaining_to_consume)

                # Allocate charges proportionally, with the final lot receiving
                # any remaining rounding difference.
                if consumed == remaining_to_consume:
                    allocated_sale_charges = remaining_sale_charges
                else:
                    allocated_sale_charges = (
                        sale_charges * consumed / quantity
                    )
                    remaining_sale_charges -= allocated_sale_charges

                gross_proceeds = consumed * sale_price
                if consumed == remaining_to_consume:
                    gross_proceeds = remaining_gross_proceeds
                else:
                    remaining_gross_proceeds -= gross_proceeds

                cost_basis = (
                    consumed * lot.purchase_price_per_unit
                    + lot.acquisition_charges
                    * consumed / lot.original_quantity
                )

                net_proceeds = gross_proceeds - allocated_sale_charges
                realized_gain = net_proceeds - cost_basis

                record = TaxLotConsumption(
                    id=str(uuid4()),
                    tax_lot_id=lot.id,
                    sale_transaction_id=sale_transaction_id,
                    sale_date=sale_date,
                    quantity_consumed=consumed,
                    cost_basis=cost_basis,
                    sale_proceeds=net_proceeds,
                    realized_gain=realized_gain,
                    currency_code=lot.currency_code,
                )

                lot.remaining_quantity -= consumed
                session.add(record)
                records.append(record)

                remaining_to_consume -= consumed

            session.commit()
            return records

    def list_consumptions(self, sale_transaction_id):
        with self.database_manager.session() as session:
            statement = select(TaxLotConsumption).where(
                TaxLotConsumption.sale_transaction_id == sale_transaction_id
            ).order_by(TaxLotConsumption.sale_date)

            return list(session.scalars(statement).all())

    def create_rule_version(
        self,
        financial_year,
        tax_regime,
        version,
        rules_json,
        effective_from,
        effective_to=None,
        source_reference=None,
        notes=None,
        status="draft",
    ):
        if (
            not isinstance(financial_year, str)
            or len(financial_year) != 7
            or financial_year[4] != "-"
            or not financial_year[:4].isdigit()
            or not financial_year[5:].isdigit()
        ):
            raise ValueError("Financial year must use YYYY-YY format.")

        if tax_regime not in self.VALID_REGIMES:
            raise ValueError("Invalid tax regime.")

        if status not in self.VALID_RULE_STATUSES:
            raise ValueError("Invalid tax rule status.")

        if not isinstance(rules_json, dict):
            raise ValueError("Tax rules must be a dictionary.")

        if not isinstance(effective_from, date) or isinstance(effective_from, datetime):
            raise ValueError("Effective-from must be a date.")

        if effective_to is not None:
            if not isinstance(effective_to, date) or isinstance(effective_to, datetime):
                raise ValueError("Effective-to must be a date.")
            if effective_to < effective_from:
                raise ValueError("Effective-to cannot precede effective-from.")

        if not isinstance(version, str) or not version.strip():
            raise ValueError("Version cannot be empty.")

        with self.database_manager.session() as session:
            rule = TaxRuleVersion(
                id=str(uuid4()),
                financial_year=financial_year,
                tax_regime=tax_regime,
                version=version.strip(),
                rules_json=rules_json,
                effective_from=effective_from,
                effective_to=effective_to,
                source_reference=source_reference,
                notes=notes,
                status=status,
            )

            session.add(rule)
            session.commit()
            return rule

    def list_rule_versions(
        self,
        financial_year=None,
        tax_regime=None,
        status=None,
    ):
        with self.database_manager.session() as session:
            statement = select(TaxRuleVersion)

            if financial_year is not None:
                statement = statement.where(
                    TaxRuleVersion.financial_year == financial_year
                )

            if tax_regime is not None:
                if tax_regime not in self.VALID_REGIMES:
                    raise ValueError("Invalid tax regime.")
                statement = statement.where(
                    TaxRuleVersion.tax_regime == tax_regime
                )

            if status is not None:
                if status not in self.VALID_RULE_STATUSES:
                    raise ValueError("Invalid status.")
                statement = statement.where(TaxRuleVersion.status == status)

            return list(
                session.scalars(
                    statement.order_by(
                        TaxRuleVersion.financial_year,
                        TaxRuleVersion.version,
                    )
                ).all()
            )
