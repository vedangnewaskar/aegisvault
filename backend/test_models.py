
from datetime import datetime, timezone
from decimal import Decimal
from datetime import date
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Session

from app.models import Account, Transaction, Category, Budget
from app.models.base import Base
from sqlalchemy import MetaData

from app.models import (
    Account,
    Transaction,
    Category,
    Budget,
    RecurringTransaction,
    SavingsGoal,
    Document,
    Portfolio,
    InvestmentHolding,
    InvestmentTransaction,
    Dividend,
    MarketPriceHistory,
    TaxLot,
    TaxLotConsumption,
    TaxRuleVersion,
)
from app.models import InvestmentAsset
from app.models.document_extracted_record import DocumentExtractedRecord


# Enable foreign-key enforcement for all SQLite test engines.
@event.listens_for(Engine, "connect")
def enable_foreign_keys(connection, record):
    connection.execute("PRAGMA foreign_keys=ON")


# --------------------------------------------------
# Base model tests
# --------------------------------------------------

def test_base_is_declarative_base():
    assert issubclass(Base, DeclarativeBase)


def test_base_has_metadata():
    assert isinstance(Base.metadata, MetaData)


def test_base_has_naming_convention():
    convention = Base.metadata.naming_convention

    assert convention["pk"] == "pk_%(table_name)s"
    assert convention["fk"] == (
        "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s"
    )


# --------------------------------------------------
# Account model tests
# --------------------------------------------------

def test_account_table_is_registered():
    assert "accounts" in Base.metadata.tables


def test_account_creation():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        account = Account(
            name="My Savings",
            account_type="savings",
            institution="Test Bank",
        )

        session.add(account)
        session.commit()

        saved_account = session.get(Account, account.id)

        assert saved_account.name == "My Savings"
        assert saved_account.account_type == "savings"
        assert saved_account.currency_code == "INR"
        assert saved_account.is_active is True
        assert saved_account.id is not None

    engine.dispose()


def test_account_rejects_invalid_account_type():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        account = Account(
            name="Invalid Account",
            account_type="unknown",
        )

        session.add(account)

        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()


# --------------------------------------------------
# Transaction model tests
# --------------------------------------------------

def test_transaction_creation():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        account = Account(
            name="Savings",
            account_type="savings",
        )

        session.add(account)
        session.commit()

        transaction = Transaction(
            account_id=account.id,
            transaction_type="expense",
            direction="outflow",
            amount=Decimal("1250.50"),
            currency_code="INR",
            description="Groceries",
            transaction_date=datetime.now(timezone.utc),
        )

        session.add(transaction)
        session.commit()

        saved = session.get(Transaction, transaction.id)

        assert saved.amount == Decimal("1250.5000")
        assert saved.account_id == account.id
        assert saved.transaction_type == "expense"
        assert saved.direction == "outflow"

    engine.dispose()


def test_transaction_rejects_negative_amount():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        account = Account(
            name="Savings",
            account_type="savings",
        )

        session.add(account)
        session.commit()

        transaction = Transaction(
            account_id=account.id,
            transaction_type="expense",
            direction="outflow",
            amount=Decimal("-500"),
            transaction_date=datetime.now(timezone.utc),
        )

        session.add(transaction)

        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()


def test_transaction_requires_valid_account():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        transaction = Transaction(
            account_id="nonexistent-account",
            transaction_type="income",
            direction="inflow",
            amount=Decimal("5000"),
            transaction_date=datetime.now(timezone.utc),
        )

        session.add(transaction)

        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()



# --------------------------------------------------
# Category model tests
# --------------------------------------------------

def test_category_table_is_registered():
    assert "categories" in Base.metadata.tables


def test_category_creation():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        category = Category(
            name="Food",
            category_type="expense",
            description="Food-related expenses",
        )

        session.add(category)
        session.commit()

        saved = session.get(Category, category.id)

        assert saved.name == "Food"
        assert saved.category_type == "expense"
        assert saved.is_active is True
        assert saved.id is not None

    engine.dispose()


def test_category_rejects_invalid_type():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        category = Category(
            name="Invalid",
            category_type="investment",
        )

        session.add(category)

        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()


def test_category_rejects_duplicate_name_and_type():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        session.add_all([
            Category(name="Food", category_type="expense"),
            Category(name="Food", category_type="expense"),
        ])

        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()


def test_same_category_name_allowed_for_different_types():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        session.add_all([
            Category(name="Other", category_type="income"),
            Category(name="Other", category_type="expense"),
        ])

        session.commit()

        assert session.query(Category).count() == 2

    engine.dispose()


def test_category_supports_subcategories():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        parent = Category(
            name="Food",
            category_type="expense",
        )

        session.add(parent)
        session.commit()

        child = Category(
            name="Groceries",
            category_type="expense",
            parent_id=parent.id,
        )

        session.add(child)
        session.commit()

        saved = session.get(Category, child.id)

        assert saved.parent_id == parent.id

    engine.dispose()


def test_category_rejects_nonexistent_parent():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        category = Category(
            name="Groceries",
            category_type="expense",
            parent_id="nonexistent-category",
        )

        session.add(category)

        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()



# --------------------------------------------------
# Budget model tests
# --------------------------------------------------

def test_budget_table_is_registered():
    assert "budgets" in Base.metadata.tables


def test_budget_creation():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        budget = Budget(
            name="Monthly Food Budget",
            amount=Decimal("10000"),
            period_type="monthly",
            start_date=date(2026, 11, 1),
        )

        session.add(budget)
        session.commit()

        saved = session.get(Budget, budget.id)

        assert saved.name == "Monthly Food Budget"
        assert saved.amount == Decimal("10000.0000")
        assert saved.currency_code == "INR"
        assert saved.period_type == "monthly"
        assert saved.is_active is True
        assert saved.category_id is None

    engine.dispose()


def test_budget_supports_category():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        category = Category(
            name="Food",
            category_type="expense",
        )

        session.add(category)
        session.commit()

        budget = Budget(
            name="Food Budget",
            category_id=category.id,
            amount=Decimal("5000"),
            period_type="monthly",
            start_date=date(2026, 11, 1),
        )

        session.add(budget)
        session.commit()

        saved = session.get(Budget, budget.id)

        assert saved.category_id == category.id

    engine.dispose()


def test_budget_rejects_zero_amount():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        budget = Budget(
            name="Invalid Budget",
            amount=Decimal("0"),
            start_date=date(2026, 11, 1),
        )

        session.add(budget)

        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()


def test_budget_rejects_negative_amount():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        budget = Budget(
            name="Invalid Budget",
            amount=Decimal("-100"),
            start_date=date(2026, 11, 1),
        )

        session.add(budget)

        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()


def test_budget_rejects_invalid_period():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        budget = Budget(
            name="Invalid Period",
            amount=Decimal("5000"),
            period_type="weekly",
            start_date=date(2026, 11, 1),
        )

        session.add(budget)

        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()


