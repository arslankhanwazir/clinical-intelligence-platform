from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.clinical_rules.models import RulePackVersion
from app.clinical_rules.repository import create_draft_rule_pack_version
from app.clinical_rules.schemas import RulePackManifest, RulePackVersionResponse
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
    return {
        "items": [
            RulePackVersionResponse.model_validate(row).model_dump(mode="json") for row in rows
        ]
    }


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
        db.refresh(row)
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
