from __future__ import annotations

import re

from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, text
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.ai_gateway.prompts import PROMPT_VERSION
from app.ai_gateway.orchestration import resolve_server_owned_synthetic_rule
from app.ai_gateway.providers import ModelProviderError, ModelUnavailableError
from app.ai_gateway.schemas import (
    M6RuleEvaluationTrace,
    ModelDraftOutput,
    SyntheticDraftResponse,
    SyntheticDraftSubmission,
)
from app.ai_gateway.synthetic_case import build_synthetic_request
from app.ai_gateway.service import (
    build_abstention_response,
    build_generation_input,
    build_verified_response,
    get_provider,
)
from app.ai_gateway.verifier import verify_model_draft
from app.api.routes.evidence import search_approved_evidence
from app.core.authorization import require_roles
from app.core.config import Settings, get_settings
from app.core.identity import Principal
from app.core.tenant import TenantContext, get_tenant_context
from app.ai_gateway.decision_run import draft_body_sha256, record_decision_run
from app.ai_gateway.models import DecisionRun
from app.ai_gateway.review import DraftReview, ReviewError, record_draft_review
from app.ai_gateway.finalisation import DraftFinalisation, finalise_draft
from app.db.audit import append_audit_event
from app.db.dependencies import get_tenant_db_session

router = APIRouter(prefix="/api/v1/ai", tags=["ai-drafts"])


def _enabled_for_synthetic_development(settings: Settings) -> bool:
    return settings.ai_gateway_enabled and settings.app_env in {"development", "test"}


def _record_draft_audit(
    *,
    db: Session,
    request: Request,
    tenant: TenantContext,
    principal: Principal,
    outcome: str,
    model: str | None,
    evidence_count: int,
    elapsed_ms: int | None = None,
    verification_status: str = "not_run",
    reason_codes: tuple[str, ...] = (),
    settings: Settings,
    response: SyntheticDraftResponse,
    model_digest: str | None = None,
) -> SyntheticDraftResponse:
    # M7 evidence search commits its read/audit transaction. Re-establish the verified tenant
    # scope before this new transaction writes the M8 audit record under PostgreSQL RLS.
    if db.get_bind().dialect.name == "postgresql":
        db.execute(
            text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
            {"tenant_id": tenant.tenant_id},
        )
    # M12 item 15: one linked decision-run row, written in this transaction before its audit event.
    run = record_decision_run(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        request_id=request.state.request_id,
        response=response,
        model_digest=model_digest,
    )
    append_audit_event(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        action="ai.draft.generated" if outcome == "draft" else "ai.draft.abstained",
        resource_type="ai_synthesis_draft",
        resource_id=request.state.request_id,
        outcome=outcome,
        correlation_id=request.state.request_id,
        metadata={
            "synthetic_only": True,
            "provider": "ollama",
            "model": model,
            "prompt_version": PROMPT_VERSION,
            "temperature": 0,
            "max_predict_tokens": settings.ai_gateway_max_predict_tokens,
            "evidence_count": evidence_count,
            "elapsed_ms": elapsed_ms,
            "verification_status": verification_status,
            "reason_codes": list(reason_codes),
            "decision_run_id": run.id,
            "patient_context_snapshot_sha256": response.patient_context_snapshot_sha256,
            "rule_pack_sha256": response.m6_rule_evaluation.pack_sha256,
            "draft_sha256": run.draft_sha256,
            "verifier_version": run.verifier_version,
        },
    )
    db.commit()
    return response.model_copy(update={"decision_run_id": run.id})


@router.get("/status")
async def ai_gateway_status(
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(require_roles("clinician")),
    db: Session = Depends(get_tenant_db_session),
    settings: Settings = Depends(get_settings),
):
    if not _enabled_for_synthetic_development(settings):
        return {
            "enabled": False,
            "available": False,
            "provider": "ollama",
            "model_configured": bool(settings.ollama_model),
            "reason_code": "disabled_or_non_development_environment",
        }
    if not settings.ollama_model:
        return {
            "enabled": True,
            "available": False,
            "provider": "ollama",
            "model_configured": False,
            "reason_code": "model_not_configured",
        }
    try:
        provider = get_provider(settings)
        models = await provider.list_models()
    except (ValueError, ModelProviderError):
        models = ()
    available = settings.ollama_model in models
    return {
        "enabled": True,
        "available": available,
        "provider": "ollama",
        "model_configured": True,
        "configured_model": settings.ollama_model,
        "reason_code": None if available else "local_model_unavailable",
    }


