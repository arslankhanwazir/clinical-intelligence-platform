from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class EvidenceSourceVersion(Base):
    """Immutable tenant-scoped source metadata/version record.

    Only draft/unreviewed rows are created through the current API. Rights and review fields
    are persisted for future trusted workflow integration; they are not client-controlled.
    """

    __tablename__ = "evidence_source_versions"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_evidence_source_versions_tenant_id"),
        UniqueConstraint(
            "tenant_id",
            "source_id",
            "version",
            name="uq_evidence_source_versions_tenant_source_version",
        ),
        CheckConstraint(
            "rights_state IN ('unreviewed', 'permission_required', 'not_permitted', 'cleared')",
            name="valid_rights_state",
        ),
        CheckConstraint(
            "review_state IN ('draft', 'in_review', 'approved', 'expired', 'withdrawn')",
            name="valid_review_state",
        ),
        CheckConstraint(
            "effective_to IS NULL OR effective_from IS NULL OR effective_to >= effective_from",
            name="valid_effective_window",
        ),
        CheckConstraint(
            "document_sha256 IS NULL OR length(document_sha256) = 64",
            name="document_hash_length",
        ),
        CheckConstraint("length(manifest_sha256) = 64", name="manifest_hash_length"),
        Index(
            "ix_evidence_source_versions_tenant_state",
            "tenant_id",
            "review_state",
            "created_at",
        ),
        Index(
            "ix_evidence_source_versions_tenant_source",
            "tenant_id",
            "source_id",
            "version",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(
        ForeignKey("tenants.id", ondelete="RESTRICT"), nullable=False
    )
    source_id: Mapped[str] = mapped_column(String(120), nullable=False)
    version: Mapped[str] = mapped_column(String(120), nullable=False)
    publisher: Mapped[str] = mapped_column(String(200), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    jurisdiction: Mapped[str] = mapped_column(String(120), nullable=False)
    language: Mapped[str] = mapped_column(String(40), nullable=False)
    publication_date: Mapped[date] = mapped_column(Date, nullable=False)
    effective_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    review_due_date: Mapped[date] = mapped_column(Date, nullable=False)
    licence: Mapped[str] = mapped_column(String(200), nullable=False)
    source_locator: Mapped[str] = mapped_column(String(2000), nullable=False)
    rights_state: Mapped[str] = mapped_column(String(32), nullable=False, default="unreviewed")
    rights_evidence_reference: Mapped[str | None] = mapped_column(String(500), nullable=True)
    review_state: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    reviewed_by: Mapped[str | None] = mapped_column(String(255), nullable=True)
    reviewed_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    review_reference: Mapped[str | None] = mapped_column(String(500), nullable=True)
    document_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    synthetic_fixture_only: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    manifest_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    manifest_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_by: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class EvidenceSection(Base):
    """Immutable extracted section/chunk with original page and source-version lineage."""

    __tablename__ = "evidence_sections"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "source_version_id"],
            ["evidence_source_versions.tenant_id", "evidence_source_versions.id"],
            ondelete="RESTRICT",
            name="fk_evidence_sections_tenant_source_version",
        ),
        UniqueConstraint(
            "tenant_id",
            "source_version_id",
            "section_locator",
            "chunk_index",
            name="uq_evidence_sections_tenant_source_locator_chunk",
        ),
        CheckConstraint("page_number >= 1", name="valid_page_number"),
        CheckConstraint("chunk_index >= 1", name="valid_chunk_index"),
        CheckConstraint("length(chunk_sha256) = 64", name="chunk_hash_length"),
        Index(
            "ix_evidence_sections_tenant_source_page",
            "tenant_id",
            "source_version_id",
            "page_number",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), nullable=False)
    source_version_id: Mapped[str] = mapped_column(String(36), nullable=False)
    page_number: Mapped[int] = mapped_column(nullable=False)
    section_title: Mapped[str] = mapped_column(String(300), nullable=False)
    section_locator: Mapped[str] = mapped_column(String(400), nullable=False)
    chunk_index: Mapped[int] = mapped_column(nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    chunk_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class EvidenceDocumentBlob(Base):
    """Immutable record linking one approved source version to its original stored PDF bytes."""

    __tablename__ = "evidence_document_blobs"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "source_version_id"],
            ["evidence_source_versions.tenant_id", "evidence_source_versions.id"],
            ondelete="RESTRICT",
            name="fk_evidence_document_blobs_tenant_source_version",
        ),
        UniqueConstraint(
            "tenant_id",
            "source_version_id",
            name="uq_evidence_document_blobs_tenant_source_version",
        ),
        CheckConstraint("length(content_sha256) = 64", name="content_hash_length"),
        CheckConstraint("byte_size > 0", name="positive_byte_size"),
        CheckConstraint("page_count > 0", name="positive_page_count"),
        CheckConstraint(
            "media_type = 'application/pdf'",
            name="supported_evidence_media_type",
        ),
        Index(
            "ix_evidence_document_blobs_tenant_ingested",
            "tenant_id",
            "ingested_at",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), nullable=False)
    source_version_id: Mapped[str] = mapped_column(String(36), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    media_type: Mapped[str] = mapped_column(String(100), nullable=False)
    content_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    byte_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    page_count: Mapped[int] = mapped_column(nullable=False)
    ingested_by: Mapped[str] = mapped_column(String(255), nullable=False)
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class EvidenceSourceWorkflowEvent(Base):
    """Append-only, hash-linked rights and review lifecycle record for a source version."""

    __tablename__ = "evidence_source_workflow_events"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "source_version_id"],
            ["evidence_source_versions.tenant_id", "evidence_source_versions.id"],
            ondelete="RESTRICT",
            name="fk_evidence_source_workflow_tenant_source_version",
        ),
        UniqueConstraint(
            "tenant_id",
            "source_version_id",
            "sequence_no",
            name="uq_evidence_source_workflow_sequence",
        ),
        CheckConstraint(
            "event_type IN ('rights_cleared', 'rights_rejected', 'review_submitted', "
            "'approved', 'rejected', 'withdrawn', 'superseded')",
            name="valid_evidence_source_event_type",
        ),
        CheckConstraint(
            "state IN ('rights_cleared', 'rights_rejected', 'in_review', 'approved', "
            "'rejected', 'withdrawn', 'superseded')",
            name="valid_evidence_source_state",
        ),
        CheckConstraint(
            "rights_state IN ('unreviewed', 'cleared', 'not_permitted')",
            name="valid_evidence_workflow_rights_state",
        ),
        CheckConstraint("sequence_no > 0", name="positive_evidence_workflow_sequence"),
        CheckConstraint("length(previous_event_sha256) = 64", name="evidence_prev_hash_length"),
        CheckConstraint("length(event_sha256) = 64", name="evidence_event_hash_length"),
        CheckConstraint(
            "approval_sha256 IS NULL OR length(approval_sha256) = 64",
            name="evidence_approval_hash_length",
        ),
        Index(
            "ix_evidence_source_workflow_tenant_source_time",
            "tenant_id",
            "source_version_id",
            "occurred_at",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), nullable=False)
    source_version_id: Mapped[str] = mapped_column(String(36), nullable=False)
    sequence_no: Mapped[int] = mapped_column(nullable=False)
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    state: Mapped[str] = mapped_column(String(24), nullable=False)
    rights_state: Mapped[str] = mapped_column(String(24), nullable=False)
    actor_sub: Mapped[str] = mapped_column(String(255), nullable=False)
    evidence_reference: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    approval_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    related_source_version_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    previous_event_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    event_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
