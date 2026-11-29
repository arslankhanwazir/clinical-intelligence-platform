"""Governed, append-only rule-pack lifecycle transitions.

This workflow records approval evidence references; it does not itself establish a clinician's
professional registration, verify a signature, or validate a publisher licence. The identity
provider must only grant the reviewer role after the institution has verified credentials.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timezone
from typing import Literal
from uuid import uuid4

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.clinical_rules.models import RulePackVersion, RulePackWorkflowEvent
from app.db.audit import append_audit_event

WorkflowState = Literal["draft", "in_review", "approved", "active", "rejected", "retired"]


def current_workflow_state(db: Session, pack: RulePackVersion) -> WorkflowState:
    events = list_workflow_events(db, tenant_id=pack.tenant_id, pack_id=pack.id)
    if not events:
        return "draft"
    if not verify_workflow_event_chain(events, expected_manifest_sha256=pack.manifest_sha256):
        raise ValueError("rule_pack_workflow_history_integrity_failed")
    return events[-1].to_state  # type: ignore[return-value]


def list_workflow_events(
    db: Session, *, tenant_id: str, pack_id: str
) -> list[RulePackWorkflowEvent]:
    return list(
        db.scalars(
            select(RulePackWorkflowEvent)
            .where(
                RulePackWorkflowEvent.tenant_id == tenant_id,
                RulePackWorkflowEvent.rule_pack_version_id == pack_id,
            )
            .order_by(RulePackWorkflowEvent.sequence_no.asc())
        ).all()
    )


def _lock_tenant_lifecycle(db: Session, tenant_id: str) -> None:
    # Serialize state transitions per tenant so replacement/rollback cannot create two active
    # versions through concurrent requests. SQLite remains suitable for tests, not concurrency.
    if db.get_bind().dialect.name == "postgresql":
        db.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:tenant_id, 0))"),
            {"tenant_id": tenant_id},
        )


def _iso_date(value: object) -> date | None:
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError:
            return None
    return None


def _manifest_sources_versioned(manifest: dict) -> bool:
    """Require immutable M7 identities and hashes, never trust rights claims in this manifest."""
    if not isinstance(manifest, dict):
        return False
    sources = manifest.get("evidence_sources")
    if not isinstance(sources, list) or not sources:
        return False
    source_version_ids: set[str] = set()
    for source in sources:
        if not isinstance(source, dict):
            return False
        if source.get("jurisdiction") != manifest.get("jurisdiction"):
            return False
        for key in (
            "source_id",
            "source_version_id",
            "document_sha256",
            "title",
            "version",
            "locator",
        ):
            value = source.get(key)
            if not isinstance(value, str) or not value.strip():
                return False
        if len(source["source_version_id"]) != 36:
            return False
        if len(source["document_sha256"]) != 64 or any(
            character not in "0123456789abcdef" for character in source["document_sha256"]
        ):
            return False
        if source["source_version_id"] in source_version_ids:
            return False
        source_version_ids.add(source["source_version_id"])
    return True


def _assert_approvable(pack: RulePackVersion, approval_reference: str | None) -> None:
    manifest = pack.manifest_json
    if not isinstance(manifest, dict):
        raise ValueError("rule pack manifest is invalid")
    if _iso_date(manifest.get("effective_from")) is None:
        raise ValueError("rule pack effective start date is required")
    effective_to = _iso_date(manifest.get("effective_to"))
    if effective_to is None:
        raise ValueError("rule pack effective end date is required")
    if not _manifest_sources_versioned(manifest):
        raise ValueError("exact M7 source-version IDs and document hashes are required")
    if not isinstance(manifest.get("required_inputs"), list) or not manifest["required_inputs"]:
        raise ValueError("required input specification is missing")
    if not isinstance(manifest.get("rules"), list) or not manifest["rules"]:
        raise ValueError("deterministic rule specification is missing")
    if not approval_reference:
        raise ValueError("a SHA-256 reference to the signed review artifact is required")


_ZERO_WORKFLOW_HASH = "0" * 64


def _timestamp_iso(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat()


def _workflow_event_payload(
    *,
    event_id: str,
    tenant_id: str,
    pack_id: str,
    sequence_no: int,
    event_type: str,
    from_state: str,
    to_state: str,
    manifest_sha256: str,
    actor_sub: str,
    approval_reference: str | None,
    reason: str | None,
    occurred_at: datetime,
    previous_event_sha256: str,
) -> dict:
    return {
        "id": event_id,
        "tenant_id": tenant_id,
        "rule_pack_version_id": pack_id,
        "sequence_no": sequence_no,
        "event_type": event_type,
        "from_state": from_state,
        "to_state": to_state,
        "manifest_sha256": manifest_sha256,
        "actor_sub": actor_sub,
        "approval_reference": approval_reference,
        "reason": reason,
        "occurred_at": _timestamp_iso(occurred_at),
        "previous_event_sha256": previous_event_sha256,
    }


def _hash_workflow_event(payload: dict) -> str:
    canonical = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def verify_workflow_event_chain(
    events: list[RulePackWorkflowEvent],
    *,
    expected_manifest_sha256: str | None = None,
) -> bool:
    """Verify sequence, tenant/version identity, immutable manifest binding and every event hash."""
    previous_hash = _ZERO_WORKFLOW_HASH
    expected_sequence = 1
    ordered = sorted(events, key=lambda item: item.sequence_no)
    tenant_id = ordered[0].tenant_id if ordered else None
    pack_id = ordered[0].rule_pack_version_id if ordered else None
    for event in ordered:
        if event.sequence_no != expected_sequence:
            return False
        if event.tenant_id != tenant_id or event.rule_pack_version_id != pack_id:
            return False
        if (
            expected_manifest_sha256 is not None
            and event.manifest_sha256 != expected_manifest_sha256
        ):
            return False
        if event.previous_event_sha256 != previous_hash:
            return False
        payload = _workflow_event_payload(
            event_id=event.id,
            tenant_id=event.tenant_id,
            pack_id=event.rule_pack_version_id,
            sequence_no=event.sequence_no,
            event_type=event.event_type,
            from_state=event.from_state,
            to_state=event.to_state,
            manifest_sha256=event.manifest_sha256,
            actor_sub=event.actor_sub,
            approval_reference=event.approval_reference,
            reason=event.reason,
            occurred_at=event.occurred_at,
            previous_event_sha256=event.previous_event_sha256,
        )
        if event.event_sha256 != _hash_workflow_event(payload):
            return False
        previous_hash = event.event_sha256
        expected_sequence += 1
    return True


def _record_event(
    db: Session,
    *,
    pack: RulePackVersion,
    actor_sub: str,
    correlation_id: str,
    event_type: str,
    from_state: WorkflowState,
    to_state: WorkflowState,
    approval_reference: str | None = None,
    reason: str | None = None,
) -> RulePackWorkflowEvent:
    existing_events = list_workflow_events(
        db, tenant_id=pack.tenant_id, pack_id=pack.id
    )
    if not verify_workflow_event_chain(
        existing_events, expected_manifest_sha256=pack.manifest_sha256
    ):
        raise ValueError("rule_pack_workflow_history_integrity_failed")
    previous = existing_events[-1] if existing_events else None
    sequence_no = (previous.sequence_no if previous else 0) + 1
    previous_hash = previous.event_sha256 if previous else _ZERO_WORKFLOW_HASH
    event_id = str(uuid4())
    occurred_at = datetime.now(timezone.utc)
    payload = _workflow_event_payload(
        event_id=event_id,
        tenant_id=pack.tenant_id,
        pack_id=pack.id,
        sequence_no=sequence_no,
        event_type=event_type,
        from_state=from_state,
        to_state=to_state,
        manifest_sha256=pack.manifest_sha256,
        actor_sub=actor_sub,
        approval_reference=approval_reference,
        reason=reason,
        occurred_at=occurred_at,
        previous_event_sha256=previous_hash,
    )
    event = RulePackWorkflowEvent(
        id=event_id,
        tenant_id=pack.tenant_id,
        rule_pack_version_id=pack.id,
        sequence_no=sequence_no,
        event_type=event_type,
        from_state=from_state,
        to_state=to_state,
        manifest_sha256=pack.manifest_sha256,
        previous_event_sha256=previous_hash,
        event_sha256=_hash_workflow_event(payload),
        actor_sub=actor_sub,
        approval_reference=approval_reference,
        reason=reason,
        occurred_at=occurred_at,
    )
    db.add(event)
    db.flush()
    append_audit_event(
        db,
        tenant_id=pack.tenant_id,
        actor_sub=actor_sub,
        action=f"clinical_rules.rule_pack.{event_type}",
        resource_type="rule_pack_version",
        resource_id=pack.id,
        outcome="success",
        correlation_id=correlation_id,
    )
    return event


def transition_rule_pack(
    db: Session,
    *,
    pack: RulePackVersion,
    actor_sub: str,
    correlation_id: str,
    action: Literal["submit", "approve", "reject", "activate", "rollback", "retire"],
    expected_manifest_sha256: str,
    approval_reference: str | None = None,
    reason: str | None = None,
) -> list[RulePackWorkflowEvent]:
    """Apply a guarded transition and return every resulting lifecycle event.

    The immutable rule_pack_versions row is never updated. All status changes are represented by
    tenant-scoped append-only events and a parallel tamper-evident audit-chain event.
    """
    if pack.manifest_sha256 != expected_manifest_sha256:
        raise ValueError("manifest hash does not match the immutable version")
    if not actor_sub.strip() or not correlation_id.strip():
        raise ValueError("actor and correlation identifiers are required")

    _lock_tenant_lifecycle(db, pack.tenant_id)
    prior_events = list_workflow_events(db, tenant_id=pack.tenant_id, pack_id=pack.id)
    if not verify_workflow_event_chain(
        prior_events, expected_manifest_sha256=pack.manifest_sha256
    ):
        raise ValueError("rule_pack_workflow_history_integrity_failed")
    current = prior_events[-1].to_state if prior_events else "draft"
    created: list[RulePackWorkflowEvent] = []

    if action == "submit":
        if current != "draft":
            raise ValueError("only a draft version can be submitted for review")
        manifest = pack.manifest_json
        if (
            not isinstance(manifest, dict)
            or not isinstance(manifest.get("required_inputs"), list)
            or not manifest["required_inputs"]
            or not isinstance(manifest.get("rules"), list)
            or not manifest["rules"]
            or not isinstance(manifest.get("evidence_sources"), list)
            or not manifest["evidence_sources"]
        ):
            raise ValueError("a review submission requires inputs, rules and source references")
        created.append(
            _record_event(
                db,
                pack=pack,
                actor_sub=actor_sub,
                correlation_id=correlation_id,
                event_type="submitted_for_review",
                from_state="draft",
                to_state="in_review",
            )
        )
        return created

    if action == "approve":
        if current != "in_review":
            raise ValueError("only an in-review version can be approved")
        if actor_sub == pack.created_by:
            raise ValueError("the pack author cannot approve their own rule-pack version")
        _assert_approvable(pack, approval_reference)
        created.append(
            _record_event(
                db,
                pack=pack,
                actor_sub=actor_sub,
                correlation_id=correlation_id,
                event_type="approved",
                from_state="in_review",
                to_state="approved",
                approval_reference=approval_reference,
            )
        )
        return created

    if action == "reject":
        if current != "in_review":
            raise ValueError("only an in-review version can be rejected")
        if not reason or not reason.strip():
            raise ValueError("a rejection reason is required")
        created.append(
            _record_event(
                db,
                pack=pack,
                actor_sub=actor_sub,
                correlation_id=correlation_id,
                event_type="rejected",
                from_state="in_review",
                to_state="rejected",
                reason=reason,
            )
        )
        return created

    if action == "activate":
        if current != "approved":
            raise ValueError("only an approved rule-pack version can be activated")
        if not _manifest_sources_versioned(pack.manifest_json):
            raise ValueError("source permissions must remain cleared before activation")
        manifest = pack.manifest_json
        today = date.today()
        start = _iso_date(manifest.get("effective_from"))
        end = _iso_date(manifest.get("effective_to"))
        if start is None or end is None or not start <= today <= end:
            raise ValueError("rule pack is not within its approved effective-date window")

        # Only one active pack is allowed for a tenant, jurisdiction and care pathway. The
        # tenant-level transaction lock serializes this replacement sequence.
        candidates = db.scalars(
            select(RulePackVersion).where(
                RulePackVersion.tenant_id == pack.tenant_id,
                RulePackVersion.jurisdiction == pack.jurisdiction,
                RulePackVersion.care_pathway == pack.care_pathway,
                RulePackVersion.id != pack.id,
            )
        ).all()
        for previous in candidates:
            if current_workflow_state(db, previous) == "active":
                created.append(
                    _record_event(
                        db,
                        pack=previous,
                        actor_sub=actor_sub,
                        correlation_id=correlation_id,
                        event_type="deactivated_for_replacement",
                        from_state="active",
                        to_state="approved",
                        reason=f"replaced_by:{pack.id}",
                    )
                )
        created.append(
            _record_event(
                db,
                pack=pack,
                actor_sub=actor_sub,
                correlation_id=correlation_id,
                event_type="activated",
                from_state="approved",
                to_state="active",
            )
        )
        return created

    if action == "rollback":
        if current != "approved":
            raise ValueError("rollback target must be an approved inactive version")
        manifest = pack.manifest_json
        today = date.today()
        start = _iso_date(manifest.get("effective_from"))
        end = _iso_date(manifest.get("effective_to"))
        if (
            not _manifest_sources_versioned(manifest)
            or start is None
            or end is None
            or not start <= today <= end
        ):
            raise ValueError(
                "rollback target is outside its approved rights or effective-date window"
            )
        prior_activation = db.scalar(
            select(RulePackWorkflowEvent.id)
            .where(
                RulePackWorkflowEvent.tenant_id == pack.tenant_id,
                RulePackWorkflowEvent.rule_pack_version_id == pack.id,
                RulePackWorkflowEvent.event_type.in_(("activated", "rolled_back")),
            )
            .limit(1)
        )
        if prior_activation is None:
            raise ValueError("rollback target has no prior activation history")
        candidates = db.scalars(
            select(RulePackVersion).where(
                RulePackVersion.tenant_id == pack.tenant_id,
                RulePackVersion.jurisdiction == pack.jurisdiction,
                RulePackVersion.care_pathway == pack.care_pathway,
                RulePackVersion.id != pack.id,
            )
        ).all()
        active = [item for item in candidates if current_workflow_state(db, item) == "active"]
        if len(active) != 1:
            raise ValueError("rollback requires exactly one currently active version")
        created.append(
            _record_event(
                db,
                pack=active[0],
                actor_sub=actor_sub,
                correlation_id=correlation_id,
                event_type="deactivated_for_rollback",
                from_state="active",
                to_state="approved",
                reason=f"rolled_back_to:{pack.id}",
            )
        )
        created.append(
            _record_event(
                db,
                pack=pack,
                actor_sub=actor_sub,
                correlation_id=correlation_id,
                event_type="rolled_back",
                from_state="approved",
                to_state="active",
                reason=reason or "approved prior version reactivated",
            )
        )
        return created

    if action == "retire":
        if current not in {"approved", "active"}:
            raise ValueError("only approved or active versions can be retired")
        if not reason or not reason.strip():
            raise ValueError("a retirement reason is required")
        created.append(
            _record_event(
                db,
                pack=pack,
                actor_sub=actor_sub,
                correlation_id=correlation_id,
                event_type="retired",
                from_state=current,
                to_state="retired",
                reason=reason,
            )
        )
        return created

    raise ValueError("unsupported rule-pack lifecycle action")
