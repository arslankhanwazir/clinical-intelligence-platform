"""M7 append-only evidence source workflow and PostgreSQL full-text index.

Revision ID: 0011_m7_evidence_workflow
Revises: 0010_m7_evidence_document_blobs
"""

from alembic import op
import sqlalchemy as sa

revision = "0011_m7_evidence_workflow"
down_revision = "0010_m7_evidence_document_blobs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "evidence_source_workflow_events",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(36), nullable=False),
        sa.Column("source_version_id", sa.String(36), nullable=False),
        sa.Column("sequence_no", sa.Integer(), nullable=False),
        sa.Column("event_type", sa.String(40), nullable=False),
        sa.Column("state", sa.String(24), nullable=False),
        sa.Column("rights_state", sa.String(24), nullable=False),
        sa.Column("actor_sub", sa.String(255), nullable=False),
        sa.Column("evidence_reference", sa.String(1000), nullable=True),
        sa.Column("approval_sha256", sa.String(64), nullable=True),
        sa.Column("related_source_version_id", sa.String(36), nullable=True),
        sa.Column("previous_event_sha256", sa.String(64), nullable=False),
        sa.Column("event_sha256", sa.String(64), nullable=False),
        sa.Column(
            "occurred_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "source_version_id"],
            ["evidence_source_versions.tenant_id", "evidence_source_versions.id"],
            ondelete="RESTRICT",
            name="fk_evidence_source_workflow_tenant_source_version",
        ),
        sa.UniqueConstraint(
            "tenant_id", "source_version_id", "sequence_no",
            name="uq_evidence_source_workflow_sequence",
        ),
        sa.CheckConstraint(
            "event_type IN ('rights_cleared', 'rights_rejected', 'review_submitted', "
            "'approved', 'rejected', 'withdrawn', 'superseded')",
            name="valid_evidence_source_event_type",
        ),
        sa.CheckConstraint(
            "state IN ('rights_cleared', 'rights_rejected', 'in_review', 'approved', "
            "'rejected', 'withdrawn', 'superseded')",
            name="valid_evidence_source_state",
        ),
        sa.CheckConstraint(
            "rights_state IN ('unreviewed', 'cleared', 'not_permitted')",
            name="valid_evidence_workflow_rights_state",
        ),
        sa.CheckConstraint("sequence_no > 0", name="positive_evidence_workflow_sequence"),
        sa.CheckConstraint("length(previous_event_sha256) = 64", name="evidence_prev_hash_length"),
        sa.CheckConstraint("length(event_sha256) = 64", name="evidence_event_hash_length"),
        sa.CheckConstraint(
            "approval_sha256 IS NULL OR length(approval_sha256) = 64",
            name="evidence_approval_hash_length",
        ),
    )
    op.create_index(
        "ix_evidence_source_workflow_tenant_source_time",
        "evidence_source_workflow_events",
        ["tenant_id", "source_version_id", "occurred_at"],
    )

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE evidence_source_workflow_events ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE evidence_source_workflow_events FORCE ROW LEVEL SECURITY")
        op.execute(
            "CREATE POLICY tenant_isolation ON evidence_source_workflow_events "
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )
        op.execute(
            "CREATE TRIGGER evidence_source_workflow_events_no_update_delete "
            "BEFORE UPDATE OR DELETE ON evidence_source_workflow_events "
            "FOR EACH ROW EXECUTE FUNCTION northstar_prevent_evidence_mutation()"
        )
        op.execute(
            "CREATE INDEX ix_evidence_sections_text_search "
            "ON evidence_sections USING GIN (to_tsvector('simple', text))"
        )
    elif bind.dialect.name == "sqlite":
        op.execute(
            "CREATE TRIGGER evidence_source_workflow_events_no_update "
            "BEFORE UPDATE ON evidence_source_workflow_events "
            "BEGIN SELECT RAISE(ABORT, 'evidence workflow events are immutable'); END;"
        )
        op.execute(
            "CREATE TRIGGER evidence_source_workflow_events_no_delete "
            "BEFORE DELETE ON evidence_source_workflow_events "
            "BEGIN SELECT RAISE(ABORT, 'evidence workflow events are immutable'); END;"
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute(
            "DROP TRIGGER IF EXISTS evidence_source_workflow_events_no_update_delete "
            "ON evidence_source_workflow_events"
        )
        op.execute(
            "DROP POLICY IF EXISTS tenant_isolation ON evidence_source_workflow_events"
        )
        op.execute(
            "ALTER TABLE evidence_source_workflow_events NO FORCE ROW LEVEL SECURITY"
        )
        op.execute(
            "ALTER TABLE evidence_source_workflow_events DISABLE ROW LEVEL SECURITY"
        )
        op.execute("DROP INDEX IF EXISTS ix_evidence_sections_text_search")
    elif bind.dialect.name == "sqlite":
        op.execute("DROP TRIGGER IF EXISTS evidence_source_workflow_events_no_update")
        op.execute("DROP TRIGGER IF EXISTS evidence_source_workflow_events_no_delete")

    op.drop_index(
        "ix_evidence_source_workflow_tenant_source_time",
        table_name="evidence_source_workflow_events",
    )
    op.drop_table("evidence_source_workflow_events")
