"""M6 tenant-scoped immutable rule-pack version metadata.

Revision ID: 0007_m6_rule_pack_versions
Revises: 0006_m5_med_stmt_link
"""

from alembic import op
import sqlalchemy as sa

revision = "0007_m6_rule_pack_versions"
down_revision = "0006_m5_med_stmt_link"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "rule_pack_versions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(36),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("pack_id", sa.String(80), nullable=False),
        sa.Column("version", sa.String(80), nullable=False),
        sa.Column("jurisdiction", sa.String(120), nullable=False),
        sa.Column("care_pathway", sa.String(160), nullable=False),
        sa.Column("state", sa.String(20), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=True),
        sa.Column("effective_to", sa.Date(), nullable=True),
        sa.Column("manifest_sha256", sa.String(64), nullable=False),
        sa.Column("manifest_json", sa.JSON(), nullable=False),
        sa.Column("created_by", sa.String(255), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.UniqueConstraint("tenant_id", "id", name="uq_rule_pack_versions_tenant_id"),
        sa.UniqueConstraint(
            "tenant_id",
            "pack_id",
            "version",
            name="uq_rule_pack_versions_tenant_pack_version",
        ),
        sa.CheckConstraint(
            "state IN ('draft', 'in_review', 'approved', 'retired')",
            name="ck_rule_pack_versions_valid_state",
        ),
        sa.CheckConstraint(
            "effective_to IS NULL OR effective_from IS NULL OR effective_to >= effective_from",
            name="ck_rule_pack_versions_valid_effective_window",
        ),
        sa.CheckConstraint(
            "length(manifest_sha256) = 64",
            name="ck_rule_pack_versions_manifest_hash_length",
        ),
    )
    op.create_index(
        "ix_rule_pack_versions_tenant_pack",
        "rule_pack_versions",
        ["tenant_id", "pack_id", "created_at"],
    )
    op.create_index(
        "ix_rule_pack_versions_tenant_pathway_state",
        "rule_pack_versions",
        ["tenant_id", "care_pathway", "state"],
    )

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE rule_pack_versions ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE rule_pack_versions FORCE ROW LEVEL SECURITY")
        op.execute(
            "CREATE POLICY tenant_isolation ON rule_pack_versions "
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )
        op.execute("""
            CREATE FUNCTION northstar_prevent_rule_pack_version_mutation() RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'rule_pack_versions are immutable; create a new version';
            END;
            $$ LANGUAGE plpgsql;
        """)
        op.execute("""
            CREATE TRIGGER rule_pack_versions_no_update_delete
            BEFORE UPDATE OR DELETE ON rule_pack_versions
            FOR EACH ROW EXECUTE FUNCTION northstar_prevent_rule_pack_version_mutation();
        """)
    elif bind.dialect.name == "sqlite":
        op.execute("""
            CREATE TRIGGER rule_pack_versions_no_update
            BEFORE UPDATE ON rule_pack_versions
            BEGIN SELECT RAISE(ABORT, 'rule_pack_versions are immutable; create a new version'); END;
        """)
        op.execute("""
            CREATE TRIGGER rule_pack_versions_no_delete
            BEFORE DELETE ON rule_pack_versions
            BEGIN SELECT RAISE(ABORT, 'rule_pack_versions are immutable; create a new version'); END;
        """)


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute(
            "DROP TRIGGER IF EXISTS rule_pack_versions_no_update_delete ON rule_pack_versions"
        )
        op.execute("DROP FUNCTION IF EXISTS northstar_prevent_rule_pack_version_mutation()")
        op.execute("DROP POLICY IF EXISTS tenant_isolation ON rule_pack_versions")
        op.execute("ALTER TABLE rule_pack_versions NO FORCE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE rule_pack_versions DISABLE ROW LEVEL SECURITY")
    elif bind.dialect.name == "sqlite":
        op.execute("DROP TRIGGER IF EXISTS rule_pack_versions_no_update")
        op.execute("DROP TRIGGER IF EXISTS rule_pack_versions_no_delete")

    op.drop_index("ix_rule_pack_versions_tenant_pathway_state", table_name="rule_pack_versions")
    op.drop_index("ix_rule_pack_versions_tenant_pack", table_name="rule_pack_versions")
    op.drop_table("rule_pack_versions")
