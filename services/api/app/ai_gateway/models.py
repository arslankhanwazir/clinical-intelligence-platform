"""Persisted, append-only record of one AI draft decision run (M12 item 15)."""

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Index, JSON, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.evidence.models import utc_now


class DecisionRun(Base):
    """One row per draft attempt: links context, rules, evidence, model, prompt, verifier and outcome.

    The row is written in the same transaction as the audit event that references it. It is
    immutable (see migration 0012): updates and deletes are rejected by the database.
    """

    __tablename__ = "decision_runs"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_decision_runs_tenant_id"),
        Index("ix_decision_runs_tenant_created", "tenant_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), nullable=False)
    case_id: Mapped[str] = mapped_column(String(80), nullable=False)
    actor_sub: Mapped[str] = mapped_column(String(255), nullable=False)
    request_id: Mapped[str] = mapped_column(String(80), nullable=False)
    outcome: Mapped[str] = mapped_column(String(20), nullable=False)
    patient_context_snapshot_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    rule_pack_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    rule_pack_version: Mapped[str | None] = mapped_column(String(80), nullable=True)
    rule_pack_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    rule_input_snapshot_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    rule_results_status: Mapped[str] = mapped_column(String(24), nullable=False)
    evidence_refs: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    model: Mapped[str | None] = mapped_column(String(120), nullable=True)
    model_digest: Mapped[str | None] = mapped_column(String(128), nullable=True)
    prompt_version: Mapped[str] = mapped_column(String(80), nullable=False)
    verifier_version: Mapped[str] = mapped_column(String(80), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(20), nullable=False)
    verification_reasons: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    reason_codes: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    draft_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    draft_body: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
