"""M5 source freshness policy.

Revision ID: 0004_m5_freshness_policy
Revises: 0003_m5_patient_context
"""

from alembic import op
import sqlalchemy as sa

revision = "0004_m5_freshness_policy"
down_revision = "0003_m5_patient_context"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "source_freshness_policies",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(36),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("source_system", sa.String(120), nullable=False),
        sa.Column("resource_type", sa.String(60), nullable=False),
        sa.Column("max_age_seconds", sa.Integer(), nullable=False),
        sa.Column("policy_version", sa.String(80), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("updated_by", sa.String(255), nullable=False),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.UniqueConstraint(
            "tenant_id",
            "source_system",
            "resource_type",
            name="uq_source_freshness_policy_source_resource",
        ),
    )
    op.create_index(
        "ix_source_freshness_policy_active", "source_freshness_policies", ["tenant_id", "active"]
    )
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE source_freshness_policies ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE source_freshness_policies FORCE ROW LEVEL SECURITY")
        op.execute(
            "CREATE POLICY tenant_isolation ON source_freshness_policies "
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("DROP POLICY IF EXISTS tenant_isolation ON source_freshness_policies")
        op.execute("ALTER TABLE source_freshness_policies NO FORCE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE source_freshness_policies DISABLE ROW LEVEL SECURITY")
    op.drop_table("source_freshness_policies")
