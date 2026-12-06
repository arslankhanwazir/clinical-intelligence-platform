"""M5 tenant-scoped Medication product resource.

Revision ID: 0005_m5_medications
Revises: 0004_m5_freshness_policy
"""

from alembic import op
import sqlalchemy as sa

revision = "0005_m5_medications"
down_revision = "0004_m5_freshness_policy"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "medications",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(36), nullable=False),
        sa.Column(
            "site_id", sa.String(36), sa.ForeignKey("sites.id", ondelete="RESTRICT"), nullable=True
        ),
        sa.Column("source_system", sa.String(120), nullable=False),
        sa.Column("source_record_id", sa.String(36), nullable=False),
        sa.Column("resource_data", sa.JSON(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.UniqueConstraint("tenant_id", "id", name="uq_medications_tenant_id"),
        sa.UniqueConstraint(
            "tenant_id", "source_system", "source_record_id", name="uq_medications_source"
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "source_record_id"],
            ["source_records.tenant_id", "source_records.id"],
            ondelete="RESTRICT",
        ),
    )
    op.create_index(
        "ix_medications_source", "medications", ["tenant_id", "source_system", "source_record_id"]
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute("ALTER TABLE medications ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE medications FORCE ROW LEVEL SECURITY")
        op.execute(
            "CREATE POLICY tenant_isolation ON medications USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP POLICY IF EXISTS tenant_isolation ON medications")
        op.execute("ALTER TABLE medications NO FORCE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE medications DISABLE ROW LEVEL SECURITY")
    op.drop_index("ix_medications_source", table_name="medications")
    op.drop_table("medications")
