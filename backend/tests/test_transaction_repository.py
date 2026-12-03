from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import pytest

from app.core.database_manager import DatabaseManager
from app.core.encryption import generate_master_key
from app.core.key_manager import KeyManager
from app.core.migration_runner import upgrade_database
from app.models.account import Account
from app.models.category import Category
from app.repositories.transaction_repository import TransactionRepository


@pytest.fixture
def repository():
    key_manager = KeyManager(idle_timeout_seconds=120)
    key_manager.unlock(generate_master_key())

    with TemporaryDirectory(prefix="aegisvault-transaction-test-") as temp_dir:
        manager = DatabaseManager(
            key_manager,
            database_path=Path(temp_dir) / "test.db",
        )

        try:
            manager.open()
            upgrade_database(manager)

            with manager.session() as session:
                session.add_all([
                    Account(
                        id="account-1",
                        name="Savings",
                        account_type="savings",
                        currency_code="INR",
                        is_active=True,
                    ),
                    Account(
                        id="account-2",
                        name="Current",
                        account_type="bank",
                        currency_code="INR",
                        is_active=True,
                    ),
                    Category(
                        id="income-1",
                        name="Salary",
                        category_type="income",
                        is_active=True,
                    ),
                    Category(
                        id="expense-1",
                        name="Food",
                        category_type="expense",
                        is_active=True,
                    ),
                ])
                session.commit()

            yield TransactionRepository(manager)

        finally:
            manager.lock()


@pytest.fixture
def transaction_date():
    return datetime(2026, 11, 30, 10, 0, tzinfo=timezone.utc)


def test_create_income(repository, transaction_date):
    transaction = repository.create_income(
        account_id="account-1",
        amount="50000",
        transaction_date=transaction_date,
        category_id="income-1",
        description="Monthly salary",
    )

    assert transaction.transaction_type == "income"
    assert transaction.direction == "inflow"
    assert transaction.amount == Decimal("50000")
    assert transaction.category_id == "income-1"


def test_create_expense(repository, transaction_date):
    transaction = repository.create_expense(
        account_id="account-1",
        amount="500",
        transaction_date=transaction_date,
        category_id="expense-1",
    )

    assert transaction.transaction_type == "expense"
    assert transaction.direction == "outflow"
    assert transaction.amount == Decimal("500")


def test_create_transfer_creates_linked_pair(repository, transaction_date):
    outgoing, incoming = repository.create_transfer(
        source_account_id="account-1",
        destination_account_id="account-2",
        amount="1000",
        transaction_date=transaction_date,
        description="Moving savings",
    )

    assert outgoing.direction == "outflow"
    assert incoming.direction == "inflow"
    assert outgoing.transaction_type == "transfer"
    assert incoming.transaction_type == "transfer"
    assert outgoing.transfer_group_id == incoming.transfer_group_id
    assert outgoing.amount == incoming.amount == Decimal("1000")
    assert outgoing.account_id == "account-1"
    assert incoming.account_id == "account-2"


def test_get_by_id(repository, transaction_date):
    created = repository.create_income(
        account_id="account-1",
        amount=100,
        transaction_date=transaction_date,
    )

    retrieved = repository.get_by_id(created.id)

    assert retrieved is not None
    assert retrieved.id == created.id


def test_get_transfer_pair(repository, transaction_date):
    outgoing, _ = repository.create_transfer(
        source_account_id="account-1",
        destination_account_id="account-2",
        amount=250,
        transaction_date=transaction_date,
    )

    pair = repository.get_transfer_pair(outgoing.id)

    assert len(pair) == 2
    assert {item.direction for item in pair} == {"inflow", "outflow"}


def test_list_transactions_by_account(repository, transaction_date):
    repository.create_income(
        account_id="account-1",
        amount=100,
        transaction_date=transaction_date,
    )
    repository.create_expense(
        account_id="account-2",
        amount=50,
        transaction_date=transaction_date,
    )

    results = repository.list_transactions(account_id="account-1")

    assert len(results) == 1
    assert results[0].account_id == "account-1"


def test_list_transactions_by_category(repository, transaction_date):
    repository.create_expense(
        account_id="account-1",
        amount=100,
        transaction_date=transaction_date,
        category_id="expense-1",
    )

    results = repository.list_transactions(category_id="expense-1")

    assert len(results) == 1
    assert results[0].category_id == "expense-1"


def test_list_transactions_by_type(repository, transaction_date):
    repository.create_income(
        account_id="account-1",
        amount=100,
        transaction_date=transaction_date,
    )
    repository.create_expense(
        account_id="account-1",
        amount=50,
        transaction_date=transaction_date,
    )

    results = repository.list_transactions(transaction_type="income")

    assert len(results) == 1
    assert results[0].transaction_type == "income"


def test_update_expense(repository, transaction_date):
    transaction = repository.create_expense(
        account_id="account-1",
        amount=100,
        transaction_date=transaction_date,
        category_id="expense-1",
    )

    updated = repository.update(
        transaction.id,
        amount=Decimal("150"),
        description="Updated expense",
    )

    assert updated.amount == Decimal("150")
    assert updated.description == "Updated expense"