def test_budget_rejects_invalid_date_range():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        budget = Budget(
            name="Invalid Dates",
            amount=Decimal("5000"),
            start_date=date(2026, 11, 30),
            end_date=date(2026, 11, 1),
        )

        session.add(budget)

        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()


def test_budget_rejects_nonexistent_category():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        budget = Budget(
            name="Invalid Category Budget",
            category_id="nonexistent-category",
            amount=Decimal("5000"),
            start_date=date(2026, 11, 1),
        )

        session.add(budget)

        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()


# --------------------------------------------------
# Recurring Transaction model tests
# --------------------------------------------------

def test_recurring_transaction_table_is_registered():
    assert "recurring_transactions" in Base.metadata.tables


def test_recurring_transaction_creation():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        account = Account(
            name="Savings",
            account_type="savings",
        )
        session.add(account)
        session.commit()

        recurring = RecurringTransaction(
            account_id=account.id,
            transaction_type="expense",
            amount=Decimal("15000"),
            description="Monthly Rent",
            frequency="monthly",
            start_date=date(2026, 11, 1),
            next_execution_date=date(2026, 12, 1),
        )

        session.add(recurring)
        session.commit()

        saved = session.get(RecurringTransaction, recurring.id)

        assert saved.description == "Monthly Rent"
        assert saved.amount == Decimal("15000.0000")
        assert saved.frequency == "monthly"
        assert saved.currency_code == "INR"
        assert saved.is_active is True
        assert saved.last_execution_date is None

    engine.dispose()


def test_recurring_transaction_supports_category():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        account = Account(
            name="Savings",
            account_type="savings",
        )
        category = Category(
            name="Rent",
            category_type="expense",
        )

        session.add_all([account, category])
        session.commit()

        recurring = RecurringTransaction(
            account_id=account.id,
            category_id=category.id,
            transaction_type="expense",
            amount=Decimal("15000"),
            description="Monthly Rent",
            frequency="monthly",
            start_date=date(2026, 11, 1),
            next_execution_date=date(2026, 12, 1),
        )

        session.add(recurring)
        session.commit()

        assert recurring.category_id == category.id

    engine.dispose()


def test_recurring_transaction_rejects_invalid_type():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        account = Account(
            name="Savings",
            account_type="savings",
        )
        session.add(account)
        session.commit()

        recurring = RecurringTransaction(
            account_id=account.id,
            transaction_type="transfer",
            amount=Decimal("1000"),
            description="Invalid",
            frequency="monthly",
            start_date=date(2026, 11, 1),
            next_execution_date=date(2026, 12, 1),
        )

        session.add(recurring)

        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()


def test_recurring_transaction_rejects_invalid_frequency():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        account = Account(
            name="Savings",
            account_type="savings",
        )
        session.add(account)
        session.commit()

        recurring = RecurringTransaction(
            account_id=account.id,
            transaction_type="expense",
            amount=Decimal("1000"),
            description="Invalid",
            frequency="hourly",
            start_date=date(2026, 11, 1),
            next_execution_date=date(2026, 11, 2),
        )

        session.add(recurring)

        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()


def test_recurring_transaction_rejects_nonpositive_amount():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        account = Account(
            name="Savings",
            account_type="savings",
        )
        session.add(account)
        session.commit()

        recurring = RecurringTransaction(
            account_id=account.id,
            transaction_type="expense",
            amount=Decimal("-500"),
            description="Invalid",
            frequency="monthly",
            start_date=date(2026, 11, 1),
            next_execution_date=date(2026, 12, 1),
        )

        session.add(recurring)

        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()


def test_recurring_transaction_rejects_invalid_date_range():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        account = Account(
            name="Savings",
            account_type="savings",
        )
        session.add(account)
        session.commit()

        recurring = RecurringTransaction(
            account_id=account.id,
            transaction_type="expense",
            amount=Decimal("1000"),
            description="Invalid dates",
            frequency="monthly",
            start_date=date(2026, 12, 1),
            end_date=date(2026, 11, 1),
            next_execution_date=date(2026, 12, 1),
        )

        session.add(recurring)

        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()


def test_custom_frequency_requires_interval():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        account = Account(
            name="Savings",
            account_type="savings",
        )
        session.add(account)
        session.commit()

        recurring = RecurringTransaction(
            account_id=account.id,
            transaction_type="expense",
            amount=Decimal("1000"),
            description="Custom schedule",
            frequency="custom",
            start_date=date(2026, 11, 1),
            next_execution_date=date(2026, 11, 10),
        )

        session.add(recurring)

        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()


def test_custom_frequency_accepts_valid_interval():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        account = Account(
            name="Savings",
            account_type="savings",
        )
        session.add(account)
        session.commit()

        recurring = RecurringTransaction(
            account_id=account.id,
            transaction_type="expense",
            amount=Decimal("1000"),
            description="Every 10 days",
            frequency="custom",
            custom_interval_days=10,
            start_date=date(2026, 11, 1),
            next_execution_date=date(2026, 11, 11),
        )

        session.add(recurring)
        session.commit()

        assert recurring.custom_interval_days == 10

    engine.dispose()


# --------------------------------------------------
# Savings Goal model tests
# --------------------------------------------------

def test_savings_goal_table_is_registered():
    assert "savings_goals" in Base.metadata.tables


def test_savings_goal_creation():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        goal = SavingsGoal(
            name="Buy a Car",
            description="Save for a new car",
            target_amount=Decimal("1000000"),
            current_amount=Decimal("250000"),
            target_date=date(2027, 12, 31),
        )

        session.add(goal)
        session.commit()

        saved = session.get(SavingsGoal, goal.id)

        assert saved.name == "Buy a Car"
        assert saved.target_amount == Decimal("1000000.0000")
        assert saved.current_amount == Decimal("250000.0000")
        assert saved.currency_code == "INR"
        assert saved.status == "active"

    engine.dispose()


def test_savings_goal_defaults_to_zero_saved():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        goal = SavingsGoal(
            name="Emergency Fund",
            target_amount=Decimal("100000"),
        )

        session.add(goal)
        session.commit()

        assert goal.current_amount == Decimal("0.0000")

    engine.dispose()


def test_savings_goal_supports_linked_account():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        account = Account(
            name="Savings Account",
            account_type="savings",
        )

        session.add(account)
        session.commit()

        goal = SavingsGoal(
            name="Vacation",
            target_amount=Decimal("50000"),
            linked_account_id=account.id,
        )

        session.add(goal)
        session.commit()

        assert goal.linked_account_id == account.id

    engine.dispose()


def test_savings_goal_rejects_zero_target():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        goal = SavingsGoal(
            name="Invalid Goal",
            target_amount=Decimal("0"),
        )

        session.add(goal)

        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()


def test_savings_goal_rejects_negative_target():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        goal = SavingsGoal(
            name="Invalid Goal",
            target_amount=Decimal("-1000"),
        )

        session.add(goal)

        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()


def test_savings_goal_rejects_negative_current_amount():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        goal = SavingsGoal(
            name="Invalid Goal",
            target_amount=Decimal("10000"),
            current_amount=Decimal("-500"),
        )

        session.add(goal)

        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()


