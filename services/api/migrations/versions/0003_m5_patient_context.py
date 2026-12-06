"""M5 synthetic patient context, provenance, grants and data-quality records.

Revision ID: 0003_m5_patient_context
Revises: 0002_m4_rate_limits
"""

from alembic import op
import sqlalchemy as sa

revision = "0003_m5_patient_context"
down_revision = "0002_m4_rate_limits"
branch_labels = None
depends_on = None


def _create_table(name, *columns, constraints=()):
    op.create_table(name, *columns, *constraints)


def upgrade() -> None:
    _create_table(
        "import_batches",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(36),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "site_id", sa.String(36), sa.ForeignKey("sites.id", ondelete="RESTRICT"), nullable=True
        ),
        sa.Column("actor_sub", sa.String(255), nullable=False),
        sa.Column("source_system", sa.String(120), nullable=False),
        sa.Column("import_format", sa.String(30), nullable=False),
        sa.Column("schema_version", sa.String(40), nullable=False),
        sa.Column("transform_version", sa.String(80), nullable=False),
        sa.Column("idempotency_key", sa.String(120), nullable=False),
        sa.Column("payload_sha256", sa.String(64), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("accepted_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("duplicate_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("rejected_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "received_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("correlation_id", sa.String(80), nullable=False),
        sa.UniqueConstraint("tenant_id", "id", name="uq_import_batches_tenant_id"),
        sa.UniqueConstraint(
            "tenant_id", "idempotency_key", name="uq_import_batches_tenant_idempotency"
        ),
    )
    op.create_index(
        "ix_import_batches_tenant_received", "import_batches", ["tenant_id", "received_at"]
    )

    _create_table(
        "source_records",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(36), nullable=False),
        sa.Column("import_batch_id", sa.String(36), nullable=False),
        sa.Column("source_system", sa.String(120), nullable=False),
        sa.Column("source_resource_type", sa.String(60), nullable=False),
        sa.Column("source_record_id", sa.String(255), nullable=False),
        sa.Column("source_version_id", sa.String(160), nullable=False),
        sa.Column("source_last_updated_at", sa.String(80), nullable=True),
        sa.Column("source_recorded_at", sa.String(80), nullable=True),
        sa.Column("effective_time", sa.String(100), nullable=True),
        sa.Column(
            "received_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("payload_sha256", sa.String(64), nullable=False),
        sa.Column("transform_version", sa.String(80), nullable=False),
        sa.Column("original_payload", sa.JSON(), nullable=False),
        sa.UniqueConstraint("tenant_id", "id", name="uq_source_records_tenant_id"),
        sa.UniqueConstraint(
            "tenant_id",
            "source_system",
            "source_resource_type",
            "source_record_id",
            "source_version_id",
            "payload_sha256",
            name="uq_source_records_identity_version_hash",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "import_batch_id"],
            ["import_batches.tenant_id", "import_batches.id"],
            ondelete="RESTRICT",
        ),
    )
    op.create_index(
        "ix_source_records_lookup",
        "source_records",
        ["tenant_id", "source_system", "source_resource_type", "source_record_id"],
    )
    op.create_index("ix_source_records_batch", "source_records", ["tenant_id", "import_batch_id"])

    # All clinical projections have tenant-scoped source provenance and patient references.
    _create_table(
        "patients",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(36),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "site_id", sa.String(36), sa.ForeignKey("sites.id", ondelete="RESTRICT"), nullable=True
        ),
        sa.Column("source_system", sa.String(120), nullable=False),
        sa.Column("source_patient_id", sa.String(255), nullable=False),
        sa.Column("source_record_id", sa.String(36), nullable=False),
        sa.Column("synthetic", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("resource_data", sa.JSON(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.UniqueConstraint("tenant_id", "id", name="uq_patients_tenant_id"),
        sa.UniqueConstraint(
            "tenant_id", "source_system", "source_patient_id", name="uq_patients_source_identity"
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "source_record_id"],
            ["source_records.tenant_id", "source_records.id"],
            ondelete="RESTRICT",
        ),
    )
    op.create_index("ix_patients_tenant_site", "patients", ["tenant_id", "site_id"])

    for table, extra_columns, extra_constraints, indexes in [
        (
            "encounters",
            [
                sa.Column("status", sa.String(40), nullable=True),
                sa.Column("period_start", sa.String(80), nullable=True),
                sa.Column("period_end", sa.String(80), nullable=True),
            ],
            [
                sa.UniqueConstraint("tenant_id", "id", name="uq_encounters_tenant_id"),
                sa.UniqueConstraint(
                    "tenant_id", "source_system", "source_record_id", name="uq_encounters_source"
                ),
                sa.ForeignKeyConstraint(
                    ["tenant_id", "patient_id"],
                    ["patients.tenant_id", "patients.id"],
                    ondelete="RESTRICT",
                ),
            ],
            [("ix_encounters_patient", ["tenant_id", "patient_id"])],
        ),
        (
            "observations",
            [
                sa.Column("encounter_id", sa.String(36), nullable=True),
                sa.Column("code_system", sa.String(255), nullable=True),
                sa.Column("code", sa.String(255), nullable=True),
                sa.Column("effective_at", sa.String(100), nullable=True),
                sa.Column("value_data", sa.JSON(), nullable=True),
                sa.Column("original_unit", sa.String(100), nullable=True),
                sa.Column("normalized_value", sa.JSON(), nullable=True),
                sa.Column("normalized_unit", sa.String(100), nullable=True),
            ],
            [
                sa.UniqueConstraint("tenant_id", "id", name="uq_observations_tenant_id"),
                sa.UniqueConstraint(
                    "tenant_id", "source_system", "source_record_id", name="uq_observations_source"
                ),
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
            ],
            [
                ("ix_observations_patient_effective", ["tenant_id", "patient_id", "effective_at"]),
                ("ix_observations_code", ["tenant_id", "code_system", "code"]),
            ],
        ),
        (
            "medication_statements",
            [
                sa.Column("encounter_id", sa.String(36), nullable=True),
                sa.Column("status", sa.String(40), nullable=True),
                sa.Column("effective_start", sa.String(80), nullable=True),
                sa.Column("effective_end", sa.String(80), nullable=True),
            ],
            [
                sa.UniqueConstraint("tenant_id", "id", name="uq_medication_statements_tenant_id"),
                sa.UniqueConstraint(
                    "tenant_id",
                    "source_system",
                    "source_record_id",
                    name="uq_medication_statements_source",
                ),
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
            ],
            [("ix_medication_statements_patient", ["tenant_id", "patient_id"])],
        ),
        (
            "allergy_intolerances",
            [],
            [
                sa.UniqueConstraint("tenant_id", "id", name="uq_allergy_intolerances_tenant_id"),
                sa.UniqueConstraint(
                    "tenant_id",
                    "source_system",
                    "source_record_id",
                    name="uq_allergy_intolerances_source",
                ),
                sa.ForeignKeyConstraint(
                    ["tenant_id", "patient_id"],
                    ["patients.tenant_id", "patients.id"],
                    ondelete="RESTRICT",
                ),
            ],
            [("ix_allergy_intolerances_patient", ["tenant_id", "patient_id"])],
        ),
        (
            "conditions",
            [
                sa.Column("encounter_id", sa.String(36), nullable=True),
            ],
            [
                sa.UniqueConstraint("tenant_id", "id", name="uq_conditions_tenant_id"),
                sa.UniqueConstraint(
                    "tenant_id", "source_system", "source_record_id", name="uq_conditions_source"
                ),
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
            ],
            [("ix_conditions_patient", ["tenant_id", "patient_id"])],
        ),
    ]:
        cols = [
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("tenant_id", sa.String(36), nullable=False),
            sa.Column(
                "site_id",
                sa.String(36),
                sa.ForeignKey("sites.id", ondelete="RESTRICT"),
                nullable=True,
            ),
            sa.Column("source_system", sa.String(120), nullable=False),
            sa.Column("source_record_id", sa.String(36), nullable=False),
            sa.Column("patient_id", sa.String(36), nullable=False),
            *extra_columns,
            sa.Column("resource_data", sa.JSON(), nullable=False),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.func.now(),
            ),
            sa.ForeignKeyConstraint(
                ["tenant_id", "source_record_id"],
                ["source_records.tenant_id", "source_records.id"],
                ondelete="RESTRICT",
            ),
            *extra_constraints,
        ]
        _create_table(table, *cols)
        for name, columns in indexes:
            op.create_index(name, table, columns)

    _create_table(
        "patient_access_grants",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(36), nullable=False),
        sa.Column("patient_id", sa.String(36), nullable=False),
        sa.Column(
            "site_id", sa.String(36), sa.ForeignKey("sites.id", ondelete="RESTRICT"), nullable=True
        ),
        sa.Column("subject", sa.String(255), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="active"),
        sa.Column("valid_from", sa.DateTime(timezone=True), nullable=True),
        sa.Column("valid_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.UniqueConstraint("tenant_id", "id", name="uq_patient_access_grants_tenant_id"),
        sa.ForeignKeyConstraint(
            ["tenant_id", "patient_id"], ["patients.tenant_id", "patients.id"], ondelete="CASCADE"
        ),
    )
    op.create_index(
        "ix_patient_access_subject", "patient_access_grants", ["tenant_id", "subject", "status"]
    )

    _create_table(
        "data_quality_flags",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(36), nullable=False),
        sa.Column("patient_id", sa.String(36), nullable=True),
        sa.Column("source_record_id", sa.String(36), nullable=False),
        sa.Column("resource_type", sa.String(60), nullable=False),
        sa.Column("resource_internal_id", sa.String(36), nullable=True),
        sa.Column("flag_code", sa.String(30), nullable=False),
        sa.Column("field_path", sa.String(255), nullable=True),
        sa.Column("reason", sa.String(255), nullable=False),
        sa.Column("source_refs", sa.JSON(), nullable=False),
        sa.Column("policy_version", sa.String(80), nullable=False),
        sa.Column(
            "detected_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.UniqueConstraint("tenant_id", "id", name="uq_data_quality_flags_tenant_id"),
        sa.ForeignKeyConstraint(
            ["tenant_id", "patient_id"], ["patients.tenant_id", "patients.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "source_record_id"],
            ["source_records.tenant_id", "source_records.id"],
            ondelete="RESTRICT",
        ),
    )
    op.create_index(
        "ix_data_quality_patient", "data_quality_flags", ["tenant_id", "patient_id", "detected_at"]
    )

    bind = op.get_bind()
    tables = [
        "import_batches",
        "source_records",
        "patients",
        "encounters",
        "observations",
        "medication_statements",
        "allergy_intolerances",
        "conditions",
        "patient_access_grants",
        "data_quality_flags",
    ]
    if bind.dialect.name == "postgresql":
        for table in tables:
            op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
            op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
            op.execute(
                f"CREATE POLICY tenant_isolation ON {table} "
                "USING (tenant_id = current_setting('app.tenant_id', true)) "
                "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
            )
        op.execute("""
            CREATE FUNCTION northstar_prevent_source_record_mutation() RETURNS trigger AS $$
            BEGIN RAISE EXCEPTION 'source_records are immutable'; END;
            $$ LANGUAGE plpgsql;
        """)
        op.execute("""
            CREATE TRIGGER source_records_no_update_delete
            BEFORE UPDATE OR DELETE ON source_records
            FOR EACH ROW EXECUTE FUNCTION northstar_prevent_source_record_mutation();
        """)
    elif bind.dialect.name == "sqlite":
        op.execute("""
            CREATE TRIGGER source_records_no_update
            BEFORE UPDATE ON source_records
            BEGIN SELECT RAISE(ABORT, 'source_records are immutable'); END;
        """)
        op.execute("""
            CREATE TRIGGER source_records_no_delete
            BEFORE DELETE ON source_records
            BEGIN SELECT RAISE(ABORT, 'source_records are immutable'); END;
        """)


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("DROP TRIGGER IF EXISTS source_records_no_update_delete ON source_records")
        op.execute("DROP FUNCTION IF EXISTS northstar_prevent_source_record_mutation()")
        tables = [
            "data_quality_flags",
            "patient_access_grants",
            "conditions",
            "allergy_intolerances",
            "medication_statements",
            "observations",
            "encounters",
            "patients",
            "source_records",
            "import_batches",
        ]
        for table in tables:
            op.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {table}")
            op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
            op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")
    elif bind.dialect.name == "sqlite":
        op.execute("DROP TRIGGER IF EXISTS source_records_no_update")
        op.execute("DROP TRIGGER IF EXISTS source_records_no_delete")
    for table in [
        "data_quality_flags",
        "patient_access_grants",
        "conditions",
        "allergy_intolerances",
        "medication_statements",
        "observations",
        "encounters",
        "patients",
        "source_records",
        "import_batches",
    ]:
        op.drop_table(table)
