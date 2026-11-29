from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai_gateway.schemas import (
    M6RuleEvaluationTrace,
    RuleSourceLineage,
    SyntheticDraftRequest,
)
from app.clinical_rules.engine import pack_manifest_sha256
from app.clinical_rules.evaluator import evaluate_rule_conditions
from app.clinical_rules.models import RulePackVersion
from app.clinical_rules.schemas import (
    EvidenceSourceReference,
    RightsState,
    RulePackManifest,
)
from app.clinical_rules.workflow import (
    list_workflow_events,
    verify_workflow_event_chain,
)
from app.db.models import UserMembership
from app.evidence.models import (
    EvidenceDocumentBlob,
    EvidenceSourceVersion,
)
from app.evidence.repository import (
    list_source_workflow_events,
    verify_source_event_chain,
)
from app.evidence.storage import LocalEvidenceStorage

_SYNTHETIC_PACK_ID = "synthetic.nonclinical-workflow-demo"
_SYNTHETIC_CARE_PATHWAY = "synthetic-routing-demonstration-only"
_SYNTHETIC_RULE_ID = "synthetic.category-route"


@dataclass(frozen=True)
class SyntheticRuleResolution:
    trace: M6RuleEvaluationTrace
    patient_context_snapshot_sha256: str
    eligible_for_draft: bool
    source_version_ids: tuple[str, ...]


def _canonical_sha256(value: object) -> str:
    canonical = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _membership_roles(db: Session, tenant_id: str) -> dict[str, set[str]]:
    rows = db.scalars(
        select(UserMembership).where(
            UserMembership.tenant_id == tenant_id,
            UserMembership.site_id.is_(None),
            UserMembership.status == "active",
        )
    ).all()
    roles: dict[str, set[str]] = {}
    for row in rows:
        roles.setdefault(row.subject, set()).add(row.role)
    return roles


def _blocked(
    case: SyntheticDraftRequest,
    reason: str,
    *,
    pack: RulePackManifest | None = None,
    snapshot_sha256: str | None = None,
    lineages: tuple[RuleSourceLineage, ...] = (),
    approval_event_id: str | None = None,
    approval_event_sha256: str | None = None,
) -> SyntheticRuleResolution:
    patient_hash = _canonical_sha256(case.model_dump(mode="json"))
    return SyntheticRuleResolution(
        trace=M6RuleEvaluationTrace(
            status="blocked",
            pack_id=pack.pack_id if pack else None,
            pack_version=pack.version if pack else None,
            pack_sha256=pack_manifest_sha256(pack) if pack else None,
            rule_id=_SYNTHETIC_RULE_ID,
            input_snapshot_sha256=snapshot_sha256,
            approval_event_id=approval_event_id,
            approval_event_sha256=approval_event_sha256,
            evidence_sources=lineages,
            reason_codes=(reason,),
        ),
        patient_context_snapshot_sha256=patient_hash,
        eligible_for_draft=False,
        source_version_ids=tuple(item.source_version_id for item in lineages),
    )