def test_savings_goal_rejects_amount_above_target():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        goal = SavingsGoal(
            name="Invalid Goal",
            target_amount=Decimal("10000"),
            current_amount=Decimal("12000"),
        )

        session.add(goal)

        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()


def test_savings_goal_rejects_invalid_status():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        goal = SavingsGoal(
            name="Invalid Goal",
            target_amount=Decimal("10000"),
            status="cancelled",
        )

        session.add(goal)

        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()


def test_savings_goal_rejects_nonexistent_account():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        goal = SavingsGoal(
            name="Invalid Goal",
            target_amount=Decimal("10000"),
            linked_account_id="nonexistent-account",
        )

        session.add(goal)

        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()



def test_document_table_is_registered():
    assert "documents" in Base.metadata.tables


def test_document_creation():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        document = Document(
            name="Passport",
            original_filename="passport.pdf",
            storage_key="documents/abc123.aegis",
            file_size_bytes=2048,
            mime_type="application/pdf",
            category="Identity",
            checksum_sha256="a" * 64,
        )

        session.add(document)
        session.commit()

        saved = session.query(Document).first()

        assert saved.name == "Passport"
        assert saved.original_filename == "passport.pdf"
        assert saved.file_size_bytes == 2048
        assert saved.encryption_format == "AEGISDOC1"
        assert saved.version == 1
        assert saved.status == "active"


def test_document_supports_expiry_date():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        document = Document(
            name="Insurance",
            original_filename="insurance.pdf",
            storage_key="documents/insurance.aegis",
            file_size_bytes=1024,
            expiry_date=date(2030, 12, 31),
        )

        session.add(document)
        session.commit()

        saved = session.query(Document).first()
        assert saved.expiry_date == date(2030, 12, 31)


def test_document_rejects_zero_file_size():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        document = Document(
            name="Empty",
            original_filename="empty.pdf",
            storage_key="documents/empty.aegis",
            file_size_bytes=0,
        )

        session.add(document)

        with pytest.raises(IntegrityError):
            session.commit()


def test_document_rejects_negative_file_size():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        document = Document(
            name="Invalid",
            original_filename="invalid.pdf",
            storage_key="documents/invalid.aegis",
            file_size_bytes=-100,
        )

        session.add(document)

        with pytest.raises(IntegrityError):
            session.commit()


def test_document_rejects_invalid_version():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        document = Document(
            name="Invalid",
            original_filename="invalid.pdf",
            storage_key="documents/version.aegis",
            file_size_bytes=100,
            version=0,
        )

        session.add(document)

        with pytest.raises(IntegrityError):
            session.commit()


def test_document_rejects_invalid_status():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        document = Document(
            name="Invalid",
            original_filename="invalid.pdf",
            storage_key="documents/status.aegis",
            file_size_bytes=100,
            status="unknown",
        )

        session.add(document)

        with pytest.raises(IntegrityError):
            session.commit()


def test_document_storage_key_must_be_unique():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        first = Document(
            name="First",
            original_filename="first.pdf",
            storage_key="documents/shared.aegis",
            file_size_bytes=100,
        )

        second = Document(
            name="Second",
            original_filename="second.pdf",
            storage_key="documents/shared.aegis",
            file_size_bytes=200,
        )

        session.add(first)
        session.commit()

        session.add(second)

        with pytest.raises(IntegrityError):
            session.commit()


def test_portfolio_table_is_registered():
    assert "portfolios" in Base.metadata.tables


def test_portfolio_creation():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(
            name="Long-term Investments",
            description="Retirement and wealth creation",
        )

        session.add(portfolio)
        session.commit()

        saved = session.query(Portfolio).first()

        assert saved.name == "Long-term Investments"
        assert saved.description == "Retirement and wealth creation"
        assert saved.currency_code == "INR"
        assert saved.status == "active"


def test_portfolio_defaults():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Trading")
        session.add(portfolio)
        session.commit()

        saved = session.query(Portfolio).first()

        assert saved.currency_code == "INR"
        assert saved.status == "active"
        assert saved.created_at is not None
        assert saved.updated_at is not None


def test_portfolio_rejects_invalid_status():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(
            name="Invalid",
            status="unknown",
        )
        session.add(portfolio)

        with pytest.raises(IntegrityError):
            session.commit()


def test_portfolio_name_must_be_unique():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        first = Portfolio(name="Retirement")
        second = Portfolio(name="Retirement")

        session.add(first)
        session.commit()

        session.add(second)

        with pytest.raises(IntegrityError):
            session.commit()


def test_investment_asset_table_is_registered():
    assert "investment_assets" in Base.metadata.tables


def test_investment_asset_creation():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        asset = InvestmentAsset(
            name="Reliance Industries",
            asset_type="stock",
            symbol="RELIANCE",
            isin="INE002A01018",
            exchange="NSE",
        )

        session.add(asset)
        session.commit()

        saved = session.query(InvestmentAsset).first()

        assert saved.name == "Reliance Industries"
        assert saved.asset_type == "stock"
        assert saved.symbol == "RELIANCE"
        assert saved.isin == "INE002A01018"
        assert saved.exchange == "NSE"
        assert saved.currency_code == "INR"
        assert saved.status == "active"


def test_investment_asset_defaults():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        asset = InvestmentAsset(
            name="Gold",
            asset_type="gold",
        )

        session.add(asset)
        session.commit()

        saved = session.query(InvestmentAsset).first()

        assert saved.currency_code == "INR"
        assert saved.status == "active"
        assert saved.created_at is not None
        assert saved.updated_at is not None


def test_investment_asset_supports_mutual_funds():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        asset = InvestmentAsset(
            name="Nifty 50 Index Fund",
            asset_type="mutual_fund",
            isin="INF123A01010",
        )

        session.add(asset)
        session.commit()

        saved = session.query(InvestmentAsset).first()

        assert saved.asset_type == "mutual_fund"
        assert saved.isin == "INF123A01010"


def test_investment_asset_rejects_invalid_type():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        asset = InvestmentAsset(
            name="Invalid Asset",
            asset_type="cryptocurrency",
        )

        session.add(asset)

        with pytest.raises(IntegrityError):
            session.commit()


def test_investment_asset_rejects_invalid_status():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        asset = InvestmentAsset(
            name="Invalid Asset",
            asset_type="stock",
            status="deleted",
        )

        session.add(asset)

        with pytest.raises(IntegrityError):
            session.commit()

def test_investment_holding_table_is_registered():
    assert "investment_holdings" in Base.metadata.tables


def test_investment_holding_creation():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Long-term")
        asset = InvestmentAsset(
            name="Reliance Industries",
            asset_type="stock",
            symbol="RELIANCE",
        )

        session.add_all([portfolio, asset])
        session.commit()

        holding = InvestmentHolding(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            quantity=Decimal("10"),
            average_cost_per_unit=Decimal("1250.50"),
        )

        session.add(holding)
        session.commit()

        saved = session.query(InvestmentHolding).first()

        assert saved.quantity == Decimal("10.00000000")
        assert saved.average_cost_per_unit == Decimal("1250.5000")
        assert saved.currency_code == "INR"


