"""M7 tenant-scoped immutable evidence source registry and sections.

Revision ID: 0009_m7_evidence_registry
Revises: 0007_m6_rule_pack_versions
"""

from alembic import op
import sqlalchemy as sa

revision = "0009_m7_evidence_registry"
down_revision = "0008_m6_rule_pack_workflow"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "evidence_source_versions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(36),
            sa.ForeignKey("tenants.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("source_id", sa.String(120), nullable=False),
        sa.Column("version", sa.String(120), nullable=False),
        sa.Column("publisher", sa.String(200), nullable=False),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("jurisdiction", sa.String(120), nullable=False),
        sa.Column("language", sa.String(40), nullable=False),
        sa.Column("publication_date", sa.Date(), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=True),
        sa.Column("effective_to", sa.Date(), nullable=True),
        sa.Column("review_due_date", sa.Date(), nullable=False),
        sa.Column("licence", sa.String(200), nullable=False),
        sa.Column("source_locator", sa.String(2000), nullable=False),
        sa.Column("rights_state", sa.String(32), nullable=False, server_default="unreviewed"),
        sa.Column("rights_evidence_reference", sa.String(500), nullable=True),
        sa.Column("review_state", sa.String(32), nullable=False, server_default="draft"),
        sa.Column("reviewed_by", sa.String(255), nullable=True),
        sa.Column("reviewed_at", sa.Date(), nullable=True),
        sa.Column("review_reference", sa.String(500), nullable=True),
        sa.Column("document_sha256", sa.String(64), nullable=True),
        sa.Column("synthetic_fixture_only", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("manifest_sha256", sa.String(64), nullable=False),
        sa.Column("manifest_json", sa.JSON(), nullable=False),
        sa.Column("created_by", sa.String(255), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint(
            "tenant_id", "id", name="uq_evidence_source_versions_tenant_id"
        ),
        sa.UniqueConstraint(
            "tenant_id",
            "source_id",
            "version",
            name="uq_evidence_source_versions_tenant_source_version",
        ),
        sa.CheckConstraint(
            "rights_state IN ('unreviewed', 'permission_required', 'not_permitted', 'cleared')",
            name="valid_rights_state",
        ),
        sa.CheckConstraint(
            "review_state IN ('draft', 'in_review', 'approved', 'expired', 'withdrawn')",
            name="valid_review_state",
        ),
        sa.CheckConstraint(
            "effective_to IS NULL OR effective_from IS NULL OR effective_to >= effective_from",
            name="valid_effective_window",
        ),
        sa.CheckConstraint(
            "document_sha256 IS NULL OR length(document_sha256) = 64",
            name="document_hash_length",
        ),
        sa.CheckConstraint(
            "length(manifest_sha256) = 64",
            name="manifest_hash_length",
        ),
    )
    op.create_index(
        "ix_evidence_source_versions_tenant_state",
        "evidence_source_versions",
        ["tenant_id", "review_state", "created_at"],
    )
    op.create_index(
        "ix_evidence_source_versions_tenant_source",
        "evidence_source_versions",
        ["tenant_id", "source_id", "version"],
    )

    op.create_table(
        "evidence_sections",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(36), nullable=False),
        sa.Column("source_version_id", sa.String(36), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=False),
        sa.Column("section_title", sa.String(300), nullable=False),
        sa.Column("section_locator", sa.String(400), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("chunk_sha256", sa.String(64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "source_version_id"],
            ["evidence_source_versions.tenant_id", "evidence_source_versions.id"],
            ondelete="RESTRICT",
            name="fk_evidence_sections_tenant_source_version",
        ),
        sa.UniqueConstraint(
            "tenant_id",
            "source_version_id",
            "section_locator",
            "chunk_index",
            name="uq_evidence_sections_tenant_source_locator_chunk",
        ),
        sa.CheckConstraint("page_number >= 1", name="valid_page_number"),
        sa.CheckConstraint("chunk_index >= 1", name="valid_chunk_index"),
        sa.CheckConstraint("length(chunk_sha256) = 64", name="chunk_hash_length"),
    )
    op.create_index(
        "ix_evidence_sections_tenant_source_page",
        "evidence_sections",
        ["tenant_id", "source_version_id", "page_number"],
    )

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for table in ("evidence_source_versions", "evidence_sections"):
            op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
            op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
            op.execute(
                f"CREATE POLICY tenant_isolation ON {table} "
                "USING (tenant_id = current_setting('app.tenant_id', true)) "
                "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
            )
        op.execute("""
            CREATE FUNCTION northstar_prevent_evidence_mutation() RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'evidence source versions and sections are immutable';
            END;
            $$ LANGUAGE plpgsql;
        """)
        for table in ("evidence_source_versions", "evidence_sections"):
            op.execute(
                f"CREATE TRIGGER {table}_no_update_delete "
                f"BEFORE UPDATE OR DELETE ON {table} "
                "FOR EACH ROW EXECUTE FUNCTION northstar_prevent_evidence_mutation()"
            )
    elif bind.dialect.name == "sqlite":
        for table in ("evidence_source_versions", "evidence_sections"):
            op.execute(
                f"CREATE TRIGGER {table}_no_update BEFORE UPDATE ON {table} "
                "BEGIN SELECT RAISE(ABORT, 'evidence source versions and sections are immutable'); END;"
            )
            op.execute(
                f"CREATE TRIGGER {table}_no_delete BEFORE DELETE ON {table} "
                "BEGIN SELECT RAISE(ABORT, 'evidence source versions and sections are immutable'); END;"
            )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for table in ("evidence_source_versions", "evidence_sections"):
            op.execute(f"DROP TRIGGER IF EXISTS {table}_no_update_delete ON {table}")
            op.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {table}")
            op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
            op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")
        op.execute("DROP FUNCTION IF EXISTS northstar_prevent_evidence_mutation()")
    elif bind.dialect.name == "sqlite":
        for table in ("evidence_source_versions", "evidence_sections"):
            op.execute(f"DROP TRIGGER IF EXISTS {table}_no_update")
            op.execute(f"DROP TRIGGER IF EXISTS {table}_no_delete")

    op.drop_index("ix_evidence_sections_tenant_source_page", table_name="evidence_sections")
    op.drop_table("evidence_sections")
    op.drop_index(
        "ix_evidence_source_versions_tenant_source",
        table_name="evidence_source_versions",
    )
    op.drop_index(
        "ix_evidence_source_versions_tenant_state",
        table_name="evidence_source_versions",
    )
    op.drop_table("evidence_source_versions")
