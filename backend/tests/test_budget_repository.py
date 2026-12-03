
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.core.database_manager import DatabaseManager
from app.core.key_manager import KeyManager
from app.core.encryption import generate_master_key
from app.core.migration_runner import upgrade_database

from app.models.account import Account
from app.models.category import Category
from app.models.transaction import Transaction
from app.repositories.budget_repository import BudgetRepository


@pytest.fixture
def database_manager(tmp_path):
    """Create a temporary encrypted database and apply migrations."""
    key_manager = KeyManager(idle_timeout_seconds=120)
    key_manager.unlock(generate_master_key())

    manager = DatabaseManager(
        key_manager,
        database_path=tmp_path / "test_budget_repository.db",
    )

    try:
        manager.open()
        upgrade_database(manager)
        yield manager
    finally:
        manager.lock()


@pytest.fixture
def budget_repository(database_manager):
    return BudgetRepository(database_manager)


def create_expense_category(database_manager):
    with database_manager.session() as session:
        category = Category(
            name="Food",
            category_type="expense",
        )
        session.add(category)
        session.commit()
        session.refresh(category)
        return category.id


def create_income_category(database_manager):
    with database_manager.session() as session:
        category = Category(
            name="Salary",
            category_type="income",
        )
        session.add(category)
        session.commit()
        session.refresh(category)
        return category.id


def create_account(database_manager):
    with database_manager.session() as session:
        account = Account(
            name="Main Bank",
            account_type="bank",
            currency_code="INR",
        )
        session.add(account)
        session.commit()
        session.refresh(account)
        return account.id


def create_expense(
    database_manager,
    account_id,
    category_id,
    amount,
    transaction_date,
    currency_code="INR",
):
    with database_manager.session() as session:
        transaction = Transaction(
            account_id=account_id,
            category_id=category_id,
            transaction_type="expense",
            direction="outflow",
            amount=Decimal(str(amount)),
            currency_code=currency_code,
            description="Test expense",
            transaction_date=transaction_date,
        )
        session.add(transaction)
        session.commit()


def test_create_budget(budget_repository):
    budget = budget_repository.create(
        name="Monthly Food",
        amount=10000,
        start_date=date(2026, 11, 1),
    )

    assert budget.name == "Monthly Food"
    assert budget.amount == Decimal("10000")
    assert budget.currency_code == "INR"
    assert budget.period_type == "monthly"
    assert budget.is_active is True


def test_create_category_budget(budget_repository, database_manager):
    category_id = create_expense_category(database_manager)

    budget = budget_repository.create(
        name="Food",
        amount=5000,
        start_date=date(2026, 11, 1),
        category_id=category_id,
    )

    assert budget.category_id == category_id


def test_create_yearly_budget(budget_repository):
    budget = budget_repository.create(
        name="Yearly Travel",
        amount=100000,
        start_date=date(2026, 1, 1),
        period_type="yearly",
        end_date=date(2026, 12, 31),
    )

    assert budget.period_type == "yearly"
    assert budget.end_date == date(2026, 12, 31)


def test_get_budget_by_id(budget_repository):
    created = budget_repository.create(
        name="Food",
        amount=5000,
        start_date=date(2026, 11, 1),
    )

    fetched = budget_repository.get_by_id(created.id)

    assert fetched is not None
    assert fetched.id == created.id


def test_get_nonexistent_budget(budget_repository):
    assert budget_repository.get_by_id("missing-id") is None


def test_list_budgets(budget_repository):
    budget_repository.create(
        name="Food",
        amount=5000,
        start_date=date(2026, 11, 1),
    )
    budget_repository.create(
        name="Travel",
        amount=10000,
        start_date=date(2026, 11, 1),
    )

    budgets = budget_repository.list_budgets()

    assert len(budgets) == 2


def test_list_active_budgets(budget_repository):
    active = budget_repository.create(
        name="Food",
        amount=5000,
        start_date=date(2026, 11, 1),
    )

    inactive = budget_repository.create(
        name="Travel",
        amount=10000,
        start_date=date(2026, 11, 1),
    )
    budget_repository.deactivate(inactive.id)

    budgets = budget_repository.list_budgets(active_only=True)

    assert len(budgets) == 1
    assert budgets[0].id == active.id


