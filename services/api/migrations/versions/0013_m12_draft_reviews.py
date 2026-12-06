"""M12 append-only clinician review decisions for AI draft runs (item 20).

Revision ID: 0013_m12_draft_reviews
Revises: 0012_m12_decision_runs
"""

import sqlalchemy as sa
from alembic import op

revision = "0013_m12_draft_reviews"
down_revision = "0012_m12_decision_runs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ai_draft_reviews",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(36), nullable=False),
        sa.Column("run_id", sa.String(36), nullable=False),
        sa.Column("reviewer_sub", sa.String(255), nullable=False),
        sa.Column("request_id", sa.String(80), nullable=False),
        sa.Column("decision", sa.String(16), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("reviewed_draft_sha256", sa.String(64), nullable=False),
        sa.Column("edited_text_sha256", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["tenant_id", "run_id"],
            ["decision_runs.tenant_id", "decision_runs.id"],
            ondelete="RESTRICT",
            name="fk_ai_draft_reviews_tenant_run",
        ),
        sa.UniqueConstraint("tenant_id", "run_id", name="uq_ai_draft_reviews_tenant_run"),
        sa.UniqueConstraint("tenant_id", "id", name="uq_ai_draft_reviews_tenant_id"),
    )
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE ai_draft_reviews ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE ai_draft_reviews FORCE ROW LEVEL SECURITY")
        op.execute(
            "CREATE POLICY tenant_isolation ON ai_draft_reviews "
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )
        op.execute(
            "CREATE TRIGGER ai_draft_reviews_no_update_delete "
            "BEFORE UPDATE OR DELETE ON ai_draft_reviews "
            "FOR EACH ROW EXECUTE FUNCTION northstar_prevent_evidence_mutation()"
        )
    elif bind.dialect.name == "sqlite":
        op.execute(
            "CREATE TRIGGER ai_draft_reviews_no_update BEFORE UPDATE ON ai_draft_reviews "
            "BEGIN SELECT RAISE(ABORT, 'draft reviews are immutable'); END;"
        )
        op.execute(
            "CREATE TRIGGER ai_draft_reviews_no_delete BEFORE DELETE ON ai_draft_reviews "
            "BEGIN SELECT RAISE(ABORT, 'draft reviews are immutable'); END;"
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("DROP TRIGGER IF EXISTS ai_draft_reviews_no_update_delete ON ai_draft_reviews")
        op.execute("DROP POLICY IF EXISTS tenant_isolation ON ai_draft_reviews")
        op.execute("ALTER TABLE ai_draft_reviews NO FORCE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE ai_draft_reviews DISABLE ROW LEVEL SECURITY")
    elif bind.dialect.name == "sqlite":
        op.execute("DROP TRIGGER IF EXISTS ai_draft_reviews_no_update")
        op.execute("DROP TRIGGER IF EXISTS ai_draft_reviews_no_delete")
    op.drop_table("ai_draft_reviews")
