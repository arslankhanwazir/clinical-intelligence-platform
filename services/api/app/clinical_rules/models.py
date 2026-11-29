from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    JSON,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class RulePackVersion(Base):
    """Immutable tenant-scoped metadata snapshot for one rule-pack version.

    The JSON manifest contains definitions and governance metadata only. It must not contain
    patient values, patient identifiers, encounter content or runtime evaluation inputs.
    """

    __tablename__ = "rule_pack_versions"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_rule_pack_versions_tenant_id"),
        UniqueConstraint(
            "tenant_id",
            "pack_id",
            "version",
            name="uq_rule_pack_versions_tenant_pack_version",
        ),
        CheckConstraint(
            "state IN ('draft', 'in_review', 'approved', 'retired')",
            name="valid_state",
        ),
        CheckConstraint(
            "effective_to IS NULL OR effective_from IS NULL OR effective_to >= effective_from",
            name="valid_effective_window",
        ),
        CheckConstraint("length(manifest_sha256) = 64", name="manifest_hash_length"),
        Index(
            "ix_rule_pack_versions_tenant_pack",
            "tenant_id",
            "pack_id",
            "created_at",
        ),
        Index(
            "ix_rule_pack_versions_tenant_pathway_state",
            "tenant_id",
            "care_pathway",
            "state",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
    )
    pack_id: Mapped[str] = mapped_column(String(80), nullable=False)
    version: Mapped[str] = mapped_column(String(80), nullable=False)
    jurisdiction: Mapped[str] = mapped_column(String(120), nullable=False)
    care_pathway: Mapped[str] = mapped_column(String(160), nullable=False)
    state: Mapped[str] = mapped_column(String(20), nullable=False)
    effective_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    manifest_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    manifest_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_by: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )



class RulePackWorkflowEvent(Base):
    """Append-only, tenant-scoped lifecycle event bound to an immutable manifest hash."""

    __tablename__ = "rule_pack_workflow_events"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "rule_pack_version_id"],
            ["rule_pack_versions.tenant_id", "rule_pack_versions.id"],
            ondelete="CASCADE",
            name="fk_rule_pack_workflow_events_tenant_pack",
        ),
        UniqueConstraint("tenant_id", "id", name="uq_rule_pack_workflow_events_tenant_id"),
        UniqueConstraint(
            "tenant_id",
            "rule_pack_version_id",
            "sequence_no",
            name="uq_rule_pack_workflow_event_sequence",
        ),
        CheckConstraint(
            "event_type IN ("
            "'submitted_for_review', 'approved', 'rejected', 'activated', "
            "'deactivated_for_replacement', 'deactivated_for_rollback', 'rolled_back', 'retired'"
            ")",
            name="valid_event_type",
        ),
        CheckConstraint(
            "from_state IN ('draft', 'in_review', 'approved', 'active', 'rejected', 'retired')",
            name="valid_from_state",
        ),
        CheckConstraint(
            "to_state IN ('draft', 'in_review', 'approved', 'active', 'rejected', 'retired')",
            name="valid_to_state",
        ),
        CheckConstraint("length(manifest_sha256) = 64", name="manifest_hash_length"),
        CheckConstraint("length(previous_event_sha256) = 64", name="previous_event_hash_length"),
        CheckConstraint("length(event_sha256) = 64", name="event_hash_length"),
        CheckConstraint("sequence_no > 0", name="positive_sequence_no"),
        Index(
            "ix_rule_pack_workflow_events_tenant_pack_time",
            "tenant_id",
            "rule_pack_version_id",
            "occurred_at",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), nullable=False)
    rule_pack_version_id: Mapped[str] = mapped_column(String(36), nullable=False)
    sequence_no: Mapped[int] = mapped_column(nullable=False)
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    from_state: Mapped[str] = mapped_column(String(20), nullable=False)
    to_state: Mapped[str] = mapped_column(String(20), nullable=False)
    manifest_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    previous_event_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    event_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_sub: Mapped[str] = mapped_column(String(255), nullable=False)
    approval_reference: Mapped[str | None] = mapped_column(String(80), nullable=True)
    reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