@router.post(
    "/drafts",
    response_model=SyntheticDraftResponse,
    status_code=status.HTTP_200_OK,
)
async def create_synthetic_ai_draft(
    body: SyntheticDraftSubmission,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(require_roles("clinician")),
    db: Session = Depends(get_tenant_db_session),
    settings: Settings = Depends(get_settings),
):
    if not _enabled_for_synthetic_development(settings):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Synthetic AI draft generation is disabled",
        )

    synthetic_case = build_synthetic_request(body.case_id)
    resolution = resolve_server_owned_synthetic_rule(
        db,
        tenant_id=tenant.tenant_id,
        case=synthetic_case,
        evidence_storage_dir=settings.evidence_storage_dir,
    )
    trace: M6RuleEvaluationTrace = resolution.trace
    snapshot_hash = resolution.patient_context_snapshot_sha256
    if not resolution.eligible_for_draft:
        response = build_abstention_response(
            synthetic_case,
            reason_codes=trace.reason_codes or ("m6_rule_evaluation_blocked",),
            rule_evaluation=trace,
            patient_context_snapshot_sha256=snapshot_hash,
        )
        response = _record_draft_audit(
            db=db,
            request=request,
            tenant=tenant,
            principal=principal,
            outcome="abstained",
            model=None,
            evidence_count=0,
            verification_status="not_run",
            reason_codes=response.reason_codes,
            settings=settings,
            response=response,
        )
        return response

    retrieval = search_approved_evidence(
        request,
        q=synthetic_case.evidence_query,
        jurisdiction=synthetic_case.jurisdiction,
        tenant=tenant,
        principal=principal,
        db=db,
        limit=5,
    )
    expected_sources = {item.source_version_id: item for item in trace.evidence_sources}
    citations = tuple(
        citation
        for citation in retrieval.citations
        if citation.source_version_id in expected_sources
        and citation.source_id == expected_sources[citation.source_version_id].source_id
        and citation.version == expected_sources[citation.source_version_id].version
        and citation.jurisdiction == expected_sources[citation.source_version_id].jurisdiction
        and citation.document_sha256 == expected_sources[citation.source_version_id].document_sha256
    )
    if retrieval.status != "available" or not citations:
        response = build_abstention_response(
            synthetic_case,
            reason_codes=("no_exact_approved_m7_evidence_for_rule_pack",),
            rule_evaluation=trace,
            patient_context_snapshot_sha256=snapshot_hash,
        )
        response = _record_draft_audit(
            db=db,
            request=request,
            tenant=tenant,
            principal=principal,
            outcome="abstained",
            model=None,
            evidence_count=0,
            verification_status="not_run",
            reason_codes=response.reason_codes,
            settings=settings,
            response=response,
        )
        return response

    if not settings.ollama_model:
        response = build_abstention_response(
            synthetic_case,
            citations=citations,
            reason_codes=("model_not_configured",),
            rule_evaluation=trace,
            patient_context_snapshot_sha256=snapshot_hash,
        )
        response = _record_draft_audit(
            db=db,
            request=request,
            tenant=tenant,
            principal=principal,
            outcome="abstained",
            model=None,
            evidence_count=len(citations),
            verification_status="not_run",
            reason_codes=response.reason_codes,
            settings=settings,
            response=response,
        )
        return response

    # M6 results remain outside model input; Ollama receives only server-owned facts and M7 quotes.
    system_prompt, user_payload, output_schema = build_generation_input(synthetic_case, citations)
    try:
        provider = get_provider(settings)
        completion = await provider.generate(
            system_prompt=system_prompt,
            user_payload=user_payload,
            output_schema=output_schema,
        )
        digest_reader = getattr(provider, "model_digest", None)
        model_digest = await digest_reader(completion.model) if digest_reader else None
    except ModelUnavailableError:
        response = build_abstention_response(
            synthetic_case,
            citations=citations,
            reason_codes=("model_unavailable",),
            rule_evaluation=trace,
            patient_context_snapshot_sha256=snapshot_hash,
        )
        response = _record_draft_audit(
            db=db,
            request=request,
            tenant=tenant,
            principal=principal,
            outcome="abstained",
            model=settings.ollama_model,
            evidence_count=len(citations),
            reason_codes=response.reason_codes,
            settings=settings,
            response=response,
        )
        return response
    except (ModelProviderError, ValueError):
        response = build_abstention_response(
            synthetic_case,
            citations=citations,
            reason_codes=("model_provider_error",),
            rule_evaluation=trace,
            patient_context_snapshot_sha256=snapshot_hash,
        )
        response = _record_draft_audit(
            db=db,
            request=request,
            tenant=tenant,
            principal=principal,
            outcome="abstained",
            model=settings.ollama_model,
            evidence_count=len(citations),
            reason_codes=response.reason_codes,
            settings=settings,
            response=response,
        )
        return response

    try:
        output = ModelDraftOutput.model_validate_json(completion.content)
    except (ValidationError, ValueError):
        response = build_abstention_response(
            synthetic_case,
            citations=citations,
            reason_codes=("model_output_invalid",),
            verification_status="rejected",
            verification_reasons=("schema_validation_failed",),
            model=completion.model,
            rule_evaluation=trace,
            patient_context_snapshot_sha256=snapshot_hash,
        )
        response = _record_draft_audit(
            db=db,
            request=request,
            tenant=tenant,
            principal=principal,
            outcome="abstained",
            model=completion.model,
            evidence_count=len(citations),
            elapsed_ms=completion.elapsed_ms,
            verification_status="rejected",
            reason_codes=response.reason_codes,
            settings=settings,
            response=response,
            model_digest=model_digest,
        )
        return response

    verification = verify_model_draft(output, request=synthetic_case, citations=citations)
    if not verification.passed:
        response = build_abstention_response(
            synthetic_case,
            citations=citations,
            reason_codes=("verifier_rejected_output",),
            verification_status="rejected",
            verification_checks=verification.checks,
            verification_reasons=verification.reason_codes,
            model=completion.model,
            rule_evaluation=trace,
            patient_context_snapshot_sha256=snapshot_hash,
        )
        response = _record_draft_audit(
            db=db,
            request=request,
            tenant=tenant,
            principal=principal,
            outcome="abstained",
            model=completion.model,
            evidence_count=len(citations),
            elapsed_ms=completion.elapsed_ms,
            verification_status="rejected",
            reason_codes=response.reason_codes,
            settings=settings,
            response=response,
            model_digest=model_digest,
        )
        return response

    response = build_verified_response(
        synthetic_case,
        citations=citations,
        output=output,
        verification=verification,
        model=completion.model,
        rule_evaluation=trace,
        patient_context_snapshot_sha256=snapshot_hash,
    )
    response = _record_draft_audit(
        db=db,
        request=request,
        tenant=tenant,
        principal=principal,
        outcome=response.status,
        model=completion.model,
        evidence_count=len(citations),
        elapsed_ms=completion.elapsed_ms,
        verification_status="passed",
        reason_codes=response.reason_codes,
        settings=settings,
        response=response,
        model_digest=model_digest,
    )
    return response


