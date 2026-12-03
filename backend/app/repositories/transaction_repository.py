
from datetime import datetime
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from sqlalchemy import select

from app.models.account import Account
from app.models.category import Category
from app.models.transaction import Transaction


class TransactionRepository:
    """Manages income, expense, and linked transfer transactions."""

    ALLOWED_TYPES = {"income", "expense", "transfer"}
    ALLOWED_DIRECTIONS = {"inflow", "outflow"}

    def __init__(self, database_manager):
        self.database_manager = database_manager

    @staticmethod
    def _validate_amount(amount) -> Decimal:
        try:
            value = Decimal(str(amount))
        except (InvalidOperation, ValueError, TypeError):
            raise ValueError("Transaction amount must be a valid number.")

        if not value.is_finite() or value <= 0:
            raise ValueError("Transaction amount must be greater than zero.")

        return value

    @staticmethod
    def _validate_currency(currency_code: str) -> str:
        if not isinstance(currency_code, str):
            raise ValueError("Currency code must be a string.")

        currency_code = currency_code.strip().upper()

        if len(currency_code) != 3 or not currency_code.isalpha():
            raise ValueError("Currency code must contain three letters.")

        return currency_code

    @staticmethod
    def _validate_date(transaction_date):
        if not isinstance(transaction_date, datetime):
            raise ValueError("Transaction date must be a datetime.")

        if (
            transaction_date.tzinfo is None
            or transaction_date.utcoffset() is None
        ):
            raise ValueError("Transaction date must be timezone-aware.")

        return transaction_date

    @staticmethod
    def _validate_description(description):
        if description is None:
            return None

        if not isinstance(description, str):
            raise ValueError("Description must be a string.")

        description = description.strip()

        if len(description) > 500:
            raise ValueError("Description cannot exceed 500 characters.")

        return description or None

    @staticmethod
    def _validate_pagination(limit, offset):
        if isinstance(limit, bool) or not isinstance(limit, int):
            raise ValueError("Limit must be an integer.")

        if isinstance(offset, bool) or not isinstance(offset, int):
            raise ValueError("Offset must be an integer.")

        if limit < 1 or limit > 1000:
            raise ValueError("Limit must be between 1 and 1000.")

        if offset < 0:
            raise ValueError("Offset cannot be negative.")

    @staticmethod
    def _get_active_account(session, account_id):
        account = session.get(Account, account_id)

        if account is None:
            raise ValueError("Account does not exist.")

        if not account.is_active:
            raise ValueError("Cannot use an inactive account.")

        return account

    @staticmethod
    def _validate_category(session, category_id, transaction_type):
        if category_id is None:
            return None

        category = session.get(Category, category_id)

        if category is None:
            raise ValueError("Category does not exist.")

        if not category.is_active:
            raise ValueError("Cannot use an inactive category.")

        if category.category_type != transaction_type:
            raise ValueError(
                f"Category must have type '{transaction_type}'."
            )

        return category

    def _create_entry(
        self,
        session,
        *,
        account_id,
        transaction_type,
        direction,
        amount,
        currency_code,
        transaction_date,
        description,
        category_id=None,
        transfer_group_id=None,
    ):
        transaction = Transaction(
            id=str(uuid4()),
            account_id=account_id,
            category_id=category_id,
            transaction_type=transaction_type,
            direction=direction,
            amount=amount,
            currency_code=currency_code,
            description=description,
            transfer_group_id=transfer_group_id,
            transaction_date=transaction_date,
        )

        session.add(transaction)
        session.flush()

        return transaction

    def create_income(
        self,
        *,
        account_id,
        amount,
        transaction_date,
        description=None,
        category_id=None,
        currency_code="INR",
    ):
        amount = self._validate_amount(amount)
        currency_code = self._validate_currency(currency_code)
        transaction_date = self._validate_date(transaction_date)
        description = self._validate_description(description)

        with self.database_manager.session() as session:
            self._get_active_account(session, account_id)
            self._validate_category(session, category_id, "income")

            transaction = self._create_entry(
                session,
                account_id=account_id,
                transaction_type="income",
                direction="inflow",
                amount=amount,
                currency_code=currency_code,
                transaction_date=transaction_date,
                description=description,
                category_id=category_id,
            )

            session.commit()
            return transaction

    def create_expense(
        self,
        *,
        account_id,
        amount,
        transaction_date,
        description=None,
        category_id=None,
        currency_code="INR",
    ):
        amount = self._validate_amount(amount)
        currency_code = self._validate_currency(currency_code)
        transaction_date = self._validate_date(transaction_date)
        description = self._validate_description(description)

        with self.database_manager.session() as session:
            self._get_active_account(session, account_id)
            self._validate_category(session, category_id, "expense")

            transaction = self._create_entry(
                session,
                account_id=account_id,
                transaction_type="expense",
                direction="outflow",
                amount=amount,
                currency_code=currency_code,
                transaction_date=transaction_date,
                description=description,
                category_id=category_id,
            )

            session.commit()
            return transaction

    def create_transfer(
        self,
        *,
        source_account_id,
        destination_account_id,
        amount,
        transaction_date,
        description=None,
        currency_code="INR",
    ):
        if source_account_id == destination_account_id:
            raise ValueError("Source and destination accounts must differ.")

        amount = self._validate_amount(amount)
        currency_code = self._validate_currency(currency_code)
        transaction_date = self._validate_date(transaction_date)
        description = self._validate_description(description)

        transfer_group_id = str(uuid4())

        with self.database_manager.session() as session:
            self._get_active_account(session, source_account_id)
            self._get_active_account(session, destination_account_id)

            outgoing = self._create_entry(
                session,
                account_id=source_account_id,
                transaction_type="transfer",
                direction="outflow",
                amount=amount,
                currency_code=currency_code,
                transaction_date=transaction_date,
                description=description,
                transfer_group_id=transfer_group_id,
            )

            incoming = self._create_entry(
                session,
                account_id=destination_account_id,
                transaction_type="transfer",
                direction="inflow",
                amount=amount,
                currency_code=currency_code,
                transaction_date=transaction_date,
                description=description,
                transfer_group_id=transfer_group_id,
            )

            session.commit()

            return outgoing, incoming

    def get_by_id(self, transaction_id):
        with self.database_manager.session() as session:
            return session.get(Transaction, transaction_id)

    def get_transfer_pair(self, transaction_id):
        with self.database_manager.session() as session:
            transaction = session.get(Transaction, transaction_id)

            if transaction is None:
                return []

            if transaction.transaction_type != "transfer":
                return []

            statement = (
                select(Transaction)
                .where(
                    Transaction.transfer_group_id
                    == transaction.transfer_group_id
                )
                .order_by(Transaction.direction)
            )

            return list(session.scalars(statement).all())

    def list_transactions(
        self,
        *,
        account_id=None,
        category_id=None,
        transaction_type=None,
        start_date=None,
        end_date=None,
        limit=100,
        offset=0,
    ):
        if transaction_type is not None:
            if (
                not isinstance(transaction_type, str)
                or transaction_type not in self.ALLOWED_TYPES
            ):
                raise ValueError("Invalid transaction type.")

        self._validate_pagination(limit, offset)

        if start_date is not None:
            self._validate_date(start_date)

        if end_date is not None:
            self._validate_date(end_date)

        if start_date and end_date and start_date > end_date:
            raise ValueError("Start date cannot be after end date.")

        statement = select(Transaction)

        if account_id is not None:
            statement = statement.where(
                Transaction.account_id == account_id
            )

        if category_id is not None:
            statement = statement.where(
                Transaction.category_id == category_id
            )

        if transaction_type is not None:
            statement = statement.where(
                Transaction.transaction_type == transaction_type
            )

        if start_date is not None:
            statement = statement.where(
                Transaction.transaction_date >= start_date
            )

        if end_date is not None:
            statement = statement.where(
                Transaction.transaction_date <= end_date
            )

        statement = (
            statement
            .order_by(
                Transaction.transaction_date.desc(),
                Transaction.id,
            )
            .limit(limit)
            .offset(offset)
        )

        with self.database_manager.session() as session:
            return list(session.scalars(statement).all())

    def update(self, transaction_id, **updates):
        allowed_fields = {
            "amount",
            "currency_code",
            "transaction_date",
            "description",
            "category_id",
        }

        if not updates:
            raise ValueError("At least one field must be provided.")

        invalid_fields = set(updates) - allowed_fields

        if invalid_fields:
            raise ValueError(
                f"Fields cannot be updated: {sorted(invalid_fields)}"
            )

        if "amount" in updates:
            updates["amount"] = self._validate_amount(updates["amount"])

        if "currency_code" in updates:
            updates["currency_code"] = self._validate_currency(
                updates["currency_code"]
            )

        if "transaction_date" in updates:
            updates["transaction_date"] = self._validate_date(
                updates["transaction_date"]
            )

        if "description" in updates:
            updates["description"] = self._validate_description(
                updates["description"]
            )

        with self.database_manager.session() as session:
            transaction = session.get(Transaction, transaction_id)

            if transaction is None:
                raise ValueError("Transaction does not exist.")

            if transaction.transaction_type == "transfer":
                if "category_id" in updates:
                    raise ValueError(
                        "Transfers cannot have a category."
                    )

                related = list(
                    session.scalars(
                        select(Transaction).where(
                            Transaction.transfer_group_id
                            == transaction.transfer_group_id
                        )
                    ).all()
                )

                if len(related) != 2:
                    raise ValueError(
                        "Transfer pair is incomplete; update is blocked."
                    )

                for entry in related:
                    for field, value in updates.items():
                        setattr(entry, field, value)

                session.commit()
                return transaction

            if "category_id" in updates:
                self._validate_category(
                    session,
                    updates["category_id"],
                    transaction.transaction_type,
                )

            for field, value in updates.items():
                setattr(transaction, field, value)

            session.commit()
            return transaction