def test_list_budgets_by_category(budget_repository, database_manager):
    category_id = create_expense_category(database_manager)

    budget_repository.create(
        name="Food",
        amount=5000,
        start_date=date(2026, 11, 1),
        category_id=category_id,
    )
    budget_repository.create(
        name="Overall",
        amount=15000,
        start_date=date(2026, 11, 1),
    )

    budgets = budget_repository.list_budgets(
        category_id=category_id
    )

    assert len(budgets) == 1
    assert budgets[0].category_id == category_id


def test_update_budget(budget_repository):
    budget = budget_repository.create(
        name="Food",
        amount=5000,
        start_date=date(2026, 11, 1),
    )

    updated = budget_repository.update(
        budget.id,
        name="Monthly Food",
        amount=8000,
    )

    assert updated.name == "Monthly Food"
    assert updated.amount == Decimal("8000")


def test_update_budget_dates(budget_repository):
    budget = budget_repository.create(
        name="Food",
        amount=5000,
        start_date=date(2026, 11, 1),
    )

    updated = budget_repository.update(
        budget.id,
        end_date=date(2026, 11, 30),
    )

    assert updated.end_date == date(2026, 11, 30)


def test_deactivate_and_activate_budget(budget_repository):
    budget = budget_repository.create(
        name="Food",
        amount=5000,
        start_date=date(2026, 11, 1),
    )

    budget_repository.deactivate(budget.id)
    assert budget_repository.get_by_id(budget.id).is_active is False

    budget_repository.activate(budget.id)
    assert budget_repository.get_by_id(budget.id).is_active is True


def test_create_budget_rejects_invalid_amount(budget_repository):
    with pytest.raises(ValueError):
        budget_repository.create(
            name="Food",
            amount=0,
            start_date=date(2026, 11, 1),
        )


def test_create_budget_rejects_invalid_period(budget_repository):
    with pytest.raises(ValueError):
        budget_repository.create(
            name="Food",
            amount=5000,
            start_date=date(2026, 11, 1),
            period_type="weekly",
        )


def test_create_budget_rejects_invalid_date_range(budget_repository):
    with pytest.raises(ValueError):
        budget_repository.create(
            name="Food",
            amount=5000,
            start_date=date(2026, 11, 30),
            end_date=date(2026, 11, 1),
        )


def test_create_budget_rejects_income_category(
    budget_repository,
    database_manager,
):
    category_id = create_income_category(database_manager)

    with pytest.raises(ValueError):
        budget_repository.create(
            name="Salary Budget",
            amount=5000,
            start_date=date(2026, 11, 1),
            category_id=category_id,
        )


def test_create_budget_rejects_missing_category(budget_repository):
    with pytest.raises(ValueError):
        budget_repository.create(
            name="Food",
            amount=5000,
            start_date=date(2026, 11, 1),
            category_id="missing-category",
        )


def test_update_rejects_unknown_field(budget_repository):
    budget = budget_repository.create(
        name="Food",
        amount=5000,
        start_date=date(2026, 11, 1),
    )

    with pytest.raises(ValueError):
        budget_repository.update(
            budget.id,
            unknown_field="value",
        )


def test_update_rejects_invalid_amount(budget_repository):
    budget = budget_repository.create(
        name="Food",
        amount=5000,
        start_date=date(2026, 11, 1),
    )

    with pytest.raises(ValueError):
        budget_repository.update(
            budget.id,
            amount=-100,
        )


def test_spending_summary_calculates_remaining_amount(
    budget_repository,
    database_manager,
):
    category_id = create_expense_category(database_manager)
    account_id = create_account(database_manager)

    budget = budget_repository.create(
        name="Food",
        amount=10000,
        start_date=date(2026, 11, 1),
        category_id=category_id,
    )

    create_expense(
        database_manager,
        account_id,
        category_id,
        2500,
        datetime(2026, 11, 10, 10, tzinfo=timezone.utc),
    )
    create_expense(
        database_manager,
        account_id,
        category_id,
        1500,
        datetime(2026, 11, 15, 10, tzinfo=timezone.utc),
    )

    summary = budget_repository.get_spending_summary(
        budget.id,
        as_of=date(2026, 11, 30),
    )

    assert summary["spent"] == Decimal("4000")
    assert summary["remaining"] == Decimal("6000")
    assert summary["overspent"] == Decimal("0")
    assert summary["percentage_used"] == Decimal("40.00")
    assert summary["is_overspent"] is False


