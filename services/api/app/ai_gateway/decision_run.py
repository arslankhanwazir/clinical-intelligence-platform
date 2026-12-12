"""Build and persist the single linked record for one AI draft run (M12 item 15)."""

import hashlib
import json
from typing import Any
from uuid import uuid4

from sqlalchemy.orm import Session

from app.ai_gateway.models import DecisionRun
from app.ai_gateway.schemas import SyntheticDraftResponse
from app.ai_gateway.verifier import VERIFIER_VERSION
from app.evidence.models import utc_now


def draft_body_sha256(body: dict[str, Any]) -> str:
    """SHA-256 over canonical JSON of a stored draft body (the same bytes the draft hash is computed over)."""
    encoded = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def draft_body_of(response: SyntheticDraftResponse) -> dict[str, Any]:
    # The run identifier names the stored record; it is not part of the draft content.
    return response.model_dump(mode="json", exclude={"decision_run_id"})


def canonical_draft_sha256(response: SyntheticDraftResponse) -> str:
    """SHA-256 over the canonical JSON of the full response the clinician would see."""
    return draft_body_sha256(draft_body_of(response))


def _evidence_refs(response: SyntheticDraftResponse) -> list[dict[str, Any]]:
    refs: list[dict[str, Any]] = []
    for item in response.evidence:
        citation = item.citation
        refs.append(
            {
                "citation_id": item.citation_id,
                "source_version_id": citation.source_version_id,
                "document_sha256": citation.document_sha256,
                "page_number": citation.page_number,
                "section_locator": citation.section_locator,
                "chunk_index": citation.chunk_index,
                "chunk_sha256": citation.chunk_sha256,
            }
        )
    return refs


def record_decision_run(
    db: Session,
    *,
    tenant_id: str,
    actor_sub: str,
    request_id: str,
    response: SyntheticDraftResponse,
    model_digest: str | None = None,
) -> DecisionRun:
    """Add the run row to the current transaction. The caller commits with its audit event."""
    trace = response.m6_rule_evaluation
    row = DecisionRun(
        id=str(uuid4()),
        tenant_id=tenant_id,
        case_id=response.case_id,
        actor_sub=actor_sub,
        request_id=request_id,
        outcome=response.status,
        patient_context_snapshot_sha256=response.patient_context_snapshot_sha256,
        rule_pack_id=trace.pack_id,
        rule_pack_version=trace.pack_version,
        rule_pack_sha256=trace.pack_sha256,
        rule_input_snapshot_sha256=trace.input_snapshot_sha256,
        rule_results_status=response.rule_results_status,
        evidence_refs=_evidence_refs(response),
        model=response.model,
        model_digest=model_digest,
        prompt_version=response.prompt_version,
        verifier_version=VERIFIER_VERSION,
        verification_status=response.verification.status,
        verification_reasons=list(response.verification.reason_codes),
        reason_codes=list(response.reason_codes),
        draft_sha256=canonical_draft_sha256(response),
        draft_body=draft_body_of(response),
        created_at=utc_now(),
    )
    db.add(row)
    db.flush()
    return row