def resolve_server_owned_synthetic_rule(
    db: Session,
    *,
    tenant_id: str,
    case: SyntheticDraftRequest,
    evidence_storage_dir: Path,
    as_of: date | None = None,
) -> SyntheticRuleResolution:
    """Resolve and verify M6/M7 dependencies for the fixed synthetic non-clinical M8 case.

    This route intentionally refuses clinical rule packs and non-synthetic evidence documents.
    It reads all approval/rights metadata from tenant-scoped server records; caller input cannot
    supply rule results, reviewer identities, evidence identifiers, or rights claims.
    """
    evaluation_date = as_of or date.today()
    patient_hash = _canonical_sha256(case.model_dump(mode="json"))
    if case.case_id != "SYNTH-CASE-001" or case.jurisdiction != "ZZ":
        return _blocked(case, "synthetic_case_not_allowlisted")

    rows = db.scalars(
        select(RulePackVersion)
        .where(
            RulePackVersion.tenant_id == tenant_id,
            RulePackVersion.pack_id == _SYNTHETIC_PACK_ID,
            RulePackVersion.jurisdiction == "ZZ",
            RulePackVersion.care_pathway == _SYNTHETIC_CARE_PATHWAY,
        )
        .order_by(RulePackVersion.created_at.desc(), RulePackVersion.id.desc())
    ).all()
    if not rows:
        return _blocked(case, "active_synthetic_rule_pack_not_found")

    active_candidates = []
    for row in rows:
        events = list_workflow_events(db, tenant_id=tenant_id, pack_id=row.id)
        if not events:
            continue
        if not verify_workflow_event_chain(
            events, expected_manifest_sha256=row.manifest_sha256
        ):
            return _blocked(case, "rule_pack_workflow_history_integrity_failed")
        if any(
            event.tenant_id != tenant_id
            or event.rule_pack_version_id != row.id
            or event.manifest_sha256 != row.manifest_sha256
            for event in events
        ):
            return _blocked(case, "rule_pack_workflow_tenant_or_manifest_mismatch")
        if events[-1].to_state == "active":
            active_candidates.append((row, events))

    if len(active_candidates) != 1:
        return _blocked(
            case,
            "active_synthetic_rule_pack_not_found"
            if not active_candidates
            else "multiple_active_synthetic_rule_packs",
        )

    row, workflow_events = active_candidates[0]
    try:
        pack = RulePackManifest.model_validate(row.manifest_json)
    except (TypeError, ValueError):
        return _blocked(case, "rule_pack_manifest_invalid")
    if (
        pack.pack_id != _SYNTHETIC_PACK_ID
        or pack.jurisdiction != "ZZ"
        or pack.care_pathway != _SYNTHETIC_CARE_PATHWAY
        or pack.approvals
        or pack.pack_id != row.pack_id
        or pack.version != row.version
        or pack_manifest_sha256(pack) != row.manifest_sha256
        or row.manifest_sha256 != row.manifest_sha256.lower()
        or pack.state.value != "draft"
        or not any(rule.rule_id == _SYNTHETIC_RULE_ID for rule in pack.rules)
    ):
        return _blocked(case, "rule_pack_manifest_or_scope_mismatch", pack=pack)

    reviewer_subjects = _membership_roles(db, tenant_id)
    approved_events = [
        event
        for event in workflow_events
        if event.event_type == "approved"
        and event.from_state == "in_review"
        and event.to_state == "approved"
    ]
    if not approved_events:
        return _blocked(case, "rule_pack_approval_event_missing", pack=pack)
    approval_event = approved_events[-1]
    approval_roles = reviewer_subjects.get(approval_event.actor_sub, set())
    if (
        approval_event.actor_sub == row.created_by
        or "clinical_safety_reviewer" not in approval_roles
        or not (approval_event.approval_reference or "").startswith("sha256:")
    ):
        return _blocked(case, "rule_pack_approval_reviewer_not_trusted", pack=pack)

    trusted_sources: list[EvidenceSourceReference] = []
    lineages: list[RuleSourceLineage] = []
    for reference in pack.evidence_sources:
        if (
            reference.jurisdiction != "ZZ"
            or reference.rights_state != RightsState.UNREVIEWED
            or not reference.source_version_id
            or not reference.document_sha256
        ):
            return _blocked(case, "m7_source_reference_missing_or_forged", pack=pack)

        source = db.scalar(
            select(EvidenceSourceVersion).where(
                EvidenceSourceVersion.tenant_id == tenant_id,
                EvidenceSourceVersion.id == reference.source_version_id,
            )
        )
        if source is None:
            return _blocked(case, "m7_source_version_not_found", pack=pack)
        if (
            not source.synthetic_fixture_only
            or source.jurisdiction != "ZZ"
            or source.source_id != reference.source_id
            or source.version != reference.version
            or source.title != reference.title
            or source.source_locator != reference.locator
            or source.manifest_json.get("synthetic_fixture_only") is not True
            or _canonical_sha256(source.manifest_json) != source.manifest_sha256
        ):
            return _blocked(case, "m7_source_manifest_or_synthetic_scope_mismatch", pack=pack)

        source_events = list_source_workflow_events(
            db, tenant_id=tenant_id, source_version_id=source.id
        )
        if not source_events or not verify_source_event_chain(source_events):
            return _blocked(case, "m7_source_workflow_history_integrity_failed", pack=pack)
        latest = source_events[-1]
        rights_events = [
            event for event in source_events
            if event.event_type == "rights_cleared" and event.rights_state == "cleared"
        ]
        approval_events = [
            event for event in source_events
            if event.event_type == "approved" and event.state == "approved"
            and event.rights_state == "cleared"
        ]
        if latest.state != "approved" or latest.rights_state != "cleared":
            return _blocked(case, "m7_source_not_approved_or_rights_not_cleared", pack=pack)
        if not rights_events or not approval_events:
            return _blocked(case, "m7_source_trusted_review_events_missing", pack=pack)

        rights_actor = rights_events[-1].actor_sub
        clinical_actor = approval_events[-1].actor_sub
        rights_roles = reviewer_subjects.get(rights_actor, set())
        clinical_roles = reviewer_subjects.get(clinical_actor, set())
        submitters = {
            event.actor_sub for event in source_events if event.event_type == "review_submitted"
        }
        if (
            source.created_by == rights_actor
            or source.created_by == clinical_actor
            or rights_actor == clinical_actor
            or clinical_actor in submitters
            or not ({"source_rights_reviewer", "tenant_admin"} & rights_roles)
            or "clinical_safety_reviewer" not in clinical_roles
        ):
            return _blocked(case, "m7_source_reviewers_not_trusted_or_independent", pack=pack)

        if (
            (source.effective_from is not None and source.effective_from > evaluation_date)
            or (source.effective_to is not None and source.effective_to < evaluation_date)
            or source.review_due_date < evaluation_date
        ):
            return _blocked(case, "m7_source_not_current", pack=pack)

        blob = db.scalar(
            select(EvidenceDocumentBlob).where(
                EvidenceDocumentBlob.tenant_id == tenant_id,
                EvidenceDocumentBlob.source_version_id == source.id,
            )
        )
        if blob is None or blob.content_sha256 != reference.document_sha256:
            return _blocked(case, "m7_document_hash_or_blob_mismatch", pack=pack)
        try:
            original_pdf = LocalEvidenceStorage(evidence_storage_dir).read_pdf(blob.storage_key)
        except (OSError, ValueError):
            return _blocked(case, "m7_original_document_unavailable", pack=pack)
        if hashlib.sha256(original_pdf).hexdigest() != blob.content_sha256:
            return _blocked(case, "m7_original_document_integrity_failed", pack=pack)

        trusted_sources.append(
            reference.model_copy(update={"rights_state": RightsState.CLEARED})
        )
        lineages.append(
            RuleSourceLineage(
                source_id=source.source_id,
                source_version_id=source.id,
                document_sha256=blob.content_sha256,
                title=source.title,
                version=source.version,
                jurisdiction=source.jurisdiction,
                locator=source.source_locator,
            )
        )

    context = {
        "patient_context": case.model_dump(mode="json"),
        "values": {
            "context": {"category": "alpha", "excluded": False},
            "measurement": {"value": 11.5, "unit": "unit.fixture.alpha"},
        },
        "quality_flags": {},
    }
    result = evaluate_rule_conditions(
        pack,
        _SYNTHETIC_RULE_ID,
        context,
        as_of=evaluation_date,
        trusted_workflow_events=workflow_events,
        trusted_reviewer_subjects=frozenset(
            subject
            for subject, roles in reviewer_subjects.items()
            if "clinical_safety_reviewer" in roles
        ),
        trusted_source_references=tuple(trusted_sources),
        pack_author=row.created_by,
        tenant_id=tenant_id,
        pack_version_id=row.id,
    )
    trace = M6RuleEvaluationTrace(
        status=result.status,
        pack_id=result.pack_id,
        pack_version=result.pack_version,
        pack_sha256=result.pack_sha256,
        rule_id=result.rule_id,
        result_code=result.result_code,
        input_snapshot_sha256=result.input_snapshot_sha256,
        approval_event_id=result.approval_event_id,
        approval_event_sha256=result.approval_event_sha256,
        evidence_sources=tuple(lineages),
        reason_codes=result.reason_codes,
    )
    return SyntheticRuleResolution(
        trace=trace,
        patient_context_snapshot_sha256=patient_hash,
        eligible_for_draft=result.status == "applicable",
        source_version_ids=tuple(item.source_version_id for item in lineages),
    )
