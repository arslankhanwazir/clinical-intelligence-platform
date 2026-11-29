"""M7 immutable original evidence document blob records.

Revision ID: 0010_m7_evidence_document_blobs
Revises: 0009_m7_evidence_registry
"""

from alembic import op
import sqlalchemy as sa

revision = "0010_m7_evidence_document_blobs"
down_revision = "0009_m7_evidence_registry"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "evidence_document_blobs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(36), nullable=False),
        sa.Column("source_version_id", sa.String(36), nullable=False),
        sa.Column("storage_key", sa.String(500), nullable=False, unique=True),
        sa.Column("media_type", sa.String(100), nullable=False),
        sa.Column("content_sha256", sa.String(64), nullable=False),
        sa.Column("byte_size", sa.BigInteger(), nullable=False),
        sa.Column("page_count", sa.Integer(), nullable=False),
        sa.Column("ingested_by", sa.String(255), nullable=False),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "source_version_id"],
            ["evidence_source_versions.tenant_id", "evidence_source_versions.id"],
            ondelete="RESTRICT",
            name="fk_evidence_document_blobs_tenant_source_version",
        ),
        sa.UniqueConstraint(
            "tenant_id",
            "source_version_id",
            name="uq_evidence_document_blobs_tenant_source_version",
        ),
        sa.CheckConstraint(
            "length(content_sha256) = 64",
            name="content_hash_length",
        ),
        sa.CheckConstraint("byte_size > 0", name="positive_byte_size"),
        sa.CheckConstraint("page_count > 0", name="positive_page_count"),
        sa.CheckConstraint(
            "media_type = 'application/pdf'",
            name="supported_evidence_media_type",
        ),
    )
    op.create_index(
        "ix_evidence_document_blobs_tenant_ingested",
        "evidence_document_blobs",
        ["tenant_id", "ingested_at"],
    )

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE evidence_document_blobs ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE evidence_document_blobs FORCE ROW LEVEL SECURITY")
        op.execute(
            "CREATE POLICY tenant_isolation ON evidence_document_blobs "
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )
        op.execute(
            "CREATE TRIGGER evidence_document_blobs_no_update_delete "
            "BEFORE UPDATE OR DELETE ON evidence_document_blobs "
            "FOR EACH ROW EXECUTE FUNCTION northstar_prevent_evidence_mutation()"
        )
    elif bind.dialect.name == "sqlite":
        op.execute(
            "CREATE TRIGGER evidence_document_blobs_no_update BEFORE UPDATE "
            "ON evidence_document_blobs BEGIN SELECT RAISE(ABORT, "
            "'evidence source versions and sections are immutable'); END;"
        )
        op.execute(
            "CREATE TRIGGER evidence_document_blobs_no_delete BEFORE DELETE "
            "ON evidence_document_blobs BEGIN SELECT RAISE(ABORT, "
            "'evidence source versions and sections are immutable'); END;"
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute(
            "DROP TRIGGER IF EXISTS evidence_document_blobs_no_update_delete "
            "ON evidence_document_blobs"
        )
        op.execute(
            "DROP POLICY IF EXISTS tenant_isolation ON evidence_document_blobs"
        )
        op.execute(
            "ALTER TABLE evidence_document_blobs NO FORCE ROW LEVEL SECURITY"
        )
        op.execute(
            "ALTER TABLE evidence_document_blobs DISABLE ROW LEVEL SECURITY"
        )
    elif bind.dialect.name == "sqlite":
        op.execute("DROP TRIGGER IF EXISTS evidence_document_blobs_no_update")
        op.execute("DROP TRIGGER IF EXISTS evidence_document_blobs_no_delete")

    op.drop_index(
        "ix_evidence_document_blobs_tenant_ingested",
        table_name="evidence_document_blobs",
    )
    op.drop_table("evidence_document_blobs")