class DraftReviewRequest(BaseModel):
    """A clinician's decision on one generated draft. Free text is limited and stored only as a hash."""

    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)

    decision: Literal["accepted", "rejected", "edited"]
    rationale: str = Field(min_length=3, max_length=2000)
    edited_text_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")


class DraftReviewRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str
    run_id: str
    decision: Literal["accepted", "rejected", "edited"]
    rationale: str
    reviewed_draft_sha256: str
    edited_text_sha256: str | None
    reviewer_sub: str
    created_at: str


def _review_record(review: DraftReview) -> DraftReviewRecord:
    return DraftReviewRecord(
        id=review.id,
        run_id=review.run_id,
        decision=review.decision,  # type: ignore[arg-type]
        rationale=review.rationale,
        reviewed_draft_sha256=review.reviewed_draft_sha256,
        edited_text_sha256=review.edited_text_sha256,
        reviewer_sub=review.reviewer_sub,
        created_at=review.created_at.isoformat(),
    )


@router.post(
    "/drafts/{run_id}/reviews",
    response_model=DraftReviewRecord,
    status_code=status.HTTP_201_CREATED,
)
def create_draft_review(
    run_id: str,
    body: DraftReviewRequest,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(require_roles("clinician")),
    db: Session = Depends(get_tenant_db_session),
) -> DraftReviewRecord:
    """Record a clinician's accept, reject or edit decision on one draft run (M12 item 20)."""
    try:
        review = record_draft_review(
            db,
            tenant_id=tenant.tenant_id,
            reviewer_sub=principal.subject,
            request_id=request.state.request_id,
            run_id=run_id,
            decision=body.decision,
            rationale=body.rationale,
            edited_text_sha256=body.edited_text_sha256,
        )
    except ReviewError as exc:
        db.rollback()
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    append_audit_event(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        action="ai.draft.reviewed",
        resource_type="ai_draft_review",
        resource_id=run_id,
        outcome=review.decision,
        correlation_id=request.state.request_id,
        metadata={
            "review_id": review.id,
            "decision": review.decision,
            "reviewed_draft_sha256": review.reviewed_draft_sha256,
            "edited_text_sha256": review.edited_text_sha256,
        },
    )
    db.commit()
    return _review_record(review)


