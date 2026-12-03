
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.core.encryption import generate_master_key
from app.core.key_manager import KeyManager
from app.core.database_manager import DatabaseManager
from app.core.migration_runner import upgrade_database

from app.models import (
    Account,
    Category,
    InvestmentAsset,
    Portfolio,
)

from app.repositories import (
    RecurringTransactionRepository,
    SavingsGoalRepository,
    DocumentRepository,
    InvestmentRepository,
    TaxRepository,
)


# ---------------------------------------------------------
# DATABASE FIXTURE
# ---------------------------------------------------------

@pytest.fixture
def database_manager(tmp_path):
    key_manager = KeyManager(idle_timeout_seconds=120)
    key_manager.unlock(generate_master_key())

    manager = DatabaseManager(
        key_manager,
        database_path=tmp_path / "test.db",
    )

    try:
        manager.open()
        upgrade_database(manager)
        yield manager
    finally:
        manager.lock()


# ---------------------------------------------------------
# BASE TEST DATA
# ---------------------------------------------------------

@pytest.fixture
def base_records(database_manager):
    with database_manager.session() as session:
        account = Account(
            name="Test Bank",
            account_type="bank",
            currency_code="INR",
            is_active=True,
        )

        category = Category(
            name="Salary",
            category_type="income",
            is_active=True,
        )

        expense_category = Category(
            name="Food",
            category_type="expense",
            is_active=True,
        )

        portfolio = Portfolio(
            name="Test Portfolio",
            currency_code="INR",
            status="active",
        )

        asset = InvestmentAsset(
            name="Test Equity",
            asset_type="stock",
            symbol="TEST",
            currency_code="INR",
            status="active",
        )

        session.add_all([
            account,
            category,
            expense_category,
            portfolio,
            asset,
        ])

        session.commit()

        return {
            "account_id": account.id,
            "income_category_id": category.id,
            "expense_category_id": expense_category.id,
            "portfolio_id": portfolio.id,
            "asset_id": asset.id,
        }


# ---------------------------------------------------------
# RECURRING TRANSACTION TESTS
# ---------------------------------------------------------

def test_recurring_transaction_create_and_execute(
    database_manager,
    base_records,
):
    repository = RecurringTransactionRepository(database_manager)

    recurring = repository.create(
        account_id=base_records["account_id"],
        transaction_type="income",
        amount=Decimal("50000"),
        description="Monthly salary",
        frequency="monthly",
        start_date=date(2026, 1, 1),
        category_id=base_records["income_category_id"],
    )

    assert recurring.amount == Decimal("50000")

    transaction = repository.record_execution(
        recurring.id,
        execution_date=date(2026, 1, 1),
    )

    assert transaction.transaction_type == "income"
    assert transaction.direction == "inflow"

    updated = repository.get_by_id(recurring.id)

    assert updated.last_execution_date == date(2026, 1, 1)
    assert updated.next_execution_date == date(2026, 2, 1)


def test_recurring_rejects_invalid_category(
    database_manager,
    base_records,
):
    repository = RecurringTransactionRepository(database_manager)

    with pytest.raises(ValueError):
        repository.create(
            account_id=base_records["account_id"],
            transaction_type="income",
            amount=100,
            description="Invalid category",
            frequency="monthly",
            start_date=date(2026, 1, 1),
            category_id=base_records["expense_category_id"],
        )


# ---------------------------------------------------------
# SAVINGS GOAL TESTS
# ---------------------------------------------------------

def test_savings_goal_contribution_and_withdrawal(
    database_manager,
    base_records,
):
    repository = SavingsGoalRepository(database_manager)

    goal = repository.create(
        name="Emergency Fund",
        target_amount=Decimal("100000"),
        linked_account_id=base_records["account_id"],
    )

    repository.add_contribution(
        goal.id,
        Decimal("25000"),
    )

    updated = repository.get_by_id(goal.id)

    assert updated.current_amount == Decimal("25000")

    repository.withdraw(
        goal.id,
        Decimal("5000"),
    )

    updated = repository.get_by_id(goal.id)

    assert updated.current_amount == Decimal("20000")


