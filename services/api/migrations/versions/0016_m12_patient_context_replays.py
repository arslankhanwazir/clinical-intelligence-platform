"""M12: immutable synthetic patient/encounter context replay snapshots.

Revision ID: 0016_m12_patient_context_replays
Revises: 0015_m12_model_digest
"""

from alembic import op
import sqlalchemy as sa

revision = "0016_m12_patient_context_replays"
down_revision = "0015_m12_model_digest"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "patient_context_replays",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(36), nullable=False),
        sa.Column("patient_id", sa.String(36), nullable=False),
        sa.Column("encounter_id", sa.String(36), nullable=False),
        sa.Column("actor_sub", sa.String(255), nullable=False),
        sa.Column("request_id", sa.String(80), nullable=False),
        sa.Column("scope", sa.String(80), nullable=False),
        sa.Column("snapshot_version", sa.String(80), nullable=False),
        sa.Column("snapshot_sha256", sa.String(64), nullable=False),
        sa.Column("snapshot_json", sa.JSON(), nullable=False),
        sa.Column("resource_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["tenant_id", "patient_id"],
            ["patients.tenant_id", "patients.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "encounter_id"],
            ["encounters.tenant_id", "encounters.id"],
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint("tenant_id", "id", name="uq_patient_context_replays_tenant_id"),
    )
    op.create_index(
        "ix_patient_context_replays_tenant_patient_created",
        "patient_context_replays",
        ["tenant_id", "patient_id", "created_at"],
    )
    op.create_index(
        "ix_patient_context_replays_tenant_encounter",
        "patient_context_replays",
        ["tenant_id", "encounter_id"],
    )

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE patient_context_replays ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE patient_context_replays FORCE ROW LEVEL SECURITY")
        op.execute(
            "CREATE POLICY tenant_isolation ON patient_context_replays "
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )
        op.execute(
            "CREATE TRIGGER patient_context_replays_no_update_delete "
            "BEFORE UPDATE OR DELETE ON patient_context_replays "
            "FOR EACH ROW EXECUTE FUNCTION northstar_prevent_evidence_mutation()"
        )
    elif bind.dialect.name == "sqlite":
        op.execute(
            "CREATE TRIGGER patient_context_replays_no_update "
            "BEFORE UPDATE ON patient_context_replays "
            "BEGIN SELECT RAISE(ABORT, 'patient context replays are immutable'); END;"
        )
        op.execute(
            "CREATE TRIGGER patient_context_replays_no_delete "
            "BEFORE DELETE ON patient_context_replays "
            "BEGIN SELECT RAISE(ABORT, 'patient context replays are immutable'); END;"
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute(
            "DROP TRIGGER IF EXISTS patient_context_replays_no_update_delete "
            "ON patient_context_replays"
        )
        op.execute("DROP POLICY IF EXISTS tenant_isolation ON patient_context_replays")
        op.execute("ALTER TABLE patient_context_replays NO FORCE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE patient_context_replays DISABLE ROW LEVEL SECURITY")
    elif bind.dialect.name == "sqlite":
        op.execute("DROP TRIGGER IF EXISTS patient_context_replays_no_update")
        op.execute("DROP TRIGGER IF EXISTS patient_context_replays_no_delete")
    op.drop_index(
        "ix_patient_context_replays_tenant_encounter", table_name="patient_context_replays"
    )
    op.drop_index(
        "ix_patient_context_replays_tenant_patient_created", table_name="patient_context_replays"
    )
    op.drop_table("patient_context_replays")
