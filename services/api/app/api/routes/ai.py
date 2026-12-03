from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import text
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
from app.ai_gateway.decision_run import record_decision_run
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
) -> None:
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
        _record_draft_audit(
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
        _record_draft_audit(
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
        _record_draft_audit(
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
    except ModelUnavailableError:
        response = build_abstention_response(
            synthetic_case,
            citations=citations,
            reason_codes=("model_unavailable",),
            rule_evaluation=trace,
            patient_context_snapshot_sha256=snapshot_hash,
        )
        _record_draft_audit(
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
        _record_draft_audit(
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
        _record_draft_audit(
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
        _record_draft_audit(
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
    _record_draft_audit(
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
    )
    return response