def test_investment_holding_rejects_zero_quantity():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Test")
        asset = InvestmentAsset(name="Gold", asset_type="gold")
        session.add_all([portfolio, asset])
        session.commit()

        holding = InvestmentHolding(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            quantity=Decimal("0"),
            average_cost_per_unit=Decimal("100"),
        )
        session.add(holding)

        with pytest.raises(IntegrityError):
            session.commit()


def test_investment_holding_rejects_negative_cost():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Test")
        asset = InvestmentAsset(name="Gold", asset_type="gold")
        session.add_all([portfolio, asset])
        session.commit()

        holding = InvestmentHolding(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            quantity=Decimal("2"),
            average_cost_per_unit=Decimal("-10"),
        )
        session.add(holding)

        with pytest.raises(IntegrityError):
            session.commit()


def test_portfolio_cannot_have_duplicate_asset_holding():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Test")
        asset = InvestmentAsset(name="Gold", asset_type="gold")
        session.add_all([portfolio, asset])
        session.commit()

        first = InvestmentHolding(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            quantity=Decimal("2"),
            average_cost_per_unit=Decimal("100"),
        )
        session.add(first)
        session.commit()

        second = InvestmentHolding(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            quantity=Decimal("3"),
            average_cost_per_unit=Decimal("110"),
        )
        session.add(second)

        with pytest.raises(IntegrityError):
            session.commit()


def test_investment_holding_rejects_nonexistent_portfolio():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        asset = InvestmentAsset(name="Gold", asset_type="gold")
        session.add(asset)
        session.commit()

        holding = InvestmentHolding(
            portfolio_id="nonexistent-portfolio",
            asset_id=asset.id,
            quantity=Decimal("1"),
            average_cost_per_unit=Decimal("100"),
        )
        session.add(holding)

        with pytest.raises(IntegrityError):
            session.commit()


def test_investment_transaction_table_is_registered():
    assert "investment_transactions" in Base.metadata.tables


def test_investment_transaction_creation():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Long-term")
        asset = InvestmentAsset(
            name="Reliance Industries",
            asset_type="stock",
        )

        session.add_all([portfolio, asset])
        session.commit()

        transaction = InvestmentTransaction(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            transaction_type="buy",
            quantity=Decimal("10"),
            price_per_unit=Decimal("1250.50"),
            brokerage=Decimal("20"),
            other_charges=Decimal("5"),
            transaction_date=datetime(
                2026, 1, 15, tzinfo=timezone.utc
            ),
        )

        session.add(transaction)
        session.commit()

        saved = session.query(InvestmentTransaction).first()

        assert saved.transaction_type == "buy"
        assert saved.quantity == Decimal("10.00000000")
        assert saved.price_per_unit == Decimal("1250.5000")
        assert saved.brokerage == Decimal("20.0000")
        assert saved.other_charges == Decimal("5.0000")
        assert saved.currency_code == "INR"


def test_investment_transaction_supports_sell():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Trading")
        asset = InvestmentAsset(name="TCS", asset_type="stock")
        session.add_all([portfolio, asset])
        session.commit()

        transaction = InvestmentTransaction(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            transaction_type="sell",
            quantity=Decimal("5"),
            price_per_unit=Decimal("3500"),
            transaction_date=datetime.now(timezone.utc),
        )

        session.add(transaction)
        session.commit()

        saved = session.query(InvestmentTransaction).first()
        assert saved.transaction_type == "sell"


def test_investment_transaction_defaults_charges_to_zero():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Test")
        asset = InvestmentAsset(name="Gold", asset_type="gold")
        session.add_all([portfolio, asset])
        session.commit()

        transaction = InvestmentTransaction(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            transaction_type="buy",
            quantity=Decimal("2"),
            price_per_unit=Decimal("7000"),
            transaction_date=datetime.now(timezone.utc),
        )

        session.add(transaction)
        session.commit()

        saved = session.query(InvestmentTransaction).first()

        assert saved.brokerage == Decimal("0.0000")
        assert saved.other_charges == Decimal("0.0000")


def test_investment_transaction_rejects_invalid_type():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Test")
        asset = InvestmentAsset(name="Gold", asset_type="gold")
        session.add_all([portfolio, asset])
        session.commit()

        transaction = InvestmentTransaction(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            transaction_type="transfer",
            quantity=Decimal("1"),
            price_per_unit=Decimal("100"),
            transaction_date=datetime.now(timezone.utc),
        )

        session.add(transaction)

        with pytest.raises(IntegrityError):
            session.commit()


def test_investment_transaction_rejects_zero_quantity():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Test")
        asset = InvestmentAsset(name="Gold", asset_type="gold")
        session.add_all([portfolio, asset])
        session.commit()

        transaction = InvestmentTransaction(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            transaction_type="buy",
            quantity=Decimal("0"),
            price_per_unit=Decimal("100"),
            transaction_date=datetime.now(timezone.utc),
        )

        session.add(transaction)

        with pytest.raises(IntegrityError):
            session.commit()


def test_investment_transaction_rejects_negative_price():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Test")
        asset = InvestmentAsset(name="Gold", asset_type="gold")
        session.add_all([portfolio, asset])
        session.commit()

        transaction = InvestmentTransaction(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            transaction_type="buy",
            quantity=Decimal("1"),
            price_per_unit=Decimal("-100"),
            transaction_date=datetime.now(timezone.utc),
        )

        session.add(transaction)

        with pytest.raises(IntegrityError):
            session.commit()


def test_investment_transaction_rejects_negative_charges():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Test")
        asset = InvestmentAsset(name="Gold", asset_type="gold")
        session.add_all([portfolio, asset])
        session.commit()

        transaction = InvestmentTransaction(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            transaction_type="buy",
            quantity=Decimal("1"),
            price_per_unit=Decimal("100"),
            brokerage=Decimal("-5"),
            transaction_date=datetime.now(timezone.utc),
        )

        session.add(transaction)

        with pytest.raises(IntegrityError):
            session.commit()


def test_investment_transaction_rejects_nonexistent_portfolio():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        asset = InvestmentAsset(name="Gold", asset_type="gold")
        session.add(asset)
        session.commit()

        transaction = InvestmentTransaction(
            portfolio_id="missing-portfolio",
            asset_id=asset.id,
            transaction_type="buy",
            quantity=Decimal("1"),
            price_per_unit=Decimal("100"),
            transaction_date=datetime.now(timezone.utc),
        )

        session.add(transaction)

        with pytest.raises(IntegrityError):
            session.commit()


def test_dividend_table_is_registered():
    assert "dividends" in Base.metadata.tables


