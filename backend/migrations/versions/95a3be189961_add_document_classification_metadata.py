
"""add document classification metadata

Revision ID: 95a3be189961
Revises: b0752ed510c8
Create Date: 2026-11-30 23:39:16.939408

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "95a3be189961"
down_revision: Union[str, Sequence[str], None] = "b0752ed510c8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.add_column(
        "documents",
        sa.Column("suggested_category", sa.String(length=100), nullable=True),
    )

    op.add_column(
        "documents",
        sa.Column(
            "classification_confidence",
            sa.Numeric(precision=4, scale=3),
            nullable=True,
        ),
    )

    op.add_column(
        "documents",
        sa.Column(
            "classification_status",
            sa.String(length=20),
            nullable=False,
            server_default="pending_review",
        ),
    )

    op.add_column(
        "documents",
        sa.Column("classification_source", sa.String(length=20), nullable=True),
    )

    with op.batch_alter_table("documents") as batch_op:
        batch_op.create_check_constraint(
            "valid_document_classification_confidence",
            """
            classification_confidence IS NULL OR
            (classification_confidence >= 0
            AND classification_confidence <= 1)
            """,
        )

        batch_op.create_check_constraint(
            "valid_document_classification_status",
            """
            classification_status IN
            ('pending_review', 'confirmed', 'rejected')
            """,
        )

        batch_op.create_check_constraint(
            "valid_document_classification_source",
            """
            classification_source IS NULL OR
            classification_source IN ('rule_based', 'ocr', 'manual')
            """,
        )


def downgrade() -> None:
    """Downgrade schema."""

    with op.batch_alter_table("documents") as batch_op:
        batch_op.drop_constraint(
            "valid_document_classification_source",
            type_="check",
        )
        batch_op.drop_constraint(
            "valid_document_classification_status",
            type_="check",
        )
        batch_op.drop_constraint(
            "valid_document_classification_confidence",
            type_="check",
        )

    op.drop_column("documents", "classification_source")
    op.drop_column("documents", "classification_status")
    op.drop_column("documents", "classification_confidence")
    op.drop_column("documents", "suggested_category")
