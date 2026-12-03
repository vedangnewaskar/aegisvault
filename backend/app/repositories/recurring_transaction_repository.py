
from calendar import monthrange
from datetime import date, datetime, time, timezone
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from sqlalchemy import select

from app.models import Account, Category, RecurringTransaction, Transaction


class RecurringTransactionRepository:
    VALID_TYPES = {"income", "expense"}
    VALID_FREQUENCIES = {"daily", "weekly", "monthly", "yearly", "custom"}

    def __init__(self, database_manager):
        self.database_manager = database_manager

    @staticmethod
    def _amount(value):
        try:
            amount = Decimal(str(value))
        except (InvalidOperation, TypeError, ValueError):
            raise ValueError("Amount must be a valid decimal.")

        if not amount.is_finite() or amount <= 0:
            raise ValueError("Amount must be greater than zero.")

        if amount > Decimal("999999999999999.9999"):
            raise ValueError("Amount exceeds the supported maximum.")

        if amount.as_tuple().exponent < -4:
            raise ValueError("Amount cannot have more than 4 decimal places.")

        return amount

    @staticmethod
    def _validate_date(value, field_name):
        if not isinstance(value, date) or isinstance(value, datetime):
            raise ValueError(f"{field_name} must be a date.")
        return value

    @staticmethod
    def _validate_currency(value):
        if (
            not isinstance(value, str)
            or len(value) != 3
            or not value.isalpha()
        ):
            raise ValueError("Currency must be a 3-letter code.")
        return value.upper()

    @classmethod
    def _next_date(cls, current, frequency, interval=None):
        if frequency == "daily":
            return date.fromordinal(current.toordinal() + 1)

        if frequency == "weekly":
            return date.fromordinal(current.toordinal() + 7)

        if frequency == "custom":
            return date.fromordinal(current.toordinal() + interval)

        if frequency == "monthly":
            month_index = current.month
            year = current.year

            if month_index == 12:
                year += 1
                month_index = 1
            else:
                month_index += 1

            day = min(current.day, monthrange(year, month_index)[1])
            return date(year, month_index, day)

        if frequency == "yearly":
            year = current.year + 1
            day = min(current.day, monthrange(year, current.month)[1])
            return date(year, current.month, day)

        raise ValueError("Unsupported recurring frequency.")

    def create(
        self,
        account_id,
        transaction_type,
        amount,
        description,
        frequency,
        start_date,
        next_execution_date=None,
        category_id=None,
        currency_code="INR",
        end_date=None,
        custom_interval_days=None,
    ):
        if transaction_type not in self.VALID_TYPES:
            raise ValueError("Type must be income or expense.")

        if frequency not in self.VALID_FREQUENCIES:
            raise ValueError("Invalid recurring frequency.")

        amount = self._amount(amount)
        currency_code = self._validate_currency(currency_code)

        start_date = self._validate_date(start_date, "start_date")
        next_execution_date = self._validate_date(
            next_execution_date or start_date,
            "next_execution_date",
        )

        if end_date is not None:
            end_date = self._validate_date(end_date, "end_date")
            if end_date < start_date:
                raise ValueError("End date cannot precede start date.")

        if frequency == "custom":
            if (
                not isinstance(custom_interval_days, int)
                or isinstance(custom_interval_days, bool)
                or custom_interval_days <= 0
            ):
                raise ValueError("Custom frequency requires a positive interval.")
        elif custom_interval_days is not None:
            raise ValueError("Custom interval is only valid for custom frequency.")

        if next_execution_date < start_date:
            raise ValueError("Next execution date cannot precede start date.")

        if end_date is not None and next_execution_date > end_date:
            raise ValueError("Next execution date cannot exceed end date.")

        if not isinstance(description, str) or not description.strip():
            raise ValueError("Description cannot be empty.")

        description = description.strip()
        if len(description) > 500:
            raise ValueError("Description cannot exceed 500 characters.")

        with self.database_manager.session() as session:
            account = session.get(Account, account_id)
            if account is None or not account.is_active:
                raise ValueError("An active account is required.")

            if category_id is not None:
                category = session.get(Category, category_id)
                if (
                    category is None
                    or not category.is_active
                    or category.category_type != transaction_type
                ):
                    raise ValueError("Invalid category for this transaction type.")

            recurring = RecurringTransaction(
                id=str(uuid4()),
                account_id=account_id,
                category_id=category_id,
                transaction_type=transaction_type,
                amount=amount,
                currency_code=currency_code,
                description=description,
                frequency=frequency,
                custom_interval_days=custom_interval_days,
                start_date=start_date,
                end_date=end_date,
                next_execution_date=next_execution_date,
                is_active=True,
            )

            session.add(recurring)
            session.commit()
            return recurring

    def get_by_id(self, recurring_id):
        with self.database_manager.session() as session:
            return session.get(RecurringTransaction, recurring_id)

    def list_all(self, active_only=True, account_id=None):
        with self.database_manager.session() as session:
            statement = select(RecurringTransaction)

            if active_only:
                statement = statement.where(
                    RecurringTransaction.is_active.is_(True)
                )

            if account_id is not None:
                statement = statement.where(
                    RecurringTransaction.account_id == account_id
                )

            statement = statement.order_by(
                RecurringTransaction.next_execution_date
            )
            return list(session.scalars(statement).all())

    def list_due(self, as_of=None):
        as_of = as_of or date.today()
        self._validate_date(as_of, "as_of")

        with self.database_manager.session() as session:
            statement = select(RecurringTransaction).where(
                RecurringTransaction.is_active.is_(True),
                RecurringTransaction.next_execution_date <= as_of,
            ).order_by(RecurringTransaction.next_execution_date)

            return list(session.scalars(statement).all())

    def update(self, recurring_id, **updates):
        allowed = {
            "amount", "description", "frequency", "custom_interval_days",
            "start_date", "end_date", "next_execution_date",
            "category_id", "currency_code", "is_active",
        }

        invalid = set(updates) - allowed
        if invalid:
            raise ValueError(f"Unsupported fields: {sorted(invalid)}")

        if not updates:
            raise ValueError("At least one update is required.")

        if "amount" in updates:
            updates["amount"] = self._amount(updates["amount"])

        if "currency_code" in updates:
            updates["currency_code"] = self._validate_currency(
                updates["currency_code"]
            )

        for field in ("start_date", "end_date", "next_execution_date"):
            if field in updates and updates[field] is not None:
                updates[field] = self._validate_date(updates[field], field)

        if "description" in updates:
            value = updates["description"]
            if not isinstance(value, str) or not value.strip():
                raise ValueError("Description cannot be empty.")
            if len(value.strip()) > 500:
                raise ValueError("Description cannot exceed 500 characters.")
            updates["description"] = value.strip()

        if "is_active" in updates and not isinstance(updates["is_active"], bool):
            raise ValueError("is_active must be a boolean.")

        with self.database_manager.session() as session:
            recurring = session.get(RecurringTransaction, recurring_id)
            if recurring is None:
                raise ValueError("Recurring transaction not found.")

            new_type = recurring.transaction_type

            if "category_id" in updates and updates["category_id"] is not None:
                category = session.get(Category, updates["category_id"])
                if (
                    category is None
                    or not category.is_active
                    or category.category_type != new_type
                ):
                    raise ValueError("Invalid category.")

            new_frequency = updates.get("frequency", recurring.frequency)
            new_interval = updates.get(
                "custom_interval_days", recurring.custom_interval_days
            )

            if new_frequency not in self.VALID_FREQUENCIES:
                raise ValueError("Invalid frequency.")

            if new_frequency == "custom":
                if (
                    not isinstance(new_interval, int)
                    or isinstance(new_interval, bool)
                    or new_interval <= 0
                ):
                    raise ValueError("Custom frequency requires a positive interval.")
            elif new_interval is not None:
                raise ValueError("Only custom frequency accepts an interval.")

            for field, value in updates.items():
                setattr(recurring, field, value)

            if (
                recurring.end_date is not None
                and recurring.end_date < recurring.start_date
            ):
                raise ValueError("End date cannot precede start date.")

            if recurring.next_execution_date < recurring.start_date:
                raise ValueError("Next execution date cannot precede start date.")

            if (
                recurring.end_date is not None
                and recurring.next_execution_date > recurring.end_date
            ):
                raise ValueError("Next execution date exceeds end date.")

            session.commit()
            return recurring

    def record_execution(self, recurring_id, execution_date=None):
        """Create the actual transaction and advance the schedule atomically."""
        execution_date = execution_date or date.today()
        self._validate_date(execution_date, "execution_date")

        with self.database_manager.session() as session:
            recurring = session.get(RecurringTransaction, recurring_id)

            if recurring is None:
                raise ValueError("Recurring transaction not found.")

            if not recurring.is_active:
                raise ValueError("Recurring transaction is inactive.")

            if execution_date < recurring.next_execution_date:
                raise ValueError("Execution date is earlier than the due date.")

            if (
                recurring.end_date is not None
                and execution_date > recurring.end_date
            ):
                raise ValueError("Recurring schedule has expired.")

            transaction = Transaction(
                id=str(uuid4()),
                account_id=recurring.account_id,
                category_id=recurring.category_id,
                transaction_type=recurring.transaction_type,
                direction=(
                    "inflow"
                    if recurring.transaction_type == "income"
                    else "outflow"
                ),
                amount=recurring.amount,
                currency_code=recurring.currency_code,
                description=recurring.description,
                transaction_date=datetime.combine(
                    execution_date, time.min, tzinfo=timezone.utc
                ),
            )

            session.add(transaction)

            recurring.last_execution_date = execution_date
            next_date = self._next_date(
                recurring.next_execution_date,
                recurring.frequency,
                recurring.custom_interval_days,
            )

            if recurring.end_date is not None and next_date > recurring.end_date:
                recurring.is_active = False
            else:
                recurring.next_execution_date = next_date

            session.commit()
            return transaction
