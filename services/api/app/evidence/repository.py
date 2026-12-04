import hashlib
import json
from uuid import uuid4

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.db.audit import append_audit_event
from app.evidence.models import EvidenceSourceVersion, EvidenceSourceWorkflowEvent
from app.evidence.schemas import EvidenceSourceDraftCreate


def _canonical_hash(value: dict) -> str:
    encoded = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _sha256_manifest(value: dict) -> str:
    return _canonical_hash(value)


def create_draft_source_version(
    db: Session,
    *,
    tenant_id: str,
    actor_sub: str,
    correlation_id: str,
    request: EvidenceSourceDraftCreate,
) -> EvidenceSourceVersion:
    """Create an immutable source metadata draft; never accepts rights or approval claims."""
    if not tenant_id.strip() or not actor_sub.strip() or not correlation_id.strip():
        raise ValueError("tenant, actor and correlation identifiers are required")

    request_data = request.model_dump(mode="json")
    manifest = {
        **request_data,
        "rights_state": "unreviewed",
        "rights_evidence_reference": None,
        "review_state": "draft",
        "reviewed_by": None,
        "reviewed_at": None,
        "review_reference": None,
        "document_sha256": None,
        "synthetic_fixture_only": False,
    }
    row = EvidenceSourceVersion(
        id=str(uuid4()),
        tenant_id=tenant_id,
        source_id=request.source_id,
        version=request.version,
        publisher=request.publisher,
        title=request.title,
        jurisdiction=request.jurisdiction,
        language=request.language,
        publication_date=request.publication_date,
        effective_from=request.effective_from,
        effective_to=request.effective_to,
        review_due_date=request.review_due_date,
        licence=request.licence,
        source_locator=request.source_locator,
        rights_state="unreviewed",
        review_state="draft",
        document_sha256=None,
        synthetic_fixture_only=False,
        manifest_sha256=_sha256_manifest(manifest),
        manifest_json=manifest,
        created_by=actor_sub,
    )
    db.add(row)
    db.flush()
    append_audit_event(
        db,
        tenant_id=tenant_id,
        actor_sub=actor_sub,
        action="evidence.source_version.created",
        resource_type="evidence_source_version",
        resource_id=row.id,
        outcome="success",
        correlation_id=correlation_id,
    )
    return row


def list_source_versions(
    db: Session,
    *,
    tenant_id: str,
    limit: int = 50,
) -> list[EvidenceSourceVersion]:
    return list(
        db.scalars(
            select(EvidenceSourceVersion)
            .where(EvidenceSourceVersion.tenant_id == tenant_id)
            .order_by(
                EvidenceSourceVersion.created_at.desc(),
                EvidenceSourceVersion.id.desc(),
            )
            .limit(limit)
        ).all()
    )


def latest_source_workflow_event(
    db: Session, *, tenant_id: str, source_version_id: str
) -> EvidenceSourceWorkflowEvent | None:
    return db.scalar(
        select(EvidenceSourceWorkflowEvent)
        .where(
            EvidenceSourceWorkflowEvent.tenant_id == tenant_id,
            EvidenceSourceWorkflowEvent.source_version_id == source_version_id,
        )
        .order_by(EvidenceSourceWorkflowEvent.sequence_no.desc())
        .limit(1)
    )


def list_source_workflow_events(
    db: Session, *, tenant_id: str, source_version_id: str
) -> list[EvidenceSourceWorkflowEvent]:
    return list(
        db.scalars(
            select(EvidenceSourceWorkflowEvent)
            .where(
                EvidenceSourceWorkflowEvent.tenant_id == tenant_id,
                EvidenceSourceWorkflowEvent.source_version_id == source_version_id,
            )
            .order_by(EvidenceSourceWorkflowEvent.sequence_no.asc())
        ).all()
    )


def append_source_workflow_event(
    db: Session,
    *,
    tenant_id: str,
    source_version_id: str,
    event_type: str,
    state: str,
    rights_state: str,
    actor_sub: str,
    correlation_id: str,
    evidence_reference: str | None = None,
    approval_sha256: str | None = None,
    related_source_version_id: str | None = None,
) -> EvidenceSourceWorkflowEvent:
    """Append a hash-linked transition. It never edits the immutable source version."""
    if not all(
        (tenant_id.strip(), source_version_id.strip(), actor_sub.strip(), correlation_id.strip())
    ):
        raise ValueError("tenant, source, actor and correlation identifiers are required")

    # Advisory locking avoids requiring UPDATE rights on immutable source rows.
    if db.get_bind().dialect.name == "postgresql":
        lock_key = f"{tenant_id}:{source_version_id}"
        db.execute(
            text("SELECT pg_advisory_xact_lock(hashtext(:lock_key)::bigint)"),
            {"lock_key": lock_key},
        )
    db.scalar(
        select(EvidenceSourceVersion.id).where(
            EvidenceSourceVersion.tenant_id == tenant_id,
            EvidenceSourceVersion.id == source_version_id,
        )
    )

    previous = latest_source_workflow_event(
        db, tenant_id=tenant_id, source_version_id=source_version_id
    )
    sequence_no = previous.sequence_no + 1 if previous else 1
    previous_hash = previous.event_sha256 if previous else "0" * 64
    event_id = str(uuid4())
    payload = {
        "id": event_id,
        "tenant_id": tenant_id,
        "source_version_id": source_version_id,
        "sequence_no": sequence_no,
        "event_type": event_type,
        "state": state,
        "rights_state": rights_state,
        "actor_sub": actor_sub,
        "evidence_reference": evidence_reference,
        "approval_sha256": approval_sha256,
        "related_source_version_id": related_source_version_id,
        "previous_event_sha256": previous_hash,
    }
    event_hash = _canonical_hash(payload)
    row = EvidenceSourceWorkflowEvent(
        **payload,
        event_sha256=event_hash,
    )
    db.add(row)
    db.flush()
    append_audit_event(
        db,
        tenant_id=tenant_id,
        actor_sub=actor_sub,
        action=f"evidence.source_workflow.{event_type}",
        resource_type="evidence_source_version",
        resource_id=source_version_id,
        outcome="success",
        correlation_id=correlation_id,
    )
    return row


def verify_source_event_chain(events: list[EvidenceSourceWorkflowEvent]) -> bool:
    previous_hash = "0" * 64
    for expected_sequence, event in enumerate(events, start=1):
        if event.sequence_no != expected_sequence or event.previous_event_sha256 != previous_hash:
            return False
        payload = {
            "id": event.id,
            "tenant_id": event.tenant_id,
            "source_version_id": event.source_version_id,
            "sequence_no": event.sequence_no,
            "event_type": event.event_type,
            "state": event.state,
            "rights_state": event.rights_state,
            "actor_sub": event.actor_sub,
            "evidence_reference": event.evidence_reference,
            "approval_sha256": event.approval_sha256,
            "related_source_version_id": event.related_source_version_id,
            "previous_event_sha256": event.previous_event_sha256,
        }
        actual_hash = _canonical_hash(payload)
        if event.event_sha256 != actual_hash:
            return False
        previous_hash = event.event_sha256
    return True
