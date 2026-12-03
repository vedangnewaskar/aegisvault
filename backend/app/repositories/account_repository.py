from datetime import datetime, timezone

from sqlalchemy import select

from app.core.database_manager import DatabaseManager
from app.models.account import Account


class AccountRepository:
    """Handle database operations for financial accounts."""

    ALLOWED_UPDATE_FIELDS = {
        "name",
        "account_type",
        "institution",
        "currency_code",
        "is_active",
    }

    VALID_ACCOUNT_TYPES = {
        "bank",
        "savings",
        "cash",
        "brokerage",
        "credit_card",
    }

    def __init__(self, database_manager: DatabaseManager):
        self._database_manager = database_manager

    @staticmethod
    def _validate_name(name: str) -> None:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Account name cannot be empty.")

        if len(name.strip()) > 100:
            raise ValueError("Account name cannot exceed 100 characters.")

    @classmethod
    def _validate_account_type(cls, account_type: str) -> None:
        if account_type not in cls.VALID_ACCOUNT_TYPES:
            raise ValueError("Invalid account type.")

    @staticmethod
    def _validate_currency(currency_code: str) -> None:
        if (
            not isinstance(currency_code, str)
            or len(currency_code) != 3
            or not currency_code.isalpha()
        ):
            raise ValueError("Currency code must contain three letters.")

    def create(
        self,
        name: str,
        account_type: str,
        institution: str | None = None,
        currency_code: str = "INR",
    ) -> Account:
        """Create and persist a financial account."""

        self._validate_name(name)
        self._validate_account_type(account_type)
        self._validate_currency(currency_code)

        account = Account(
            name=name.strip(),
            account_type=account_type,
            institution=institution.strip() if institution else None,
            currency_code=currency_code.upper(),
        )

        with self._database_manager.session() as session:
            session.add(account)
            session.commit()
            session.refresh(account)

        return account

    def get_by_id(self, account_id: str) -> Account | None:
        """Retrieve an account by its ID."""

        with self._database_manager.session() as session:
            return session.get(Account, account_id)

    def list_accounts(
        self,
        active_only: bool = False,
    ) -> list[Account]:
        """Retrieve accounts, optionally filtering inactive accounts."""

        statement = select(Account).order_by(Account.created_at)

        if active_only:
            statement = statement.where(Account.is_active.is_(True))

        with self._database_manager.session() as session:
            return list(session.scalars(statement).all())

    def update(
        self,
        account_id: str,
        **updates,
    ) -> Account | None:
        """Update permitted account fields."""

        if not updates:
            raise ValueError("At least one field must be provided.")

        invalid_fields = set(updates) - self.ALLOWED_UPDATE_FIELDS

        if invalid_fields:
            raise ValueError(
                f"Unsupported account fields: {sorted(invalid_fields)}"
            )

        if "name" in updates:
            self._validate_name(updates["name"])
            updates["name"] = updates["name"].strip()

        if "account_type" in updates:
            self._validate_account_type(updates["account_type"])

        if "currency_code" in updates:
            self._validate_currency(updates["currency_code"])
            updates["currency_code"] = updates["currency_code"].upper()

        if "institution" in updates and updates["institution"] is not None:
            if not isinstance(updates["institution"], str):
                raise ValueError("Institution must be a string or None.")

            updates["institution"] = updates["institution"].strip() or None

        if "is_active" in updates and not isinstance(updates["is_active"], bool):
            raise ValueError("is_active must be a boolean.")

        with self._database_manager.session() as session:
            account = session.get(Account, account_id)

            if account is None:
                return None

            for field, value in updates.items():
                setattr(account, field, value)

            account.updated_at = datetime.now(timezone.utc)

            session.commit()
            session.refresh(account)

            return account

    def deactivate(self, account_id: str) -> Account | None:
        """Deactivate an account without deleting its financial history."""

        return self.update(account_id, is_active=False)