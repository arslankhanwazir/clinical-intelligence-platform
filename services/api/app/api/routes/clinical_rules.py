from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.clinical_rules.models import RulePackVersion, RulePackWorkflowEvent
from app.clinical_rules.repository import create_draft_rule_pack_version
from app.clinical_rules.schemas import (
    RulePackManifest,
    RulePackVersionResponse,
    RulePackWorkflowAction,
    RulePackWorkflowEventResponse,
)
from app.clinical_rules.workflow import (
    current_workflow_state,
    list_workflow_events,
    transition_rule_pack,
)
from app.core.identity import Principal
from app.core.security import get_current_principal
from app.core.tenant import TenantContext, get_tenant_context
from app.db.audit import append_audit_event
from app.db.dependencies import active_memberships, get_tenant_db_session

router = APIRouter(prefix="/api/v1/clinical-rules", tags=["clinical-rules"])
_RULE_PACK_MANAGER_ROLES = {"tenant_admin", "clinical_safety_reviewer"}


def require_rule_pack_manager(
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(get_current_principal),
    db: Session = Depends(get_tenant_db_session),
) -> Principal:
    memberships = active_memberships(db, tenant, principal)
    effective_roles = {membership.role for membership in memberships} & set(principal.roles)
    tenant_level_manager = any(
        membership.site_id is None and membership.role in effective_roles
        for membership in memberships
    )
    if not effective_roles.intersection(_RULE_PACK_MANAGER_ROLES) or not tenant_level_manager:
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action="clinical_rules.rule_pack_manager.authorization_denied",
            resource_type="RulePackRegistry",
            resource_id=None,
            outcome="denied",
            correlation_id=request.state.request_id,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="A tenant-level clinical safety reviewer or administrator role is required",
        )
    return principal


def require_clinical_safety_reviewer(
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(get_current_principal),
    db: Session = Depends(get_tenant_db_session),
) -> Principal:
    memberships = active_memberships(db, tenant, principal)
    reviewer_membership = any(
        membership.site_id is None and membership.role == "clinical_safety_reviewer"
        for membership in memberships
    )
    if "clinical_safety_reviewer" not in principal.roles or not reviewer_membership:
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action="clinical_rules.clinical_safety_reviewer.authorization_denied",
            resource_type="RulePackRegistry",
            resource_id=None,
            outcome="denied",
            correlation_id=request.state.request_id,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="A tenant-level clinical safety reviewer role is required",
        )
    return principal


def _audit_failed_write(
    db: Session,
    *,
    tenant_id: str,
    actor_sub: str,
    correlation_id: str,
    action: str,
) -> None:
    db.rollback()
    if db.get_bind().dialect.name == "postgresql":
        db.execute(
            text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
            {"tenant_id": tenant_id},
        )
    append_audit_event(
        db,
        tenant_id=tenant_id,
        actor_sub=actor_sub,
        action=action,
        resource_type="RulePackRegistry",
        resource_id=None,
        outcome="denied",
        correlation_id=correlation_id,
    )
    db.commit()


def _load_pack(db: Session, tenant_id: str, version_id: str) -> RulePackVersion:
    # Rule-pack rows are immutable; lifecycle concurrency is serialized by the
    # tenant-scoped advisory lock in transition_rule_pack, not SELECT FOR UPDATE.
    pack = db.scalar(
        select(RulePackVersion).where(
            RulePackVersion.tenant_id == tenant_id,
            RulePackVersion.id == version_id,
        )
    )
    if pack is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rule-pack version not found",
        )
    return pack


