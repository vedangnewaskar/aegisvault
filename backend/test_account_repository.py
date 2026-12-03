import pytest

from app.core.key_manager import KeyManager
from app.core.database_manager import DatabaseManager
from app.core.migration_runner import upgrade_database
from app.repositories import AccountRepository


@pytest.fixture
def account_repository(tmp_path):
    key_manager = KeyManager()
    key_manager.unlock(b"A" * 32)

    manager = DatabaseManager(
        key_manager,
        tmp_path / "account_repository.db",
    )

    manager.open()

    try:
        upgrade_database(manager)
        yield AccountRepository(manager)
    finally:
        manager.lock()


def test_create_account(account_repository):
    account = account_repository.create(
        name="Primary Savings",
        account_type="savings",
        institution="Test Bank",
    )

    assert account.id is not None
    assert account.name == "Primary Savings"
    assert account.account_type == "savings"
    assert account.institution == "Test Bank"
    assert account.currency_code == "INR"
    assert account.is_active is True


def test_create_account_normalizes_input(account_repository):
    account = account_repository.create(
        name="  Savings  ",
        account_type="bank",
        currency_code="inr",
    )

    assert account.name == "Savings"
    assert account.currency_code == "INR"


def test_get_account_by_id(account_repository):
    created = account_repository.create(
        name="Salary Account",
        account_type="bank",
    )

    retrieved = account_repository.get_by_id(created.id)

    assert retrieved is not None
    assert retrieved.id == created.id
    assert retrieved.name == "Salary Account"


def test_get_nonexistent_account(account_repository):
    assert account_repository.get_by_id("nonexistent-id") is None


def test_list_accounts(account_repository):
    account_repository.create("Savings", "savings")
    account_repository.create("Cash Wallet", "cash")

    accounts = account_repository.list_accounts()

    assert len(accounts) == 2


def test_list_active_accounts(account_repository):
    first = account_repository.create("Savings", "savings")
    account_repository.create("Cash Wallet", "cash")

    account_repository.deactivate(first.id)

    active_accounts = account_repository.list_accounts(active_only=True)

    assert len(active_accounts) == 1
    assert active_accounts[0].name == "Cash Wallet"


def test_update_account(account_repository):
    account = account_repository.create(
        "Old Name",
        "bank",
    )

    updated = account_repository.update(
        account.id,
        name="New Name",
        institution="Updated Bank",
    )

    assert updated.name == "New Name"
    assert updated.institution == "Updated Bank"


def test_update_nonexistent_account(account_repository):
    result = account_repository.update(
        "nonexistent-id",
        name="Updated",
    )

    assert result is None


def test_deactivate_account(account_repository):
    account = account_repository.create("Savings", "savings")

    deactivated = account_repository.deactivate(account.id)

    assert deactivated.is_active is False

    # Deactivation must not delete the account.
    retrieved = account_repository.get_by_id(account.id)

    assert retrieved is not None
    assert retrieved.is_active is False


def test_reject_invalid_account_type(account_repository):
    with pytest.raises(ValueError, match="Invalid account type"):
        account_repository.create(
            "Test Account",
            "invalid_type",
        )


def test_reject_empty_account_name(account_repository):
    with pytest.raises(ValueError, match="Account name cannot be empty"):
        account_repository.create(
            "   ",
            "savings",
        )


def test_reject_invalid_currency(account_repository):
    with pytest.raises(ValueError, match="Currency code"):
        account_repository.create(
            "Savings",
            "savings",
            currency_code="IN",
        )


def test_reject_unsupported_update_field(account_repository):
    account = account_repository.create("Savings", "savings")

    with pytest.raises(ValueError, match="Unsupported account fields"):
        account_repository.update(
            account.id,
            id="new-id",
        )


def test_reject_empty_update(account_repository):
    account = account_repository.create("Savings", "savings")

    with pytest.raises(ValueError, match="At least one field"):
        account_repository.update(account.id)


def test_reject_invalid_active_flag(account_repository):
    account = account_repository.create("Savings", "savings")

    with pytest.raises(ValueError, match="is_active must be a boolean"):
        account_repository.update(
            account.id,
            is_active="false",
        )