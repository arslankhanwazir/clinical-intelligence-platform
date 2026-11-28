"""Link MedicationStatement to Medication when a separate product resource exists.

Revision ID: 0006_m5_medication_statement_link
Revises: 0005_m5_medications
"""
from alembic import op
import sqlalchemy as sa

revision = "0006_m5_medication_statement_link"
down_revision = "0005_m5_medications"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("medication_statements") as batch:
        batch.add_column(sa.Column("medication_id", sa.String(36), nullable=True))
        batch.create_foreign_key(
            "fk_medication_statement_tenant_medication",
            "medications",
            ["tenant_id", "medication_id"],
            ["tenant_id", "id"],
            ondelete="RESTRICT",
        )
        batch.create_index("ix_medication_statements_medication", ["tenant_id", "medication_id"])


def downgrade() -> None:
    with op.batch_alter_table("medication_statements") as batch:
        batch.drop_index("ix_medication_statements_medication")
        batch.drop_constraint("fk_medication_statement_tenant_medication", type_="foreignkey")
        batch.drop_column("medication_id")
