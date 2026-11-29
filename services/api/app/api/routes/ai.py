from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.ai_gateway.prompts import PROMPT_VERSION
from app.ai_gateway.providers import ModelProviderError, ModelUnavailableError
from app.ai_gateway.schemas import (
    ModelDraftOutput,
    SyntheticDraftRequest,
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
) -> None:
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
    if not settings.ollama_model:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No local Ollama model is configured",
        )

    # Resolve all facts, missing fields and the evidence query from a server-owned fixture.
    # The public request accepts only one allowlisted case ID; free-form inputs are rejected.
    synthetic_case = build_synthetic_request(body.case_id)

    # Retrieval is performed by the existing M7 server-side search; clients cannot pass citations.
    retrieval = search_approved_evidence(
        request,
        q=synthetic_case.evidence_query,
        jurisdiction=synthetic_case.jurisdiction,
        tenant=tenant,
        principal=principal,
        db=db,
        limit=5,
    )
    citations = tuple(retrieval.citations)
    if retrieval.status != "available" or not citations:
        response = build_abstention_response(
            synthetic_case,
            reason_codes=("no_approved_evidence",),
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
        )
        return response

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
        )
        return response
    except (ModelProviderError, ValueError):
        response = build_abstention_response(
            synthetic_case,
            citations=citations,
            reason_codes=("model_provider_error",),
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
            reason_codes=verification.reason_codes,
            settings=settings,
        )
        return response

    response = build_verified_response(
        synthetic_case,
        citations=citations,
        output=output,
        verification=verification,
        model=completion.model,
    )
    audit_outcome = response.status
    _record_draft_audit(
        db=db,
        request=request,
        tenant=tenant,
        principal=principal,
        outcome=audit_outcome,
        model=completion.model,
        evidence_count=len(citations),
        elapsed_ms=completion.elapsed_ms,
        verification_status="passed" if verification.passed else "rejected",
        reason_codes=response.reason_codes,
        settings=settings,
    )
    return response