def _run_transition(
    *,
    action: str,
    body: RulePackWorkflowAction,
    version_id: str,
    request: Request,
    tenant: TenantContext,
    principal: Principal,
    db: Session,
):
    try:
        pack = _load_pack(db, tenant.tenant_id, version_id)
        events = transition_rule_pack(
            db,
            pack=pack,
            actor_sub=principal.subject,
            correlation_id=request.state.request_id,
            action=action,  # type: ignore[arg-type]
            expected_manifest_sha256=body.manifest_sha256,
            approval_reference=body.approval_reference,
            reason=body.reason,
        )
        final_state = events[-1].to_state if events else current_workflow_state(db, pack)
        db.commit()
        return {
            "workflow_state": final_state,
            "events": [
                RulePackWorkflowEventResponse.model_validate(event).model_dump(mode="json")
                for event in events
            ],
        }
    except ValueError as exc:
        _audit_failed_write(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            correlation_id=request.state.request_id,
            action=f"clinical_rules.rule_pack.{action}_rejected",
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.get("/rule-packs")
def list_rule_pack_versions(
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(require_rule_pack_manager),
    db: Session = Depends(get_tenant_db_session),
    limit: int = Query(default=50, ge=1, le=100),
):
    rows = db.scalars(
        select(RulePackVersion)
        .where(RulePackVersion.tenant_id == tenant.tenant_id)
        .order_by(RulePackVersion.created_at.desc(), RulePackVersion.id.desc())
        .limit(limit)
    ).all()
    items = []
    for row in rows:
        item = RulePackVersionResponse.model_validate(row).model_dump(mode="json")
        item["workflow_state"] = current_workflow_state(db, row)
        items.append(item)
    append_audit_event(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        action="clinical_rules.rule_pack_versions.list",
        resource_type="RulePackRegistry",
        resource_id=None,
        outcome="success",
        correlation_id=request.state.request_id,
    )
    db.commit()
    return {"items": items}


@router.post(
    "/rule-packs",
    response_model=RulePackVersionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_draft_rule_pack(
    pack: RulePackManifest,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(require_rule_pack_manager),
    db: Session = Depends(get_tenant_db_session),
):
    try:
        row = create_draft_rule_pack_version(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            correlation_id=request.state.request_id,
            pack=pack,
        )
        db.commit()
        return row
    except ValueError as exc:
        _audit_failed_write(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            correlation_id=request.state.request_id,
            action="clinical_rules.rule_pack_version.create_rejected",
        )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Only draft rule-pack metadata can be registered",
        ) from exc
    except IntegrityError as exc:
        _audit_failed_write(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            correlation_id=request.state.request_id,
            action="clinical_rules.rule_pack_version.create_conflict",
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A rule-pack version with this identifier already exists",
        ) from exc


@router.get("/rule-packs/{version_id}/history")
def get_rule_pack_history(
    version_id: str,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(require_rule_pack_manager),
    db: Session = Depends(get_tenant_db_session),
):
    pack = _load_pack(db, tenant.tenant_id, version_id)
    events = list_workflow_events(db, tenant_id=tenant.tenant_id, pack_id=pack.id)
    workflow_state = current_workflow_state(db, pack)
    append_audit_event(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        action="clinical_rules.rule_pack.history_viewed",
        resource_type="rule_pack_version",
        resource_id=pack.id,
        outcome="success",
        correlation_id=request.state.request_id,
    )
    db.commit()
    return {
        "workflow_state": workflow_state,
        "events": [
            RulePackWorkflowEventResponse.model_validate(event).model_dump(mode="json")
            for event in events
        ],
    }


@router.post("/rule-packs/{version_id}/submit")
def submit_rule_pack_for_review(
    version_id: str,
    body: RulePackWorkflowAction,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(require_rule_pack_manager),
    db: Session = Depends(get_tenant_db_session),
):
    return _run_transition(
        action="submit",
        body=body,
        version_id=version_id,
        request=request,
        tenant=tenant,
        principal=principal,
        db=db,
    )


@router.post("/rule-packs/{version_id}/approve")
def approve_rule_pack(
    version_id: str,
    body: RulePackWorkflowAction,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(require_clinical_safety_reviewer),
    db: Session = Depends(get_tenant_db_session),
):
    return _run_transition(
        action="approve",
        body=body,
        version_id=version_id,
        request=request,
        tenant=tenant,
        principal=principal,
        db=db,
    )


@router.post("/rule-packs/{version_id}/reject")
def reject_rule_pack(
    version_id: str,
    body: RulePackWorkflowAction,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(require_clinical_safety_reviewer),
    db: Session = Depends(get_tenant_db_session),
):
    return _run_transition(
        action="reject",
        body=body,
        version_id=version_id,
        request=request,
        tenant=tenant,
        principal=principal,
        db=db,
    )


@router.post("/rule-packs/{version_id}/activate")
def activate_rule_pack(
    version_id: str,
    body: RulePackWorkflowAction,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(require_clinical_safety_reviewer),
    db: Session = Depends(get_tenant_db_session),
):
    return _run_transition(
        action="activate",
        body=body,
        version_id=version_id,
        request=request,
        tenant=tenant,
        principal=principal,
        db=db,
    )


@router.post("/rule-packs/{version_id}/rollback")
def rollback_rule_pack(
    version_id: str,
    body: RulePackWorkflowAction,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(require_clinical_safety_reviewer),
    db: Session = Depends(get_tenant_db_session),
):
    return _run_transition(
        action="rollback",
        body=body,
        version_id=version_id,
        request=request,
        tenant=tenant,
        principal=principal,
        db=db,
    )


@router.post("/rule-packs/{version_id}/retire")
def retire_rule_pack(
    version_id: str,
    body: RulePackWorkflowAction,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(require_clinical_safety_reviewer),
    db: Session = Depends(get_tenant_db_session),
):
    return _run_transition(
        action="retire",
        body=body,
        version_id=version_id,
        request=request,
        tenant=tenant,
        principal=principal,
        db=db,
    )
