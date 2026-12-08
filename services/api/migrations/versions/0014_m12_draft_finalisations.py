"""M12 append-only finalisation records for clinician-reviewed AI drafts.

Revision ID: 0014_m12_draft_finalisations
Revises: 0013_m12_draft_reviews
"""

import sqlalchemy as sa
from alembic import op

revision = "0014_m12_draft_finalisations"
down_revision = "0013_m12_draft_reviews"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ai_draft_finalisations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(36), nullable=False),
        sa.Column("run_id", sa.String(36), nullable=False),
        sa.Column("review_id", sa.String(36), nullable=False),
        sa.Column("finaliser_sub", sa.String(255), nullable=False),
        sa.Column("request_id", sa.String(80), nullable=False),
        sa.Column("finalised_draft_sha256", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["tenant_id", "run_id"],
            ["decision_runs.tenant_id", "decision_runs.id"],
            ondelete="RESTRICT",
            name="fk_ai_draft_finalisations_tenant_run",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "review_id"],
            ["ai_draft_reviews.tenant_id", "ai_draft_reviews.id"],
            ondelete="RESTRICT",
            name="fk_ai_draft_finalisations_tenant_review",
        ),
        sa.UniqueConstraint("tenant_id", "run_id", name="uq_ai_draft_finalisations_tenant_run"),
        sa.UniqueConstraint("tenant_id", "id", name="uq_ai_draft_finalisations_tenant_id"),
    )
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE ai_draft_finalisations ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE ai_draft_finalisations FORCE ROW LEVEL SECURITY")
        op.execute(
            "CREATE POLICY tenant_isolation ON ai_draft_finalisations "
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )
        op.execute(
            "CREATE TRIGGER ai_draft_finalisations_no_update_delete "
            "BEFORE UPDATE OR DELETE ON ai_draft_finalisations "
            "FOR EACH ROW EXECUTE FUNCTION northstar_prevent_evidence_mutation()"
        )
    elif bind.dialect.name == "sqlite":
        op.execute(
            "CREATE TRIGGER ai_draft_finalisations_no_update BEFORE UPDATE ON ai_draft_finalisations "
            "BEGIN SELECT RAISE(ABORT, 'draft finalisations are immutable'); END;"
        )
        op.execute(
            "CREATE TRIGGER ai_draft_finalisations_no_delete BEFORE DELETE ON ai_draft_finalisations "
            "BEGIN SELECT RAISE(ABORT, 'draft finalisations are immutable'); END;"
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute(
            "DROP TRIGGER IF EXISTS ai_draft_finalisations_no_update_delete "
            "ON ai_draft_finalisations"
        )
        op.execute("DROP POLICY IF EXISTS tenant_isolation ON ai_draft_finalisations")
        op.execute("ALTER TABLE ai_draft_finalisations NO FORCE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE ai_draft_finalisations DISABLE ROW LEVEL SECURITY")
    elif bind.dialect.name == "sqlite":
        op.execute("DROP TRIGGER IF EXISTS ai_draft_finalisations_no_update")
        op.execute("DROP TRIGGER IF EXISTS ai_draft_finalisations_no_delete")
    op.drop_table("ai_draft_finalisations")
