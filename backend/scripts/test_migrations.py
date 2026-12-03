
import sys
import tempfile
from pathlib import Path

BACKEND_DIRECTORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIRECTORY))

from sqlalchemy import inspect

from app.core.database_manager import DatabaseManager
from app.core.key_manager import KeyManager
from app.core.encryption import generate_master_key
from app.core.migration_runner import (
    upgrade_database,
    downgrade_database,
)


def main():
    expected_tables = {
        "accounts",
        "transactions",
        "categories",
        "budgets",
        "recurring_transactions",
        "savings_goals",
        "documents",
        "document_extracted_records",
        "portfolios",
        "investment_assets",
        "investment_holdings",
        "investment_transactions",
        "dividends",
        "market_price_history",
        "tax_lots",
        "tax_lot_consumptions",
        "tax_rule_versions",
    }

    key_manager = KeyManager(idle_timeout_seconds=120)
    key_manager.unlock(generate_master_key())

    with tempfile.TemporaryDirectory(
        prefix="aegisvault-migration-test-"
    ) as temp_dir:

        database_manager = DatabaseManager(
            key_manager,
            database_path=Path(temp_dir) / "test.db",
        )

        try:
            database_manager.open()

            print("Applying migrations...")
            upgrade_database(database_manager)

            with database_manager.connection() as connection:
                inspector = inspect(connection)
                actual_tables = set(inspector.get_table_names())

                application_tables = (
                    actual_tables - {"alembic_version"}
                )

                assert application_tables == expected_tables, (
                    f"Table mismatch. Missing: "
                    f"{expected_tables - application_tables}; "
                    f"Unexpected: {application_tables - expected_tables}"
                )

                print(
                    f"PASS: {len(application_tables)} tables created."
                )

                # Verify transaction category column.
                transaction_columns = {
                    column["name"]
                    for column in inspector.get_columns("transactions")
                }

                assert "category_id" in transaction_columns, (
                    "category_id column is missing from transactions."
                )

                print("PASS: Transaction category column verified.")

                # Verify transaction category index.
                transaction_indexes = inspector.get_indexes(
                    "transactions"
                )

                assert any(
                    index["name"] == "ix_transactions_category_id"
                    for index in transaction_indexes
                ), "Transaction category index is missing."

                print("PASS: Transaction category index verified.")

                # Verify transaction category foreign key.
                foreign_keys = inspector.get_foreign_keys(
                    "transactions"
                )

                category_foreign_key = next(
                    (
                        fk for fk in foreign_keys
                        if fk["constrained_columns"] == ["category_id"]
                    ),
                    None,
                )

                assert category_foreign_key is not None, (
                    "Transaction category foreign key is missing."
                )

                assert (
                    category_foreign_key["referred_table"] == "categories"
                ), "Category foreign key references the wrong table."

                assert (
                    category_foreign_key["referred_columns"] == ["id"]
                ), "Category foreign key references the wrong column."

                assert (
                    category_foreign_key["options"].get("ondelete")
                    == "RESTRICT"
                ), "Category foreign key must use ON DELETE RESTRICT."

                print(
                    "PASS: Transaction category foreign key verified."
                )

            # Test migration rollback.
            print("Testing migration rollback...")
            downgrade_database(database_manager)

            with database_manager.connection() as connection:
                remaining_tables = set(
                    inspect(connection).get_table_names()
                )

            application_tables_after_rollback = (
                remaining_tables - {"alembic_version"}
            )

            assert not application_tables_after_rollback, (
                f"Application tables remain after rollback: "
                f"{application_tables_after_rollback}"
            )

            print("PASS: All application tables removed successfully.")
            print("PASS: Migration rollback successful.")
            print("All migration integration checks passed.")

        finally:
            database_manager.lock()


if __name__ == "__main__":
    main()