def test_savings_goal_cannot_exceed_target(
    database_manager,
    base_records,
):
    repository = SavingsGoalRepository(database_manager)

    goal = repository.create(
        name="Laptop",
        target_amount=Decimal("50000"),
    )

    with pytest.raises(ValueError):
        repository.add_contribution(
            goal.id,
            Decimal("60000"),
        )


# ---------------------------------------------------------
# DOCUMENT REPOSITORY TESTS
# ---------------------------------------------------------

def test_document_metadata_lifecycle(database_manager):
    repository = DocumentRepository(database_manager)

    document = repository.create(
        name="Insurance Policy",
        original_filename="policy.pdf",
        storage_key="documents/test-policy.enc",
        file_size_bytes=1024,
        mime_type="application/pdf",
        category="insurance",
        checksum_sha256="a" * 64,
    )

    assert document.status == "active"

    repository.archive(document.id)

    assert repository.get_by_id(document.id).status == "archived"

    repository.restore(document.id)

    assert repository.get_by_id(document.id).status == "active"

    repository.soft_delete(document.id)

    assert repository.get_by_id(document.id) is None


def test_document_rejects_invalid_checksum(database_manager):
    repository = DocumentRepository(database_manager)

    with pytest.raises(ValueError):
        repository.create(
            name="Test",
            original_filename="test.pdf",
            storage_key="documents/bad.enc",
            file_size_bytes=100,
            checksum_sha256="invalid",
        )


# ---------------------------------------------------------
# INVESTMENT REPOSITORY TESTS
# ---------------------------------------------------------

def test_investment_buy_and_sell(
    database_manager,
    base_records,
):
    repository = InvestmentRepository(database_manager)

    portfolio_id = base_records["portfolio_id"]
    asset_id = base_records["asset_id"]

    buy = repository.record_trade(
        portfolio_id=portfolio_id,
        asset_id=asset_id,
        transaction_type="buy",
        quantity=Decimal("10"),
        price_per_unit=Decimal("100"),
        transaction_date=datetime(
            2026, 1, 1, tzinfo=timezone.utc
        ),
    )

    assert buy.transaction_type == "buy"

    holdings = repository.list_holdings(portfolio_id)

    assert len(holdings) == 1
    assert holdings[0].quantity == Decimal("10")

    repository.record_trade(
        portfolio_id=portfolio_id,
        asset_id=asset_id,
        transaction_type="sell",
        quantity=Decimal("4"),
        price_per_unit=Decimal("120"),
        transaction_date=datetime(
            2026, 2, 1, tzinfo=timezone.utc
        ),
    )

    holdings = repository.list_holdings(portfolio_id)

    assert holdings[0].quantity == Decimal("6")


def test_investment_rejects_overselling(
    database_manager,
    base_records,
):
    repository = InvestmentRepository(database_manager)

    with pytest.raises(ValueError):
        repository.record_trade(
            portfolio_id=base_records["portfolio_id"],
            asset_id=base_records["asset_id"],
            transaction_type="sell",
            quantity=Decimal("1"),
            price_per_unit=Decimal("100"),
            transaction_date=datetime(
                2026, 1, 1, tzinfo=timezone.utc
            ),
        )


# ---------------------------------------------------------
# TAX REPOSITORY TESTS
# ---------------------------------------------------------

