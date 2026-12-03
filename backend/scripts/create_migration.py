import argparse
import sys
import tempfile
from pathlib import Path

BACKEND_DIRECTORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIRECTORY))

from app.core.database_manager import DatabaseManager
from app.core.key_manager import KeyManager
from app.core.encryption import generate_master_key
from app.core.migration_runner import create_migration


def main():
    parser = argparse.ArgumentParser(
        description="Generate an AegisVault database migration."
    )

    parser.add_argument(
        "-m",
        "--message",
        required=True,
        help="Description of the migration.",
    )

    args = parser.parse_args()

    key_manager = KeyManager(idle_timeout_seconds=120)
    key_manager.unlock(generate_master_key())

    with tempfile.TemporaryDirectory(prefix="aegisvault-migration-") as temp_dir:
        database_path = Path(temp_dir) / "migration.db"

        database_manager = DatabaseManager(
            key_manager,
            database_path=database_path,
        )

        try:
            database_manager.open()

            create_migration(
                database_manager,
                args.message,
            )

            print("Migration generated successfully.")

        finally:
            database_manager.lock()


if __name__ == "__main__":
    main()