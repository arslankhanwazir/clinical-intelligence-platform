"""M12 append-only decision-run records linking context, rules, evidence, model and verifier.

Revision ID: 0012_m12_decision_runs
Revises: 0011_m7_evidence_workflow
"""

from alembic import op
import sqlalchemy as sa

revision = "0012_m12_decision_runs"
down_revision = "0011_m7_evidence_workflow"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "decision_runs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(36), nullable=False),
        sa.Column("case_id", sa.String(80), nullable=False),
        sa.Column("actor_sub", sa.String(255), nullable=False),
        sa.Column("request_id", sa.String(80), nullable=False),
        sa.Column("outcome", sa.String(20), nullable=False),
        sa.Column("patient_context_snapshot_sha256", sa.String(64), nullable=False),
        sa.Column("rule_pack_id", sa.String(120), nullable=True),
        sa.Column("rule_pack_version", sa.String(80), nullable=True),
        sa.Column("rule_pack_sha256", sa.String(64), nullable=True),
        sa.Column("rule_input_snapshot_sha256", sa.String(64), nullable=True),
        sa.Column("rule_results_status", sa.String(24), nullable=False),
        sa.Column("evidence_refs", sa.JSON(), nullable=False),
        sa.Column("model", sa.String(120), nullable=True),
        sa.Column("prompt_version", sa.String(80), nullable=False),
        sa.Column("verifier_version", sa.String(80), nullable=False),
        sa.Column("verification_status", sa.String(20), nullable=False),
        sa.Column("verification_reasons", sa.JSON(), nullable=False),
        sa.Column("reason_codes", sa.JSON(), nullable=False),
        sa.Column("draft_sha256", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tenant_id", "id", name="uq_decision_runs_tenant_id"),
    )
    op.create_index(
        "ix_decision_runs_tenant_created", "decision_runs", ["tenant_id", "created_at"]
    )

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE decision_runs ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE decision_runs FORCE ROW LEVEL SECURITY")
        op.execute(
            "CREATE POLICY tenant_isolation ON decision_runs "
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )
        op.execute(
            "CREATE TRIGGER decision_runs_no_update_delete "
            "BEFORE UPDATE OR DELETE ON decision_runs "
            "FOR EACH ROW EXECUTE FUNCTION northstar_prevent_evidence_mutation()"
        )
    elif bind.dialect.name == "sqlite":
        op.execute(
            "CREATE TRIGGER decision_runs_no_update BEFORE UPDATE ON decision_runs "
            "BEGIN SELECT RAISE(ABORT, 'decision runs are immutable'); END;"
        )
        op.execute(
            "CREATE TRIGGER decision_runs_no_delete BEFORE DELETE ON decision_runs "
            "BEGIN SELECT RAISE(ABORT, 'decision runs are immutable'); END;"
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("DROP TRIGGER IF EXISTS decision_runs_no_update_delete ON decision_runs")
        op.execute("DROP POLICY IF EXISTS tenant_isolation ON decision_runs")
        op.execute("ALTER TABLE decision_runs NO FORCE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE decision_runs DISABLE ROW LEVEL SECURITY")
    elif bind.dialect.name == "sqlite":
        op.execute("DROP TRIGGER IF EXISTS decision_runs_no_update")
        op.execute("DROP TRIGGER IF EXISTS decision_runs_no_delete")
    op.drop_index("ix_decision_runs_tenant_created", table_name="decision_runs")
    op.drop_table("decision_runs")