def test_dividend_creation():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Income Portfolio")
        asset = InvestmentAsset(
            name="Reliance Industries",
            asset_type="stock",
        )

        session.add_all([portfolio, asset])
        session.commit()

        dividend = Dividend(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            dividend_type="final",
            amount_per_unit=Decimal("10"),
            units_held=Decimal("20"),
            total_amount=Decimal("200"),
            tds_amount=Decimal("20"),
            declaration_date=date(2026, 1, 1),
            record_date=date(2026, 1, 10),
            payment_date=date(2026, 1, 20),
        )

        session.add(dividend)
        session.commit()

        saved = session.query(Dividend).first()

        assert saved.dividend_type == "final"
        assert saved.amount_per_unit == Decimal("10.0000")
        assert saved.units_held == Decimal("20.00000000")
        assert saved.total_amount == Decimal("200.0000")
        assert saved.tds_amount == Decimal("20.0000")
        assert saved.currency_code == "INR"


def test_dividend_defaults():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Test")
        asset = InvestmentAsset(name="TCS", asset_type="stock")
        session.add_all([portfolio, asset])
        session.commit()

        dividend = Dividend(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            amount_per_unit=Decimal("5"),
            units_held=Decimal("10"),
            total_amount=Decimal("50"),
        )

        session.add(dividend)
        session.commit()

        saved = session.query(Dividend).first()

        assert saved.dividend_type == "regular"
        assert saved.tds_amount == Decimal("0.0000")
        assert saved.currency_code == "INR"


def test_dividend_rejects_invalid_type():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Test")
        asset = InvestmentAsset(name="TCS", asset_type="stock")
        session.add_all([portfolio, asset])
        session.commit()

        dividend = Dividend(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            dividend_type="unknown",
            amount_per_unit=Decimal("5"),
            units_held=Decimal("10"),
            total_amount=Decimal("50"),
        )

        session.add(dividend)

        with pytest.raises(IntegrityError):
            session.commit()


def test_dividend_rejects_zero_units():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Test")
        asset = InvestmentAsset(name="TCS", asset_type="stock")
        session.add_all([portfolio, asset])
        session.commit()

        dividend = Dividend(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            amount_per_unit=Decimal("5"),
            units_held=Decimal("0"),
            total_amount=Decimal("50"),
        )

        session.add(dividend)

        with pytest.raises(IntegrityError):
            session.commit()


def test_dividend_rejects_negative_amount():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Test")
        asset = InvestmentAsset(name="TCS", asset_type="stock")
        session.add_all([portfolio, asset])
        session.commit()

        dividend = Dividend(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            amount_per_unit=Decimal("-5"),
            units_held=Decimal("10"),
            total_amount=Decimal("50"),
        )

        session.add(dividend)

        with pytest.raises(IntegrityError):
            session.commit()


def test_dividend_rejects_tds_above_total():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Test")
        asset = InvestmentAsset(name="TCS", asset_type="stock")
        session.add_all([portfolio, asset])
        session.commit()

        dividend = Dividend(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            amount_per_unit=Decimal("5"),
            units_held=Decimal("10"),
            total_amount=Decimal("50"),
            tds_amount=Decimal("60"),
        )

        session.add(dividend)

        with pytest.raises(IntegrityError):
            session.commit()


def test_dividend_rejects_negative_tds():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Test")
        asset = InvestmentAsset(name="TCS", asset_type="stock")
        session.add_all([portfolio, asset])
        session.commit()

        dividend = Dividend(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            amount_per_unit=Decimal("5"),
            units_held=Decimal("10"),
            total_amount=Decimal("50"),
            tds_amount=Decimal("-1"),
        )

        session.add(dividend)

        with pytest.raises(IntegrityError):
            session.commit()


def test_market_price_history_table_is_registered():
    assert "market_price_history" in Base.metadata.tables


def test_market_price_history_creation():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        asset = InvestmentAsset(
            name="Reliance Industries",
            asset_type="stock",
            symbol="RELIANCE",
        )
        session.add(asset)
        session.commit()

        price = MarketPriceHistory(
            asset_id=asset.id,
            price_date=date(2026, 11, 27),
            price_type="ohlc",
            open_price=Decimal("1450"),
            high_price=Decimal("1480"),
            low_price=Decimal("1440"),
            close_price=Decimal("1470"),
            adjusted_close_price=Decimal("1468"),
            volume=Decimal("150000"),
            data_source="manual_test",
        )

        session.add(price)
        session.commit()

        saved = session.query(MarketPriceHistory).first()

        assert saved.asset_id == asset.id
        assert saved.price_type == "ohlc"
        assert saved.close_price == Decimal("1470.0000")
        assert saved.open_price == Decimal("1450.0000")
        assert saved.currency_code == "INR"
        assert saved.price_unit == "per_unit"
        assert saved.data_source == "manual_test"


def test_market_price_history_nav_record():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        asset = InvestmentAsset(
            name="Example Mutual Fund",
            asset_type="mutual_fund",
        )
        session.add(asset)
        session.commit()

        price = MarketPriceHistory(
            asset_id=asset.id,
            price_date=date(2026, 11, 27),
            price_type="nav",
            close_price=Decimal("125.4567"),
            data_source="manual_test",
        )

        session.add(price)
        session.commit()

        saved = session.query(MarketPriceHistory).first()

        assert saved.price_type == "nav"
        assert saved.close_price == Decimal("125.4567")
        assert saved.open_price is None
        assert saved.high_price is None
        assert saved.low_price is None


def test_market_price_history_rejects_invalid_type():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        asset = InvestmentAsset(name="Test Stock", asset_type="stock")
        session.add(asset)
        session.commit()

        price = MarketPriceHistory(
            asset_id=asset.id,
            price_date=date(2026, 11, 27),
            price_type="invalid",
            close_price=Decimal("100"),
        )
        session.add(price)

        with pytest.raises(IntegrityError):
            session.commit()


def test_market_price_history_rejects_zero_close_price():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        asset = InvestmentAsset(name="Test Stock", asset_type="stock")
        session.add(asset)
        session.commit()

        price = MarketPriceHistory(
            asset_id=asset.id,
            price_date=date(2026, 11, 27),
            price_type="ohlc",
            close_price=Decimal("0"),
        )
        session.add(price)

        with pytest.raises(IntegrityError):
            session.commit()


def test_market_price_history_rejects_invalid_high_low():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        asset = InvestmentAsset(name="Test Stock", asset_type="stock")
        session.add(asset)
        session.commit()

        price = MarketPriceHistory(
            asset_id=asset.id,
            price_date=date(2026, 11, 27),
            price_type="ohlc",
            high_price=Decimal("90"),
            low_price=Decimal("100"),
            close_price=Decimal("95"),
        )
        session.add(price)

        with pytest.raises(IntegrityError):
            session.commit()


def test_market_price_history_rejects_negative_volume():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        asset = InvestmentAsset(name="Test Stock", asset_type="stock")
        session.add(asset)
        session.commit()

        price = MarketPriceHistory(
            asset_id=asset.id,
            price_date=date(2026, 11, 27),
            price_type="ohlc",
            close_price=Decimal("100"),
            volume=Decimal("-1"),
        )
        session.add(price)

        with pytest.raises(IntegrityError):
            session.commit()


