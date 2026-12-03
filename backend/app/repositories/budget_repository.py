from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal, InvalidOperation

from sqlalchemy import func, select

from app.models.budget import Budget
from app.models.category import Category
from app.models.transaction import Transaction


class BudgetRepository:
    """Manage budgets and calculate spending against them."""

    ALLOWED_PERIOD_TYPES = {"monthly", "yearly"}

    ALLOWED_UPDATE_FIELDS = {
        "name",
        "category_id",
        "amount",
        "currency_code",
        "period_type",
        "start_date",
        "end_date",
        "is_active",
    }

    def __init__(self, database_manager):
        self.database_manager = database_manager

    @staticmethod
    def _validate_name(name):
        if not isinstance(name, str):
            raise ValueError("Budget name must be a string.")

        name = name.strip()

        if not name:
            raise ValueError("Budget name cannot be empty.")

        if len(name) > 100:
            raise ValueError("Budget name cannot exceed 100 characters.")

        return name

    @staticmethod
    def _validate_amount(amount):
        if isinstance(amount, bool):
            raise ValueError("Budget amount must be a positive number.")

        try:
            amount = Decimal(str(amount))
        except (InvalidOperation, TypeError, ValueError):
            raise ValueError("Invalid budget amount.")

        if not amount.is_finite() or amount <= 0:
            raise ValueError("Budget amount must be greater than zero.")

        if amount > Decimal("9999999999999999.9999"):
            raise ValueError("Budget amount exceeds the supported limit.")

        if amount.as_tuple().exponent < -4:
            raise ValueError("Budget amount supports at most 4 decimal places.")

        return amount

    @staticmethod
    def _validate_currency(currency_code):
        if not isinstance(currency_code, str):
            raise ValueError("Currency code must be a string.")

        currency_code = currency_code.strip().upper()

        if len(currency_code) != 3 or not currency_code.isalpha():
            raise ValueError("Currency code must contain exactly 3 letters.")

        return currency_code

    @classmethod
    def _validate_period_type(cls, period_type):
        if (
            not isinstance(period_type, str)
            or period_type not in cls.ALLOWED_PERIOD_TYPES
        ):
            raise ValueError("Period type must be 'monthly' or 'yearly'.")

        return period_type

    @staticmethod
    def _validate_date(value, field_name):
        if not isinstance(value, date) or isinstance(value, datetime):
            raise ValueError(f"{field_name} must be a date.")

        return value

    @classmethod
    def _validate_dates(cls, start_date, end_date):
        start_date = cls._validate_date(start_date, "Start date")

        if end_date is not None:
            end_date = cls._validate_date(end_date, "End date")

            if end_date < start_date:
                raise ValueError("End date cannot be before start date.")

        return start_date, end_date

    @staticmethod
    def _validate_active(is_active):
        if not isinstance(is_active, bool):
            raise ValueError("is_active must be a boolean.")

        return is_active

    @staticmethod
    def _validate_category(session, category_id):
        if category_id is None:
            return

        if not isinstance(category_id, str) or not category_id.strip():
            raise ValueError("Category ID must be a non-empty string.")

        category = session.get(Category, category_id)

        if category is None:
            raise ValueError("Category does not exist.")

        if category.category_type != "expense":
            raise ValueError("Budgets can only use expense categories.")

    def create(
        self,
        name,
        amount,
        start_date,
        category_id=None,
        currency_code="INR",
        period_type="monthly",
        end_date=None,
        is_active=True,
    ):
        name = self._validate_name(name)
        amount = self._validate_amount(amount)
        currency_code = self._validate_currency(currency_code)
        period_type = self._validate_period_type(period_type)
        start_date, end_date = self._validate_dates(start_date, end_date)
        is_active = self._validate_active(is_active)

        with self.database_manager.session() as session:
            self._validate_category(session, category_id)

            budget = Budget(
                name=name,
                amount=amount,
                category_id=category_id,
                currency_code=currency_code,
                period_type=period_type,
                start_date=start_date,
                end_date=end_date,
                is_active=is_active,
            )

            session.add(budget)
            session.commit()
            session.refresh(budget)

            return budget

    def get_by_id(self, budget_id):
        if not isinstance(budget_id, str) or not budget_id.strip():
            raise ValueError("Budget ID must be a non-empty string.")

        with self.database_manager.session() as session:
            return session.get(Budget, budget_id)

    def list_budgets(
        self,
        active_only=False,
        category_id=None,
        period_type=None,
    ):
        if not isinstance(active_only, bool):
            raise ValueError("active_only must be a boolean.")

        if category_id is not None:
            if not isinstance(category_id, str) or not category_id.strip():
                raise ValueError("Category ID must be a non-empty string.")

        if period_type is not None:
            period_type = self._validate_period_type(period_type)

        with self.database_manager.session() as session:
            statement = select(Budget)

            if active_only:
                statement = statement.where(Budget.is_active.is_(True))

            if category_id is not None:
                statement = statement.where(
                    Budget.category_id == category_id
                )

            if period_type is not None:
                statement = statement.where(
                    Budget.period_type == period_type
                )

            statement = statement.order_by(
                Budget.start_date.desc(),
                Budget.name.asc(),
            )

            return session.scalars(statement).all()

    def update(self, budget_id, **updates):
        if not isinstance(budget_id, str) or not budget_id.strip():
            raise ValueError("Budget ID must be a non-empty string.")

        if not updates:
            raise ValueError("At least one field must be provided.")

        invalid_fields = set(updates) - self.ALLOWED_UPDATE_FIELDS

        if invalid_fields:
            raise ValueError(
                f"Unsupported budget fields: {sorted(invalid_fields)}"
            )

        with self.database_manager.session() as session:
            budget = session.get(Budget, budget_id)

            if budget is None:
                return None

            validated = dict(updates)

            if "name" in validated:
                validated["name"] = self._validate_name(
                    validated["name"]
                )

            if "amount" in validated:
                validated["amount"] = self._validate_amount(
                    validated["amount"]
                )

            if "currency_code" in validated:
                validated["currency_code"] = self._validate_currency(
                    validated["currency_code"]
                )

            if "period_type" in validated:
                validated["period_type"] = self._validate_period_type(
                    validated["period_type"]
                )

            if "is_active" in validated:
                validated["is_active"] = self._validate_active(
                    validated["is_active"]
                )

            if "category_id" in validated:
                self._validate_category(
                    session,
                    validated["category_id"],
                )

            new_start = validated.get("start_date", budget.start_date)
            new_end = validated.get("end_date", budget.end_date)

            if "start_date" in validated or "end_date" in validated:
                new_start, new_end = self._validate_dates(
                    new_start,
                    new_end,
                )

                validated["start_date"] = new_start
                validated["end_date"] = new_end

            for field, value in validated.items():
                setattr(budget, field, value)

            session.commit()
            session.refresh(budget)

            return budget

    def deactivate(self, budget_id):
        return self.update(budget_id, is_active=False)

    def activate(self, budget_id):
        return self.update(budget_id, is_active=True)

    def get_spending_summary(self, budget_id, as_of=None):
        """Calculate spending from the budget start through its end date.

        If the budget has no end date, spending is calculated through
        `as_of`, or today's date when `as_of` is omitted.
        """

        if not isinstance(budget_id, str) or not budget_id.strip():
            raise ValueError("Budget ID must be a non-empty string.")

        if as_of is None:
            as_of = date.today()
        else:
            as_of = self._validate_date(as_of, "As-of date")

        with self.database_manager.session() as session:
            budget = session.get(Budget, budget_id)

            if budget is None:
                return None

            period_end = budget.end_date or as_of
            period_end = min(period_end, as_of)

            if period_end < budget.start_date:
                spent = Decimal("0")
            else:
                start_datetime = datetime.combine(
                    budget.start_date,
                    time.min,
                    tzinfo=timezone.utc,
                )

                end_datetime = datetime.combine(
                    period_end + timedelta(days=1),
                    time.min,
                    tzinfo=timezone.utc,
                )

                statement = select(
                    func.coalesce(func.sum(Transaction.amount), 0)
                ).where(
                    Transaction.transaction_type == "expense",
                    Transaction.currency_code == budget.currency_code,
                    Transaction.transaction_date >= start_datetime,
                    Transaction.transaction_date < end_datetime,
                )

                if budget.category_id is not None:
                    statement = statement.where(
                        Transaction.category_id == budget.category_id
                    )

                spent = Decimal(str(session.scalar(statement) or 0))

            remaining = max(budget.amount - spent, Decimal("0"))
            overspent = max(spent - budget.amount, Decimal("0"))

            percentage_used = (
                (spent / budget.amount) * Decimal("100")
            ).quantize(Decimal("0.01"))

            return {
                "budget_id": budget.id,
                "budget_name": budget.name,
                "budget_amount": budget.amount,
                "spent": spent,
                "remaining": remaining,
                "overspent": overspent,
                "percentage_used": percentage_used,
                "is_overspent": spent > budget.amount,
                "currency_code": budget.currency_code,
                "period_start": budget.start_date,
                "period_end": period_end,
            }