
"""add transaction category relationship

Revision ID: d0bc9b0591f1
Revises: 927d2a7d0840
Create Date: 2026-11-30 00:36:11.408844
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# Revision identifiers, used by Alembic.
revision: str = "d0bc9b0591f1"
down_revision: Union[str, Sequence[str], None] = "927d2a7d0840"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add optional category relationship to transactions."""

    with op.batch_alter_table(
        "transactions",
        recreate="always",
    ) as batch_op:
        batch_op.add_column(
            sa.Column(
                "category_id",
                sa.String(length=36),
                nullable=True,
            )
        )

        batch_op.create_index(
            "ix_transactions_category_id",
            ["category_id"],
            unique=False,
        )

        batch_op.create_foreign_key(
            "fk_transactions_category_id_categories",
            "categories",
            ["category_id"],
            ["id"],
            ondelete="RESTRICT",
        )


def downgrade() -> None:
    """Remove the transaction category relationship."""

    with op.batch_alter_table(
        "transactions",
        recreate="always",
    ) as batch_op:
        batch_op.drop_constraint(
            "fk_transactions_category_id_categories",
            type_="foreignkey",
        )

        batch_op.drop_index(
            "ix_transactions_category_id"
        )

        batch_op.drop_column("category_id")