def test_market_price_history_rejects_duplicate_source_record():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        asset = InvestmentAsset(name="Test Stock", asset_type="stock")
        session.add(asset)
        session.commit()

        first = MarketPriceHistory(
            asset_id=asset.id,
            price_date=date(2026, 11, 27),
            price_type="ohlc",
            close_price=Decimal("100"),
            data_source="provider_a",
        )
        second = MarketPriceHistory(
            asset_id=asset.id,
            price_date=date(2026, 11, 27),
            price_type="ohlc",
            close_price=Decimal("101"),
            data_source="provider_a",
        )

        session.add(first)
        session.commit()

        session.add(second)
        with pytest.raises(IntegrityError):
            session.commit()




def test_tax_lot_table_is_registered():
    assert "tax_lots" in Base.metadata.tables


def test_tax_lot_creation():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Long Term Portfolio")
        asset = InvestmentAsset(
            name="Reliance Industries",
            asset_type="stock",
            symbol="RELIANCE",
        )
        session.add_all([portfolio, asset])
        session.commit()

        lot = TaxLot(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            purchase_date=date(2026, 1, 15),
            original_quantity=Decimal("10"),
            remaining_quantity=Decimal("10"),
            purchase_price_per_unit=Decimal("1250"),
            acquisition_charges=Decimal("25"),
        )

        session.add(lot)
        session.commit()

        saved = session.query(TaxLot).first()

        assert saved.portfolio_id == portfolio.id
        assert saved.asset_id == asset.id
        assert saved.original_quantity == Decimal("10.00000000")
        assert saved.remaining_quantity == Decimal("10.00000000")
        assert saved.purchase_price_per_unit == Decimal("1250.0000")
        assert saved.acquisition_charges == Decimal("25.0000")
        assert saved.currency_code == "INR"


def test_tax_lot_defaults():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Test Portfolio")
        asset = InvestmentAsset(name="TCS", asset_type="stock")
        session.add_all([portfolio, asset])
        session.commit()

        lot = TaxLot(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            purchase_date=date(2026, 2, 1),
            original_quantity=Decimal("5"),
            remaining_quantity=Decimal("5"),
            purchase_price_per_unit=Decimal("3000"),
        )

        session.add(lot)
        session.commit()

        saved = session.query(TaxLot).first()

        assert saved.acquisition_charges == Decimal("0.0000")
        assert saved.currency_code == "INR"
        assert saved.source_transaction_id is None


def test_tax_lot_allows_partial_fifo_consumption():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Test Portfolio")
        asset = InvestmentAsset(name="TCS", asset_type="stock")
        session.add_all([portfolio, asset])
        session.commit()

        lot = TaxLot(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            purchase_date=date(2026, 1, 1),
            original_quantity=Decimal("10"),
            remaining_quantity=Decimal("10"),
            purchase_price_per_unit=Decimal("3000"),
        )

        session.add(lot)
        session.commit()

        lot.remaining_quantity = Decimal("6")
        session.commit()

        saved = session.query(TaxLot).first()

        assert saved.original_quantity == Decimal("10.00000000")
        assert saved.remaining_quantity == Decimal("6.00000000")


def test_tax_lot_allows_fully_consumed_lot():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Test Portfolio")
        asset = InvestmentAsset(name="TCS", asset_type="stock")
        session.add_all([portfolio, asset])
        session.commit()

        lot = TaxLot(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            purchase_date=date(2026, 1, 1),
            original_quantity=Decimal("10"),
            remaining_quantity=Decimal("10"),
            purchase_price_per_unit=Decimal("3000"),
        )

        session.add(lot)
        session.commit()

        lot.remaining_quantity = Decimal("0")
        session.commit()

        saved = session.query(TaxLot).first()
        assert saved.remaining_quantity == Decimal("0E-8")


def test_tax_lot_rejects_zero_original_quantity():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Test Portfolio")
        asset = InvestmentAsset(name="TCS", asset_type="stock")
        session.add_all([portfolio, asset])
        session.commit()

        lot = TaxLot(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            purchase_date=date(2026, 1, 1),
            original_quantity=Decimal("0"),
            remaining_quantity=Decimal("0"),
            purchase_price_per_unit=Decimal("3000"),
        )

        session.add(lot)

        with pytest.raises(IntegrityError):
            session.commit()


def test_tax_lot_rejects_negative_remaining_quantity():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Test Portfolio")
        asset = InvestmentAsset(name="TCS", asset_type="stock")
        session.add_all([portfolio, asset])
        session.commit()

        lot = TaxLot(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            purchase_date=date(2026, 1, 1),
            original_quantity=Decimal("10"),
            remaining_quantity=Decimal("-1"),
            purchase_price_per_unit=Decimal("3000"),
        )

        session.add(lot)

        with pytest.raises(IntegrityError):
            session.commit()


def test_tax_lot_rejects_remaining_above_original():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Test Portfolio")
        asset = InvestmentAsset(name="TCS", asset_type="stock")
        session.add_all([portfolio, asset])
        session.commit()

        lot = TaxLot(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            purchase_date=date(2026, 1, 1),
            original_quantity=Decimal("10"),
            remaining_quantity=Decimal("11"),
            purchase_price_per_unit=Decimal("3000"),
        )

        session.add(lot)

        with pytest.raises(IntegrityError):
            session.commit()


def test_tax_lot_rejects_negative_purchase_price():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Test Portfolio")
        asset = InvestmentAsset(name="TCS", asset_type="stock")
        session.add_all([portfolio, asset])
        session.commit()

        lot = TaxLot(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            purchase_date=date(2026, 1, 1),
            original_quantity=Decimal("10"),
            remaining_quantity=Decimal("10"),
            purchase_price_per_unit=Decimal("-1"),
        )

        session.add(lot)

        with pytest.raises(IntegrityError):
            session.commit()


def test_tax_lot_rejects_negative_acquisition_charges():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        portfolio = Portfolio(name="Test Portfolio")
        asset = InvestmentAsset(name="TCS", asset_type="stock")
        session.add_all([portfolio, asset])
        session.commit()

        lot = TaxLot(
            portfolio_id=portfolio.id,
            asset_id=asset.id,
            purchase_date=date(2026, 1, 1),
            original_quantity=Decimal("10"),
            remaining_quantity=Decimal("10"),
            purchase_price_per_unit=Decimal("3000"),
            acquisition_charges=Decimal("-5"),
        )

        session.add(lot)

        with pytest.raises(IntegrityError):
            session.commit()

