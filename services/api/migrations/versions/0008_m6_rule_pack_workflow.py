"""M6 append-only rule-pack workflow history.

Revision ID: 0008_m6_rule_pack_workflow
Revises: 0007_m6_rule_pack_versions
"""

from alembic import op
import sqlalchemy as sa

revision = "0008_m6_rule_pack_workflow"
down_revision = "0007_m6_rule_pack_versions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "rule_pack_workflow_events",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(36), nullable=False),
        sa.Column("rule_pack_version_id", sa.String(36), nullable=False),
        sa.Column("sequence_no", sa.Integer(), nullable=False),
        sa.Column("event_type", sa.String(40), nullable=False),
        sa.Column("from_state", sa.String(20), nullable=False),
        sa.Column("to_state", sa.String(20), nullable=False),
        sa.Column("manifest_sha256", sa.String(64), nullable=False),
        sa.Column("previous_event_sha256", sa.String(64), nullable=False),
        sa.Column("event_sha256", sa.String(64), nullable=False),
        sa.Column("actor_sub", sa.String(255), nullable=False),
        sa.Column("approval_reference", sa.String(80), nullable=True),
        sa.Column("reason", sa.String(500), nullable=True),
        sa.Column(
            "occurred_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "rule_pack_version_id"],
            ["rule_pack_versions.tenant_id", "rule_pack_versions.id"],
            ondelete="CASCADE",
            name="fk_rule_pack_workflow_events_tenant_pack",
        ),
        sa.UniqueConstraint(
            "tenant_id",
            "id",
            name="uq_rule_pack_workflow_events_tenant_id",
        ),
        sa.UniqueConstraint(
            "tenant_id",
            "rule_pack_version_id",
            "sequence_no",
            name="uq_rule_pack_workflow_event_sequence",
        ),
        sa.CheckConstraint(
            "event_type IN ("
            "'submitted_for_review', 'approved', 'rejected', 'activated', "
            "'deactivated_for_replacement', 'deactivated_for_rollback', 'rolled_back', 'retired'"
            ")",
            name="ck_rule_pack_workflow_events_valid_event_type",
        ),
        sa.CheckConstraint(
            "from_state IN ('draft', 'in_review', 'approved', 'active', 'rejected', 'retired')",
            name="ck_rule_pack_workflow_events_valid_from_state",
        ),
        sa.CheckConstraint(
            "to_state IN ('draft', 'in_review', 'approved', 'active', 'rejected', 'retired')",
            name="ck_rule_pack_workflow_events_valid_to_state",
        ),
        sa.CheckConstraint(
            "length(manifest_sha256) = 64",
            name="ck_rule_pack_workflow_events_manifest_hash_length",
        ),
        sa.CheckConstraint(
            "length(previous_event_sha256) = 64",
            name="ck_rule_pack_workflow_events_previous_hash_length",
        ),
        sa.CheckConstraint(
            "length(event_sha256) = 64",
            name="ck_rule_pack_workflow_events_event_hash_length",
        ),
        sa.CheckConstraint(
            "sequence_no > 0",
            name="ck_rule_pack_workflow_events_positive_sequence_no",
        ),
    )
    op.create_index(
        "ix_rule_pack_workflow_events_tenant_pack_time",
        "rule_pack_workflow_events",
        ["tenant_id", "rule_pack_version_id", "occurred_at"],
    )

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE rule_pack_workflow_events ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE rule_pack_workflow_events FORCE ROW LEVEL SECURITY")
        op.execute(
            "CREATE POLICY tenant_isolation ON rule_pack_workflow_events "
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )
        op.execute("""
            CREATE FUNCTION northstar_prevent_rule_pack_workflow_event_mutation()
            RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'rule_pack_workflow_events are immutable; append a new event';
            END;
            $$ LANGUAGE plpgsql;
        """)
        op.execute("""
            CREATE TRIGGER rule_pack_workflow_events_no_update_delete
            BEFORE UPDATE OR DELETE ON rule_pack_workflow_events
            FOR EACH ROW EXECUTE FUNCTION northstar_prevent_rule_pack_workflow_event_mutation();
        """)
    elif bind.dialect.name == "sqlite":
        op.execute("""
            CREATE TRIGGER rule_pack_workflow_events_no_update
            BEFORE UPDATE ON rule_pack_workflow_events
            BEGIN SELECT RAISE(ABORT, 'rule_pack_workflow_events are immutable'); END;
        """)
        op.execute("""
            CREATE TRIGGER rule_pack_workflow_events_no_delete
            BEFORE DELETE ON rule_pack_workflow_events
            BEGIN SELECT RAISE(ABORT, 'rule_pack_workflow_events are immutable'); END;
        """)


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute(
            "DROP TRIGGER IF EXISTS rule_pack_workflow_events_no_update_delete "
            "ON rule_pack_workflow_events"
        )
        op.execute(
            "DROP FUNCTION IF EXISTS northstar_prevent_rule_pack_workflow_event_mutation()"
        )
        op.execute("DROP POLICY IF EXISTS tenant_isolation ON rule_pack_workflow_events")
        op.execute(
            "ALTER TABLE rule_pack_workflow_events NO FORCE ROW LEVEL SECURITY"
        )
        op.execute(
            "ALTER TABLE rule_pack_workflow_events DISABLE ROW LEVEL SECURITY"
        )
    elif bind.dialect.name == "sqlite":
        op.execute("DROP TRIGGER IF EXISTS rule_pack_workflow_events_no_update")
        op.execute("DROP TRIGGER IF EXISTS rule_pack_workflow_events_no_delete")

    op.drop_index(
        "ix_rule_pack_workflow_events_tenant_pack_time",
        table_name="rule_pack_workflow_events",
    )
    op.drop_table("rule_pack_workflow_events")
