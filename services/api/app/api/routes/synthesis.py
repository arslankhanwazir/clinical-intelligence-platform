from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.identity import Principal
from app.core.security import get_current_principal
from app.core.tenant import TenantContext, get_tenant_context
from app.db.audit import append_audit_event
from app.db.dependencies import active_memberships, get_tenant_db_session
from app.synthesis.coordinator import SynthesisCoordinator
from app.synthesis.provider import OllamaChatProvider
from app.synthesis.schemas import SynthesisDraftResult
from app.synthesis.synthetic_context import build_m8_synthetic_context

router = APIRouter(prefix="/api/v1/synthesis", tags=["synthesis"])
_ALLOWED_ROLES = {"tenant_admin", "clinician", "clinical_safety_reviewer"}


class SyntheticPreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    case_id: Literal["M8-SYN-001"] = "M8-SYN-001"


def get_synthesis_provider(settings: Settings = Depends(get_settings)) -> OllamaChatProvider:
    return OllamaChatProvider(settings)


def require_synthesis_preview_role(
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(get_current_principal),
    db: Session = Depends(get_tenant_db_session),
) -> Principal:
    memberships = active_memberships(db, tenant, principal)
    effective_roles = {membership.role for membership in memberships} & set(principal.roles)
    tenant_level = any(
        membership.site_id is None and membership.role in effective_roles
        for membership in memberships
    )
    if not effective_roles.intersection(_ALLOWED_ROLES) or not tenant_level:
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action="synthesis.preview.authorization_denied",
            resource_type="SynthesisDraft",
            resource_id=None,
            outcome="denied",
            correlation_id=request.state.request_id,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="A tenant-level clinician, safety reviewer or administrator role is required",
        )
    return principal


def require_synthetic_preview_purpose(
    request: Request,
    tenant: TenantContext,
    principal: Principal,
    db: Session,
) -> None:
    settings = get_settings()
    if settings.app_env not in {"development", "test"}:
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action="synthesis.preview.environment_denied",
            resource_type="SynthesisDraft",
            resource_id=None,
            outcome="denied",
            correlation_id=request.state.request_id,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Synthetic synthesis preview is disabled outside development",
        )
    if principal.purpose_of_use != "synthetic_development":
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action="synthesis.preview.purpose_denied",
            resource_type="SynthesisDraft",
            resource_id=None,
            outcome="denied",
            correlation_id=request.state.request_id,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Synthesis preview requires synthetic_development purpose of use",
        )


@router.post(
    "/synthetic-draft",
    response_model=SynthesisDraftResult,
    status_code=status.HTTP_200_OK,
)
async def create_synthetic_synthesis_draft(
    body: SyntheticPreviewRequest,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(require_synthesis_preview_role),
    db: Session = Depends(get_tenant_db_session),
    provider: OllamaChatProvider = Depends(get_synthesis_provider),
):
    require_synthetic_preview_purpose(request, tenant, principal, db)
    try:
        context = build_m8_synthetic_context(body.case_id)
    except (ValueError, OSError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The synthetic demonstration context is unavailable",
        ) from exc

    result = await SynthesisCoordinator().create_draft(context, provider)
    metadata = {
        "data_classification": "synthetic",
        "case_id": context.case_id,
        "model_name": result.model_name,
        "prompt_version": result.prompt_version,
        "verifier_version": result.verifier_version,
        "input_context_sha256": result.input_context_sha256,
        "model_output_sha256": result.model_output_sha256,
        "draft_sha256": result.draft_sha256,
        "reason_codes": list(result.reason_codes),
        "conflict_codes": list(context.conflict_codes),
        "evidence_versions": [
            {
                "source_id": item.source_id,
                "version": item.version,
                "document_sha256": item.document_sha256,
                "page_number": item.page_number,
                "chunk_sha256": item.chunk_sha256,
            }
            for item in context.evidence
        ],
        "rule_versions": [
            {
                "pack_id": item.pack_id,
                "pack_version": item.pack_version,
                "pack_sha256": item.pack_sha256,
                "rule_id": item.rule_id,
            }
            for item in context.rule_results
        ],
    }
    append_audit_event(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        action="synthesis.synthetic_preview",
        resource_type="SynthesisDraft",
        resource_id=result.draft_sha256,
        outcome=("draft" if result.status == "draft_clinician_review_required" else "abstain"),
        correlation_id=request.state.request_id,
        metadata=metadata,
    )
    db.commit()
    return result