def _create_tax_lot_consumption_context(session):
    portfolio = Portfolio(name="FIFO Test Portfolio")
    asset = InvestmentAsset(
        name="TCS",
        asset_type="stock",
        symbol="TCS",
    )

    session.add_all([portfolio, asset])
    session.commit()

    sale = InvestmentTransaction(
        portfolio_id=portfolio.id,
        asset_id=asset.id,
        transaction_type="sell",
        quantity=Decimal("5"),
        price_per_unit=Decimal("3500"),
        transaction_date=date(2026, 11, 1),
    )

    lot = TaxLot(
        portfolio_id=portfolio.id,
        asset_id=asset.id,
        purchase_date=date(2026, 1, 1),
        original_quantity=Decimal("10"),
        remaining_quantity=Decimal("5"),
        purchase_price_per_unit=Decimal("3000"),
    )

    session.add_all([sale, lot])
    session.commit()

    return sale, lot


def test_tax_lot_consumption_table_is_registered():
    assert "tax_lot_consumptions" in Base.metadata.tables


def test_tax_lot_consumption_creation():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        sale, lot = _create_tax_lot_consumption_context(session)

        consumption = TaxLotConsumption(
            tax_lot_id=lot.id,
            sale_transaction_id=sale.id,
            sale_date=date(2026, 11, 1),
            quantity_consumed=Decimal("5"),
            cost_basis=Decimal("15000"),
            sale_proceeds=Decimal("17500"),
            realized_gain=Decimal("2500"),
        )

        session.add(consumption)
        session.commit()

        saved = session.query(TaxLotConsumption).first()

        assert saved.tax_lot_id == lot.id
        assert saved.sale_transaction_id == sale.id
        assert saved.quantity_consumed == Decimal("5.00000000")
        assert saved.cost_basis == Decimal("15000.0000")
        assert saved.sale_proceeds == Decimal("17500.0000")
        assert saved.realized_gain == Decimal("2500.0000")
        assert saved.currency_code == "INR"


def test_tax_lot_consumption_allows_realized_loss():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        sale, lot = _create_tax_lot_consumption_context(session)

        consumption = TaxLotConsumption(
            tax_lot_id=lot.id,
            sale_transaction_id=sale.id,
            sale_date=date(2026, 11, 1),
            quantity_consumed=Decimal("5"),
            cost_basis=Decimal("17500"),
            sale_proceeds=Decimal("15000"),
            realized_gain=Decimal("-2500"),
        )

        session.add(consumption)
        session.commit()

        saved = session.query(TaxLotConsumption).first()
        assert saved.realized_gain == Decimal("-2500.0000")


def test_tax_lot_consumption_rejects_zero_quantity():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        sale, lot = _create_tax_lot_consumption_context(session)

        consumption = TaxLotConsumption(
            tax_lot_id=lot.id,
            sale_transaction_id=sale.id,
            sale_date=date(2026, 11, 1),
            quantity_consumed=Decimal("0"),
            cost_basis=Decimal("0"),
            sale_proceeds=Decimal("0"),
            realized_gain=Decimal("0"),
        )

        session.add(consumption)

        with pytest.raises(IntegrityError):
            session.commit()


def test_tax_lot_consumption_rejects_negative_quantity():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        sale, lot = _create_tax_lot_consumption_context(session)

        consumption = TaxLotConsumption(
            tax_lot_id=lot.id,
            sale_transaction_id=sale.id,
            sale_date=date(2026, 11, 1),
            quantity_consumed=Decimal("-1"),
            cost_basis=Decimal("0"),
            sale_proceeds=Decimal("0"),
            realized_gain=Decimal("0"),
        )

        session.add(consumption)

        with pytest.raises(IntegrityError):
            session.commit()


def test_tax_lot_consumption_rejects_negative_cost_basis():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        sale, lot = _create_tax_lot_consumption_context(session)

        consumption = TaxLotConsumption(
            tax_lot_id=lot.id,
            sale_transaction_id=sale.id,
            sale_date=date(2026, 11, 1),
            quantity_consumed=Decimal("5"),
            cost_basis=Decimal("-1"),
            sale_proceeds=Decimal("17500"),
            realized_gain=Decimal("17501"),
        )

        session.add(consumption)

        with pytest.raises(IntegrityError):
            session.commit()


def test_tax_lot_consumption_rejects_negative_sale_proceeds():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        sale, lot = _create_tax_lot_consumption_context(session)

        consumption = TaxLotConsumption(
            tax_lot_id=lot.id,
            sale_transaction_id=sale.id,
            sale_date=date(2026, 11, 1),
            quantity_consumed=Decimal("5"),
            cost_basis=Decimal("15000"),
            sale_proceeds=Decimal("-1"),
            realized_gain=Decimal("-15001"),
        )

        session.add(consumption)

        with pytest.raises(IntegrityError):
            session.commit()


def test_tax_lot_consumption_rejects_duplicate_lot_sale_pair():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        sale, lot = _create_tax_lot_consumption_context(session)

        first = TaxLotConsumption(
            tax_lot_id=lot.id,
            sale_transaction_id=sale.id,
            sale_date=date(2026, 11, 1),
            quantity_consumed=Decimal("2"),
            cost_basis=Decimal("6000"),
            sale_proceeds=Decimal("7000"),
            realized_gain=Decimal("1000"),
        )

        second = TaxLotConsumption(
            tax_lot_id=lot.id,
            sale_transaction_id=sale.id,
            sale_date=date(2026, 11, 1),
            quantity_consumed=Decimal("3"),
            cost_basis=Decimal("9000"),
            sale_proceeds=Decimal("10500"),
            realized_gain=Decimal("1500"),
        )

        session.add(first)
        session.commit()

        session.add(second)

        with pytest.raises(IntegrityError):
            session.commit()


def test_tax_lot_consumption_rejects_nonexistent_tax_lot():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        sale, lot = _create_tax_lot_consumption_context(session)

        consumption = TaxLotConsumption(
            tax_lot_id="nonexistent-lot",
            sale_transaction_id=sale.id,
            sale_date=date(2026, 11, 1),
            quantity_consumed=Decimal("5"),
            cost_basis=Decimal("15000"),
            sale_proceeds=Decimal("17500"),
            realized_gain=Decimal("2500"),
        )

        session.add(consumption)

        with pytest.raises(IntegrityError):
            session.commit()



def test_tax_rule_version_table_is_registered():
    assert "tax_rule_versions" in Base.metadata.tables


def test_tax_rule_version_creation():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        rules = {
            "standard_deduction": 75000,
            "slabs": [
                {"lower": 0, "upper": 400000, "rate": 0},
                {"lower": 400000, "upper": 800000, "rate": 5},
            ],
        }

        rule_version = TaxRuleVersion(
            financial_year="2026-27",
            tax_regime="new",
            version="1.0.0",
            rules_json=rules,
            effective_from=date(2026, 4, 1),
            effective_to=date(2027, 3, 31),
            source_reference="Official tax rules reference",
            status="active",
        )

        session.add(rule_version)
        session.commit()

        saved = session.query(TaxRuleVersion).first()

        assert saved.financial_year == "2026-27"
        assert saved.tax_regime == "new"
        assert saved.version == "1.0.0"
        assert saved.rules_json == rules
        assert saved.status == "active"