@router.get("/drafts/{run_id}/review", response_model=DraftReviewRecord)
def get_draft_review(
    run_id: str,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(require_roles("clinician")),
    db: Session = Depends(get_tenant_db_session),
) -> DraftReviewRecord:
    review = db.scalars(
        select(DraftReview).where(
            DraftReview.tenant_id == tenant.tenant_id, DraftReview.run_id == run_id
        )
    ).one_or_none()
    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No clinician review recorded"
        )
    return _review_record(review)


class DraftFinalisationRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str
    run_id: str
    review_id: str
    finalised_draft_sha256: str
    finaliser_sub: str
    created_at: str


def _finalisation_record(row: DraftFinalisation) -> DraftFinalisationRecord:
    return DraftFinalisationRecord(
        id=row.id,
        run_id=row.run_id,
        review_id=row.review_id,
        finalised_draft_sha256=row.finalised_draft_sha256,
        finaliser_sub=row.finaliser_sub,
        created_at=row.created_at.isoformat(),
    )


@router.post(
    "/drafts/{run_id}/finalise",
    response_model=DraftFinalisationRecord,
    status_code=status.HTTP_201_CREATED,
)
def finalise_ai_draft(
    run_id: str,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(require_roles("clinician")),
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_tenant_db_session),
) -> DraftFinalisationRecord:
    """Finalise a draft only after a clinician accepted or edited it. No chart or EHR write-back."""
    from sqlalchemy.exc import IntegrityError

    if (
        not settings.oidc_finalise_step_up_acr_values
        or principal.acr not in settings.oidc_finalise_step_up_acr_values
    ):
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action="ai.draft.finalisation_denied",
            resource_type="ai_draft_finalisation",
            resource_id=run_id,
            outcome="denied",
            correlation_id=request.state.request_id,
            metadata={"reason": "step_up_required"},
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="step_up_required",
        )

    try:
        row = finalise_draft(
            db,
            tenant_id=tenant.tenant_id,
            finaliser_sub=principal.subject,
            request_id=request.state.request_id,
            run_id=run_id,
        )
    except ReviewError as exc:
        db.rollback()
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    append_audit_event(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        action="ai.draft.finalised",
        resource_type="ai_draft_finalisation",
        resource_id=run_id,
        outcome="finalised",
        correlation_id=request.state.request_id,
        metadata={
            "finalisation_id": row.id,
            "review_id": row.review_id,
            "finalised_draft_sha256": row.finalised_draft_sha256,
        },
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="draft_already_finalised"
        ) from exc
    return _finalisation_record(row)


@router.get("/drafts/{run_id}/finalisation", response_model=DraftFinalisationRecord)
def get_draft_finalisation(
    run_id: str,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(require_roles("clinician")),
    db: Session = Depends(get_tenant_db_session),
) -> DraftFinalisationRecord:
    row = db.scalars(
        select(DraftFinalisation).where(
            DraftFinalisation.tenant_id == tenant.tenant_id, DraftFinalisation.run_id == run_id
        )
    ).one_or_none()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No finalisation recorded"
        )
    return _finalisation_record(row)