def test_tax_fifo_consumption(
    database_manager,
    base_records,
):
    investment_repository = InvestmentRepository(database_manager)
    tax_repository = TaxRepository(database_manager)

    portfolio_id = base_records["portfolio_id"]
    asset_id = base_records["asset_id"]

    first_buy = investment_repository.record_trade(
        portfolio_id=portfolio_id,
        asset_id=asset_id,
        transaction_type="buy",
        quantity=Decimal("5"),
        price_per_unit=Decimal("100"),
        transaction_date=datetime(
            2026, 1, 1, tzinfo=timezone.utc
        ),
    )

    second_buy = investment_repository.record_trade(
        portfolio_id=portfolio_id,
        asset_id=asset_id,
        transaction_type="buy",
        quantity=Decimal("5"),
        price_per_unit=Decimal("120"),
        transaction_date=datetime(
            2026, 2, 1, tzinfo=timezone.utc
        ),
    )

    tax_repository.create_tax_lot(
        portfolio_id=portfolio_id,
        asset_id=asset_id,
        purchase_date=date(2026, 1, 1),
        original_quantity=Decimal("5"),
        purchase_price_per_unit=Decimal("100"),
        source_transaction_id=first_buy.id,
    )

    tax_repository.create_tax_lot(
        portfolio_id=portfolio_id,
        asset_id=asset_id,
        purchase_date=date(2026, 2, 1),
        original_quantity=Decimal("5"),
        purchase_price_per_unit=Decimal("120"),
        source_transaction_id=second_buy.id,
    )

    sale = investment_repository.record_trade(
        portfolio_id=portfolio_id,
        asset_id=asset_id,
        transaction_type="sell",
        quantity=Decimal("7"),
        price_per_unit=Decimal("150"),
        transaction_date=datetime(
            2026, 3, 1, tzinfo=timezone.utc
        ),
    )

    records = tax_repository.consume_fifo(
        sale_transaction_id=sale.id,
        sale_date=date(2026, 3, 1),
        quantity=Decimal("7"),
        sale_price_per_unit=Decimal("150"),
    )

    assert len(records) == 2

    assert records[0].quantity_consumed == Decimal("5")
    assert records[1].quantity_consumed == Decimal("2")

    total_gain = sum(
        (record.realized_gain for record in records),
        Decimal("0"),
    )

    assert total_gain == Decimal("310")


def test_tax_sale_cannot_be_processed_twice(
    database_manager,
    base_records,
):
    investment_repository = InvestmentRepository(database_manager)
    tax_repository = TaxRepository(database_manager)

    portfolio_id = base_records["portfolio_id"]
    asset_id = base_records["asset_id"]

    buy = investment_repository.record_trade(
        portfolio_id=portfolio_id,
        asset_id=asset_id,
        transaction_type="buy",
        quantity=Decimal("2"),
        price_per_unit=Decimal("100"),
        transaction_date=datetime(
            2026, 1, 1, tzinfo=timezone.utc
        ),
    )

    tax_repository.create_tax_lot(
        portfolio_id=portfolio_id,
        asset_id=asset_id,
        purchase_date=date(2026, 1, 1),
        original_quantity=Decimal("2"),
        purchase_price_per_unit=Decimal("100"),
        source_transaction_id=buy.id,
    )

    sale = investment_repository.record_trade(
        portfolio_id=portfolio_id,
        asset_id=asset_id,
        transaction_type="sell",
        quantity=Decimal("1"),
        price_per_unit=Decimal("120"),
        transaction_date=datetime(
            2026, 2, 1, tzinfo=timezone.utc
        ),
    )

    tax_repository.consume_fifo(
        sale_transaction_id=sale.id,
        sale_date=date(2026, 2, 1),
        quantity=Decimal("1"),
        sale_price_per_unit=Decimal("120"),
    )

    with pytest.raises(ValueError):
        tax_repository.consume_fifo(
            sale_transaction_id=sale.id,
            sale_date=date(2026, 2, 1),
            quantity=Decimal("1"),
            sale_price_per_unit=Decimal("120"),
        )


def test_document_persists_wrapped_document_key(database_manager):
    repository = DocumentRepository(database_manager)

    wrapped_key = b"AEGISKEY1" + b"N" * 12 + b"E" * 48

    document = repository.create(
        name="Encrypted Identity Document",
        original_filename="identity.pdf",
        storage_key="documents/identity.enc",
        file_size_bytes=2048,
        wrapped_document_key=wrapped_key,
    )

    retrieved = repository.get_by_id(document.id)

    assert retrieved.wrapped_document_key == wrapped_key


def test_document_rejects_invalid_wrapped_key(database_manager):
    repository = DocumentRepository(database_manager)

    with pytest.raises(ValueError, match="Invalid wrapped document key"):
        repository.create(
            name="Invalid Document",
            original_filename="invalid.pdf",
            storage_key="documents/invalid.enc",
            file_size_bytes=1024,
            wrapped_document_key=b"short",
        )


def test_existing_document_can_have_no_wrapped_key(database_manager):
    repository = DocumentRepository(database_manager)

    document = repository.create(
        name="Legacy Document",
        original_filename="legacy.pdf",
        storage_key="documents/legacy.enc",
        file_size_bytes=1024,
    )

    assert document.wrapped_document_key is None