def test_spending_summary_detects_overspending(
    budget_repository,
    database_manager,
):
    category_id = create_expense_category(database_manager)
    account_id = create_account(database_manager)

    budget = budget_repository.create(
        name="Food",
        amount=3000,
        start_date=date(2026, 11, 1),
        category_id=category_id,
    )

    create_expense(
        database_manager,
        account_id,
        category_id,
        4500,
        datetime(2026, 11, 10, 10, tzinfo=timezone.utc),
    )

    summary = budget_repository.get_spending_summary(
        budget.id,
        as_of=date(2026, 11, 30),
    )

    assert summary["spent"] == Decimal("4500")
    assert summary["remaining"] == Decimal("0")
    assert summary["overspent"] == Decimal("1500")
    assert summary["is_overspent"] is True


def test_spending_summary_excludes_other_categories(
    budget_repository,
    database_manager,
):
    food_id = create_expense_category(database_manager)

    with database_manager.session() as session:
        transport = Category(
            name="Transport",
            category_type="expense",
        )
        session.add(transport)
        session.commit()
        session.refresh(transport)
        transport_id = transport.id

    account_id = create_account(database_manager)

    budget = budget_repository.create(
        name="Food",
        amount=5000,
        start_date=date(2026, 11, 1),
        category_id=food_id,
    )

    create_expense(
        database_manager,
        account_id,
        food_id,
        1000,
        datetime(2026, 11, 10, 10, tzinfo=timezone.utc),
    )
    create_expense(
        database_manager,
        account_id,
        transport_id,
        2000,
        datetime(2026, 11, 10, 11, tzinfo=timezone.utc),
    )

    summary = budget_repository.get_spending_summary(
        budget.id,
        as_of=date(2026, 11, 30),
    )

    assert summary["spent"] == Decimal("1000")


def test_spending_summary_excludes_transactions_outside_period(
    budget_repository,
    database_manager,
):
    category_id = create_expense_category(database_manager)
    account_id = create_account(database_manager)

    budget = budget_repository.create(
        name="Food",
        amount=5000,
        start_date=date(2026, 11, 1),
        end_date=date(2026, 11, 30),
        category_id=category_id,
    )

    create_expense(
        database_manager,
        account_id,
        category_id,
        1000,
        datetime(2026, 10, 31, 10, tzinfo=timezone.utc),
    )
    create_expense(
        database_manager,
        account_id,
        category_id,
        2000,
        datetime(2026, 11, 15, 10, tzinfo=timezone.utc),
    )
    create_expense(
        database_manager,
        account_id,
        category_id,
        3000,
        datetime(2026, 12, 1, 10, tzinfo=timezone.utc),
    )

    summary = budget_repository.get_spending_summary(
        budget.id,
        as_of=date(2026, 12, 31),
    )

    assert summary["spent"] == Decimal("2000")


def test_spending_summary_for_overall_budget(
    budget_repository,
    database_manager,
):
    category_id = create_expense_category(database_manager)
    account_id = create_account(database_manager)

    budget = budget_repository.create(
        name="All Expenses",
        amount=10000,
        start_date=date(2026, 11, 1),
    )

    create_expense(
        database_manager,
        account_id,
        category_id,
        2500,
        datetime(2026, 11, 10, 10, tzinfo=timezone.utc),
    )

    summary = budget_repository.get_spending_summary(
        budget.id,
        as_of=date(2026, 11, 30),
    )

    assert summary["spent"] == Decimal("2500")


def test_spending_summary_returns_none_for_missing_budget(
    budget_repository,
):
    assert budget_repository.get_spending_summary("missing-id") is None
