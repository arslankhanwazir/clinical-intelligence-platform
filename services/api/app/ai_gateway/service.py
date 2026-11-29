from __future__ import annotations

import hashlib
import json
from typing import Any, Literal

from app.ai_gateway.prompts import (
    PROMPT_VERSION,
    SYSTEM_PROMPT,
    build_user_payload,
    payload_as_json,
)
from app.ai_gateway.providers import ModelProvider, OllamaChatProvider
from app.ai_gateway.schemas import (
    DraftQuestion,
    DraftVerification,
    M6RuleEvaluationTrace,
    ModelDraftOutput,
    RetrievedEvidence,
    SyntheticDraftRequest,
    SyntheticDraftResponse,
    VerifiedClaim,
    VerifiedEvidenceSupport,
    VerifiedFact,
)
from app.ai_gateway.verifier import VerificationOutcome, evidence_citation_id
from app.core.config import Settings
from app.evidence.schemas import EvidenceCitation


def synthetic_case_snapshot_sha256(request: SyntheticDraftRequest) -> str:
    """Hash the exact server-owned synthetic context snapshot."""
    canonical = json.dumps(
        request.model_dump(mode="json"),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def get_provider(settings: Settings) -> ModelProvider:
    if not settings.ollama_model:
        raise ValueError("No local Ollama model is configured")
    return OllamaChatProvider(
        base_url=settings.ollama_base_url,
        model=settings.ollama_model,
        timeout_seconds=settings.ai_gateway_timeout_seconds,
        max_predict_tokens=settings.ai_gateway_max_predict_tokens,
    )


def build_generation_input(
    request: SyntheticDraftRequest,
    citations: tuple[EvidenceCitation, ...],
) -> tuple[str, str, dict[str, Any]]:
    citation_ids = tuple(evidence_citation_id(item) for item in citations)
    payload = build_user_payload(request, citations, citation_ids)
    return SYSTEM_PROMPT, payload_as_json(payload), ModelDraftOutput.model_json_schema()


def _verified_claims(
    output: ModelDraftOutput,
    request: SyntheticDraftRequest,
    citations: tuple[EvidenceCitation, ...],
) -> tuple[VerifiedClaim, ...]:
    facts = {fact.fact_id: fact for fact in request.facts}
    citation_map = {evidence_citation_id(item): item for item in citations}
    verified = []
    for claim in output.claims:
        fact_support = tuple(
            VerifiedFact(**facts[item.fact_id].model_dump()) for item in claim.fact_support
        )
        evidence_support = tuple(
            VerifiedEvidenceSupport(
                citation_id=item.citation_id,
                exact_quote=item.exact_quote,
                citation=citation_map[item.citation_id],
            )
            for item in claim.evidence_support
        )
        verified.append(
            VerifiedClaim(
                text=claim.text,
                fact_support=fact_support,
                evidence_support=evidence_support,
            )
        )
    return tuple(verified)


def _retrieved_evidence(
    citations: tuple[EvidenceCitation, ...],
) -> tuple[RetrievedEvidence, ...]:
    return tuple(
        RetrievedEvidence(citation_id=evidence_citation_id(item), citation=item)
        for item in citations
    )


def build_abstention_response(
    request: SyntheticDraftRequest,
    *,
    citations: tuple[EvidenceCitation, ...] = (),
    reason_codes: tuple[str, ...],
    verification_status: Literal["passed", "rejected", "not_run"] = "not_run",
    verification_checks: tuple[str, ...] = (),
    verification_reasons: tuple[str, ...] = (),
    model: str | None = None,
    selected_missing_field_ids: tuple[str, ...] | None = None,
    questions: tuple[DraftQuestion, ...] = (),
    rule_evaluation: M6RuleEvaluationTrace | None = None,
    patient_context_snapshot_sha256: str | None = None,
) -> SyntheticDraftResponse:
    selected = set(selected_missing_field_ids or ())
    missing_fields = tuple(
        item for item in request.missing_fields if not selected or item.field_id in selected
    )
    trace = rule_evaluation or M6RuleEvaluationTrace(
        status="blocked",
        reason_codes=("m6_rule_evaluation_not_performed",),
    )
    snapshot_hash = (
        patient_context_snapshot_sha256 or synthetic_case_snapshot_sha256(request)
    )
    return SyntheticDraftResponse(
        status="abstained",
        case_id=request.case_id,
        jurisdiction=request.jurisdiction,
        missing_fields=missing_fields,
        clinician_questions=tuple(questions),
        evidence=_retrieved_evidence(citations),
        patient_context_snapshot_sha256=snapshot_hash,
        m6_rule_evaluation=trace,
        rule_results_status=trace.status,
        verification=DraftVerification(
            status=verification_status,
            checks=verification_checks,
            reason_codes=verification_reasons,
        ),
        model=model,
        prompt_version=PROMPT_VERSION,
        reason_codes=reason_codes,
    )


def build_verified_response(
    request: SyntheticDraftRequest,
    *,
    citations: tuple[EvidenceCitation, ...],
    output: ModelDraftOutput,
    verification: VerificationOutcome,
    model: str,
    rule_evaluation: M6RuleEvaluationTrace,
    patient_context_snapshot_sha256: str,
) -> SyntheticDraftResponse:
    if output.decision == "abstain":
        return build_abstention_response(
            request,
            citations=citations,
            reason_codes=(output.abstain_reason_code or "model_abstained",),
            verification_status="passed",
            verification_checks=verification.checks,
            verification_reasons=verification.reason_codes,
            model=model,
            selected_missing_field_ids=output.missing_field_ids,
            questions=output.clinician_questions,
            rule_evaluation=rule_evaluation,
            patient_context_snapshot_sha256=patient_context_snapshot_sha256,
        )
    claims = _verified_claims(output, request, citations)
    summary = "\n".join(claim.text for claim in claims)
    selected = set(output.missing_field_ids)
    missing_fields = tuple(item for item in request.missing_fields if item.field_id in selected)
    return SyntheticDraftResponse(
        status="draft",
        case_id=request.case_id,
        jurisdiction=request.jurisdiction,
        summary=summary,
        claims=claims,
        missing_fields=missing_fields,
        clinician_questions=output.clinician_questions,
        evidence=_retrieved_evidence(citations),
        patient_context_snapshot_sha256=patient_context_snapshot_sha256,
        m6_rule_evaluation=rule_evaluation,
        rule_results_status=rule_evaluation.status,
        verification=DraftVerification(
            status="passed",
            checks=verification.checks,
            reason_codes=verification.reason_codes,
        ),
        model=model,
        prompt_version=PROMPT_VERSION,
        reason_codes=(),
    )