def test_transfer_update_keeps_both_entries_consistent(
    repository,
    transaction_date,
):
    outgoing, _ = repository.create_transfer(
        source_account_id="account-1",
        destination_account_id="account-2",
        amount=100,
        transaction_date=transaction_date,
    )

    repository.update(outgoing.id, amount=200)

    pair = repository.get_transfer_pair(outgoing.id)

    assert len(pair) == 2
    assert all(item.amount == Decimal("200") for item in pair)


def test_rejects_zero_amount(repository, transaction_date):
    with pytest.raises(ValueError):
        repository.create_expense(
            account_id="account-1",
            amount=0,
            transaction_date=transaction_date,
        )


def test_rejects_negative_amount(repository, transaction_date):
    with pytest.raises(ValueError):
        repository.create_income(
            account_id="account-1",
            amount=-100,
            transaction_date=transaction_date,
        )


def test_rejects_invalid_category_type(repository, transaction_date):
    with pytest.raises(ValueError, match="Category must have type"):
        repository.create_expense(
            account_id="account-1",
            amount=100,
            transaction_date=transaction_date,
            category_id="income-1",
        )


def test_rejects_same_transfer_account(repository, transaction_date):
    with pytest.raises(ValueError, match="must differ"):
        repository.create_transfer(
            source_account_id="account-1",
            destination_account_id="account-1",
            amount=100,
            transaction_date=transaction_date,
        )


def test_rejects_naive_datetime(repository):
    with pytest.raises(ValueError, match="timezone-aware"):
        repository.create_expense(
            account_id="account-1",
            amount=100,
            transaction_date=datetime(2026, 11, 30),
        )


def test_rejects_unknown_account(repository, transaction_date):
    with pytest.raises(ValueError, match="Account does not exist"):
        repository.create_expense(
            account_id=str(uuid4()),
            amount=100,
            transaction_date=transaction_date,
        )


def test_rejects_unknown_transaction_update(repository):
    with pytest.raises(ValueError, match="does not exist"):
        repository.update("missing-transaction", amount=100)


def test_rejects_unsupported_update_field(repository, transaction_date):
    transaction = repository.create_expense(
        account_id="account-1",
        amount=100,
        transaction_date=transaction_date,
    )

    with pytest.raises(ValueError, match="Fields cannot be updated"):
        repository.update(transaction.id, account_id="account-2")


def test_rejects_category_on_transfer(repository, transaction_date):
    outgoing, _ = repository.create_transfer(
        source_account_id="account-1",
        destination_account_id="account-2",
        amount=100,
        transaction_date=transaction_date,
    )

    with pytest.raises(ValueError, match="cannot have a category"):
        repository.update(outgoing.id, category_id="expense-1")



def test_rejects_inactive_account(repository, transaction_date):
    with repository.database_manager.session() as session:
        account = session.get(Account, "account-1")
        account.is_active = False
        session.commit()

    with pytest.raises(ValueError, match="inactive account"):
        repository.create_expense(
            account_id="account-1",
            amount=100,
            transaction_date=transaction_date,
        )


def test_rejects_inactive_category(repository, transaction_date):
    with repository.database_manager.session() as session:
        category = session.get(Category, "expense-1")
        category.is_active = False
        session.commit()

    with pytest.raises(ValueError, match="inactive category"):
        repository.create_expense(
            account_id="account-1",
            amount=100,
            transaction_date=transaction_date,
            category_id="expense-1",
        )


def test_rejects_invalid_pagination(repository):
    with pytest.raises(ValueError, match="Limit must be an integer"):
        repository.list_transactions(limit="100")

    with pytest.raises(ValueError, match="Offset must be an integer"):
        repository.list_transactions(offset=1.5)

    with pytest.raises(ValueError, match="Limit must be an integer"):
        repository.list_transactions(limit=True)


def test_rejects_invalid_transaction_type(repository):
    with pytest.raises(ValueError, match="Invalid transaction type"):
        repository.list_transactions(transaction_type="refund")


def test_list_transactions_by_date_range(repository):
    earlier = datetime(2026, 11, 20, 10, 0, tzinfo=timezone.utc)
    later = datetime(2026, 11, 30, 10, 0, tzinfo=timezone.utc)

    repository.create_expense(
        account_id="account-1",
        amount=100,
        transaction_date=earlier,
    )
    repository.create_expense(
        account_id="account-1",
        amount=200,
        transaction_date=later,
    )

    results = repository.list_transactions(
        start_date=earlier,
        end_date=earlier,
    )

    assert len(results) == 1
    assert results[0].amount == Decimal("100")


def test_transfer_update_synchronizes_description(
    repository,
    transaction_date,
):
    outgoing, _ = repository.create_transfer(
        source_account_id="account-1",
        destination_account_id="account-2",
        amount=100,
        transaction_date=transaction_date,
    )

    repository.update(outgoing.id, description="Updated transfer")

    pair = repository.get_transfer_pair(outgoing.id)

    assert len(pair) == 2
    assert all(
        item.description == "Updated transfer"
        for item in pair
    )


def test_non_transfer_has_no_transfer_pair(repository, transaction_date):
    transaction = repository.create_expense(
        account_id="account-1",
        amount=100,
        transaction_date=transaction_date,
    )

    assert repository.get_transfer_pair(transaction.id) == []
