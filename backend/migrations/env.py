from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool

from app.models.base import Base
from app.models import (
    Account,
    Transaction,
    Category,
    Budget,
    RecurringTransaction,
    SavingsGoal,
    Document,
    DocumentExtractedRecord,
    Portfolio,
    InvestmentAsset,
    InvestmentHolding,
    InvestmentTransaction,
    Dividend,
    MarketPriceHistory,
    TaxLot,
    TaxLotConsumption,
    TaxRuleVersion,
)

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline():
    """Run migrations without creating a database connection."""

    url = config.get_main_option("sqlalchemy.url")

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    """Run migrations using a connection supplied by the application."""

    connectable = config.attributes.get("connection")

    if connectable is None:
        raise RuntimeError(
            "Alembic requires an existing SQLCipher connection. "
            "Open the AegisVault database through DatabaseManager first."
        )

    context.configure(
        connection=connectable,
        target_metadata=target_metadata,
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()