class DraftLineageRun(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str
    case_id: str
    outcome: str
    model: str | None
    model_digest: str | None
    prompt_version: str
    verifier_version: str
    verification_status: str
    rule_pack_id: str | None
    rule_pack_version: str | None
    rule_pack_sha256: str | None
    evidence_reference_count: int
    evidence_references: list[dict[str, object]]
    draft_body_stored: bool
    draft_body: dict[str, Any] | None
    rule_input_snapshot_sha256: str | None
    verification_reasons: list[str]
    reason_codes: list[str]
    draft_sha256: str
    patient_context_snapshot_sha256: str
    created_at: str


class DraftLineageIntegrity(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: Literal["verified", "internally_consistent", "inconsistent"]
    checks: dict[str, bool]
    limitation: str


class DraftLineagePatientLink(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: Literal["not_linked"]
    reason: str


class DraftLineageRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    run: DraftLineageRun
    review: DraftReviewRecord | None
    finalisation: DraftFinalisationRecord | None
    patient_link: DraftLineagePatientLink
    integrity: DraftLineageIntegrity


@router.get("/drafts/{run_id}/lineage", response_model=DraftLineageRecord)
def get_draft_lineage(
    run_id: str,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(require_roles("clinician")),
    db: Session = Depends(get_tenant_db_session),
) -> DraftLineageRecord:
    """Read-only history of one AI decision run: record, clinician review and finalisation.

    The patient link is always reported as not_linked: the AI decision run processed the fixed
    synthetic case only, not any stored patient's records.
    """
    run = db.scalars(
        select(DecisionRun).where(
            DecisionRun.tenant_id == tenant.tenant_id, DecisionRun.id == run_id
        )
    ).one_or_none()
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Decision run not found")
    review_row = db.scalars(
        select(DraftReview).where(
            DraftReview.tenant_id == tenant.tenant_id, DraftReview.run_id == run_id
        )
    ).one_or_none()
    final_row = db.scalars(
        select(DraftFinalisation).where(
            DraftFinalisation.tenant_id == tenant.tenant_id, DraftFinalisation.run_id == run_id
        )
    ).one_or_none()
    return DraftLineageRecord(
        run=DraftLineageRun(
            id=run.id,
            case_id=run.case_id,
            outcome=run.outcome,
            model=run.model,
            model_digest=run.model_digest,
            prompt_version=run.prompt_version,
            verifier_version=run.verifier_version,
            verification_status=run.verification_status,
            rule_pack_id=run.rule_pack_id,
            rule_pack_version=run.rule_pack_version,
            rule_pack_sha256=run.rule_pack_sha256,
            evidence_reference_count=len(run.evidence_refs or []),
            evidence_references=list(run.evidence_refs or []),
            draft_body_stored=run.draft_body is not None,
            draft_body=run.draft_body,
            rule_input_snapshot_sha256=run.rule_input_snapshot_sha256,
            verification_reasons=list(run.verification_reasons or []),
            reason_codes=list(run.reason_codes or []),
            draft_sha256=run.draft_sha256,
            patient_context_snapshot_sha256=run.patient_context_snapshot_sha256,
            created_at=run.created_at.isoformat(),
        ),
        review=_review_record(review_row) if review_row is not None else None,
        finalisation=_finalisation_record(final_row) if final_row is not None else None,
        patient_link=DraftLineagePatientLink(
            status="not_linked",
            reason="This decision run processed the fixed synthetic case, not a stored patient's records.",
        ),
        integrity=_lineage_integrity(run),
    )


def _is_sha256(value: str | None) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _lineage_integrity(run: DecisionRun) -> DraftLineageIntegrity:
    refs = list(run.evidence_refs or [])
    rule_pack_consistent = (run.rule_pack_id is None) == (run.rule_pack_sha256 is None)
    checks = {
        "draft_sha256_well_formed": _is_sha256(run.draft_sha256),
        "snapshot_sha256_well_formed": _is_sha256(run.patient_context_snapshot_sha256),
        "rule_pack_hash_consistent": rule_pack_consistent,
        "evidence_references_well_formed": all(
            isinstance(ref, dict) and ref.get("document_sha256") for ref in refs
        ),
    }
    if run.draft_body is not None:
        recomputed = draft_body_sha256(run.draft_body)
        checks["draft_sha256_recomputes_from_body"] = recomputed == run.draft_sha256
        all_ok = all(checks.values())
        return DraftLineageIntegrity(
            status="verified" if all_ok else "inconsistent",
            checks=checks,
            limitation="The draft hash was recomputed from the stored draft body and compared with the recorded hash.",
        )
    all_ok = all(checks.values())
    return DraftLineageIntegrity(
        status="internally_consistent" if all_ok else "inconsistent",
        checks=checks,
        limitation=(
            "This run was recorded before the draft body was stored, so its draft hash cannot be recomputed. "
            "The checks confirm only that the stored values are well formed and consistent with each other."
        ),
    )