def test_tax_rule_version_defaults_to_draft():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        rule_version = TaxRuleVersion(
            financial_year="2026-27",
            tax_regime="old",
            version="1.0.0",
            rules_json={"slabs": []},
            effective_from=date(2026, 4, 1),
        )

        session.add(rule_version)
        session.commit()

        saved = session.query(TaxRuleVersion).first()

        assert saved.status == "draft"
        assert saved.effective_to is None


def test_tax_rule_version_rejects_invalid_regime():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        rule_version = TaxRuleVersion(
            financial_year="2026-27",
            tax_regime="unknown",
            version="1.0.0",
            rules_json={},
            effective_from=date(2026, 4, 1),
        )

        session.add(rule_version)

        with pytest.raises(IntegrityError):
            session.commit()


def test_tax_rule_version_rejects_invalid_status():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        rule_version = TaxRuleVersion(
            financial_year="2026-27",
            tax_regime="new",
            version="1.0.0",
            rules_json={},
            effective_from=date(2026, 4, 1),
            status="published",
        )

        session.add(rule_version)

        with pytest.raises(IntegrityError):
            session.commit()


def test_tax_rule_version_rejects_invalid_effective_dates():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        rule_version = TaxRuleVersion(
            financial_year="2026-27",
            tax_regime="new",
            version="1.0.0",
            rules_json={},
            effective_from=date(2027, 3, 31),
            effective_to=date(2026, 4, 1),
        )

        session.add(rule_version)

        with pytest.raises(IntegrityError):
            session.commit()


def test_tax_rule_version_rejects_duplicate_version():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        first = TaxRuleVersion(
            financial_year="2026-27",
            tax_regime="new",
            version="1.0.0",
            rules_json={"slabs": []},
            effective_from=date(2026, 4, 1),
        )

        second = TaxRuleVersion(
            financial_year="2026-27",
            tax_regime="new",
            version="1.0.0",
            rules_json={"slabs": [1]},
            effective_from=date(2026, 4, 1),
        )

        session.add(first)
        session.commit()

        session.add(second)

        with pytest.raises(IntegrityError):
            session.commit()


def test_tax_rule_version_allows_multiple_versions():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        first = TaxRuleVersion(
            financial_year="2026-27",
            tax_regime="new",
            version="1.0.0",
            rules_json={"slabs": []},
            effective_from=date(2026, 4, 1),
        )

        second = TaxRuleVersion(
            financial_year="2026-27",
            tax_regime="new",
            version="1.1.0",
            rules_json={"slabs": [1]},
            effective_from=date(2026, 4, 1),
        )

        session.add_all([first, second])
        session.commit()

        assert session.query(TaxRuleVersion).count() == 2


def _create_document_extraction_test_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return engine, Session(engine)


def _create_test_document(session):
    document = Document(
        name="Bank Statement",
        original_filename="statement.pdf",
        storage_key="encrypted/test-statement",
        mime_type="application/pdf",
        category="financial",
        file_size_bytes=1024,
        encryption_format="AEGISDOC1",
        version=1,
        checksum_sha256="a" * 64,
        status="active",
    )
    session.add(document)
    session.commit()
    return document


def test_document_extracted_record_table_is_registered():
    assert "document_extracted_records" in Base.metadata.tables


def test_document_extracted_record_creation():
    engine, session = _create_document_extraction_test_session()

    document = _create_test_document(session)

    record = DocumentExtractedRecord(
        document_id=document.id,
        record_type="bank_transaction",
        extracted_data={
            "date": "2026-11-01",
            "description": "Grocery Store",
            "debit": 1250.50,
            "credit": 0,
        },
        extraction_engine="AegisVault OCR",
        extraction_version="1.0",
        source_page=1,
        confidence=0.95,
    )

    session.add(record)
    session.commit()

    saved = session.get(DocumentExtractedRecord, record.id)

    assert saved is not None
    assert saved.extracted_data["description"] == "Grocery Store"
    assert saved.record_type == "bank_transaction"

    session.close()
    engine.dispose()


def test_document_extracted_record_defaults_to_pending():
    engine, session = _create_document_extraction_test_session()

    document = _create_test_document(session)

    record = DocumentExtractedRecord(
        document_id=document.id,
        record_type="invoice",
        extracted_data={"invoice_number": "INV-001"},
    )

    session.add(record)
    session.commit()

    assert record.review_status == "pending"

    session.close()
    engine.dispose()


def test_document_extracted_record_rejects_invalid_type():
    engine, session = _create_document_extraction_test_session()

    document = _create_test_document(session)

    record = DocumentExtractedRecord(
        document_id=document.id,
        record_type="invalid",
        extracted_data={"field": "value"},
    )

    session.add(record)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()
    session.close()
    engine.dispose()


def test_document_extracted_record_rejects_invalid_review_status():
    engine, session = _create_document_extraction_test_session()

    document = _create_test_document(session)

    record = DocumentExtractedRecord(
        document_id=document.id,
        record_type="invoice",
        extracted_data={"invoice_number": "INV-001"},
        review_status="approved",
    )

    session.add(record)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()
    session.close()
    engine.dispose()


def test_document_extracted_record_rejects_confidence_above_one():
    engine, session = _create_document_extraction_test_session()

    document = _create_test_document(session)

    record = DocumentExtractedRecord(
        document_id=document.id,
        record_type="invoice",
        extracted_data={"invoice_number": "INV-001"},
        confidence=1.5,
    )

    session.add(record)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()
    session.close()
    engine.dispose()


def test_document_extracted_record_rejects_negative_confidence():
    engine, session = _create_document_extraction_test_session()

    document = _create_test_document(session)

    record = DocumentExtractedRecord(
        document_id=document.id,
        record_type="invoice",
        extracted_data={"invoice_number": "INV-001"},
        confidence=-0.1,
    )

    session.add(record)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()
    session.close()
    engine.dispose()


def test_document_extracted_record_rejects_invalid_source_page():
    engine, session = _create_document_extraction_test_session()

    document = _create_test_document(session)

    record = DocumentExtractedRecord(
        document_id=document.id,
        record_type="invoice",
        extracted_data={"invoice_number": "INV-001"},
        source_page=0,
    )

    session.add(record)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()
    session.close()
    engine.dispose()


def test_document_extracted_record_rejects_nonexistent_document():
    engine, session = _create_document_extraction_test_session()

    record = DocumentExtractedRecord(
        document_id="nonexistent-document",
        record_type="invoice",
        extracted_data={"invoice_number": "INV-001"},
    )

    session.add(record)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()
    session.close()
    engine.dispose()


def test_document_extracted_record_can_be_confirmed():
    engine, session = _create_document_extraction_test_session()

    document = _create_test_document(session)

    record = DocumentExtractedRecord(
        document_id=document.id,
        record_type="bank_transaction",
        extracted_data={"description": "Grocery Store", "debit": 1250},
    )

    session.add(record)
    session.commit()

    record.review_status = "confirmed"
    record.reviewed_at = datetime.now(timezone.utc)
    session.commit()

    assert record.review_status == "confirmed"
    assert record.reviewed_at is not None

    session.close()
    engine.dispose()       
