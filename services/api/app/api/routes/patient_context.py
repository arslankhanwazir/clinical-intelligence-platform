from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import ValidationError
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.authorization import TenantContext, get_tenant_context
from app.core.config import get_settings
from app.core.identity import Principal
from app.core.security import get_current_principal
from app.db.audit import append_audit_event
from app.db.models import UserMembership
from app.db.dependencies import active_memberships, get_tenant_db_session
from app.patient_context.models import (
    Patient,
    PatientAccessGrant,
    SourceFreshnessPolicy,
    SourceRecord,
)
from app.patient_context.decision_context import (
    list_accessible_synthetic_patients,
    read_synthetic_decision_context,
)
from app.patient_context.schemas import (
    AccessGrantRequest,
    FreshnessPolicyRequest,
    ImportEnvelope,
)
from app.patient_context.service import (
    csv_envelope,
    fhir_envelope,
    import_envelope,
)

router = APIRouter(prefix="/api/v1/patient-context", tags=["patient-context"])


def _source_provenance(db: Session, source_record_id: str) -> dict[str, Any] | None:
    source = db.get(SourceRecord, source_record_id)
    if source is None:
        return None
    return {
        "source_system": source.source_system,
        "resource_type": source.source_resource_type,
        "source_record_id": source.id,
        "source_record_id_external": source.source_record_id,
        "source_version_id": source.source_version_id,
        "source_last_updated_at": source.source_last_updated_at,
        "source_recorded_at": source.source_recorded_at,
        "effective_time": source.effective_time,
        "received_at": source.received_at.isoformat(),
        "payload_sha256": source.payload_sha256,
        "transform_version": source.transform_version,
        "import_batch_id": source.import_batch_id,
    }


def _record_import_failure(
    db: Session,
    *,
    tenant_id: str,
    actor_sub: str,
    correlation_id: str,
    outcome: str,
) -> None:
    try:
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
            action="patient_context.import",
            resource_type="ImportBatch",
            resource_id=None,
            outcome=outcome,
            correlation_id=correlation_id,
        )
        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Audit persistence is unavailable; the import was not accepted",
        ) from exc


def _execute_import(db: Session, **kwargs: Any) -> dict[str, Any]:
    try:
        return import_envelope(db, **kwargs)
    except HTTPException:
        _record_import_failure(
            db,
            tenant_id=kwargs["tenant_id"],
            actor_sub=kwargs["actor_sub"],
            correlation_id=kwargs["correlation_id"],
            outcome="denied",
        )
        raise
    except Exception:
        _record_import_failure(
            db,
            tenant_id=kwargs["tenant_id"],
            actor_sub=kwargs["actor_sub"],
            correlation_id=kwargs["correlation_id"],
            outcome="error",
        )
        raise


def _audit_denial(
    db: Session,
    *,
    tenant_id: str,
    principal: Principal,
    request: Request,
    action: str,
) -> None:
    append_audit_event(
        db,
        tenant_id=tenant_id,
        actor_sub=principal.subject,
        action=action,
        resource_type="PatientContextRequest",
        resource_id=None,
        outcome="denied",
        correlation_id=request.state.request_id,
    )
    db.commit()


def _require_m5_role(*required_roles: str):
    def dependency(
        request: Request,
        tenant: TenantContext = Depends(get_tenant_context),
        principal: Principal = Depends(get_current_principal),
        db: Session = Depends(get_tenant_db_session),
    ) -> Principal:
        memberships = active_memberships(db, tenant, principal)
        effective_roles = {membership.role for membership in memberships} & set(principal.roles)
        if not effective_roles.intersection(required_roles):
            _audit_denial(
                db,
                tenant_id=tenant.tenant_id,
                principal=principal,
                request=request,
                action="patient_context.authorization.denied",
            )
            raise HTTPException(status_code=403, detail="Insufficient patient-context role")
        return principal

    return dependency


def _require_synthetic_purpose(
    principal: Principal,
    db: Session,
    tenant: TenantContext,
    request: Request,
    action: str,
) -> None:
    settings = get_settings()
    if settings.app_env not in {"development", "test"}:
        _audit_denial(
            db,
            tenant_id=tenant.tenant_id,
            principal=principal,
            request=request,
            action=f"{action}.environment_denied",
        )
        raise HTTPException(
            status_code=404, detail="M5 synthetic endpoints are disabled outside development"
        )
    if principal.purpose_of_use != "synthetic_development":
        _audit_denial(
            db,
            tenant_id=tenant.tenant_id,
            principal=principal,
            request=request,
            action=f"{action}.purpose_denied",
        )
        raise HTTPException(
            status_code=403, detail="M5 endpoints require synthetic_development purpose"
        )


@router.post("/imports/json")
def import_json(
    body: dict[str, Any],
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(_require_m5_role("integration_service")),
    db: Session = Depends(get_tenant_db_session),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
):
    _require_synthetic_purpose(principal, db, tenant, request, "patient_context.import")
    try:
        envelope = ImportEnvelope.model_validate(body)
    except ValidationError as exc:
        _record_import_failure(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            correlation_id=request.state.request_id,
            outcome="denied",
        )
        raise HTTPException(
            status_code=422, detail="Patient-context import envelope is invalid"
        ) from exc
    return _execute_import(
        db,
        envelope=envelope,
        tenant_id=tenant.tenant_id,
        site_id=tenant.site_id,
        actor_sub=principal.subject,
        correlation_id=request.state.request_id,
        idempotency_key=idempotency_key or "",
        import_format="json",
    )


@router.post("/imports/fhir-r4")
def import_fhir(
    body: dict,
    request: Request,
    source_system: str,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(_require_m5_role("integration_service")),
    db: Session = Depends(get_tenant_db_session),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
):
    _require_synthetic_purpose(principal, db, tenant, request, "patient_context.import")
    try:
        envelope = fhir_envelope(body, source_system)
    except (HTTPException, ValidationError):
        _record_import_failure(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            correlation_id=request.state.request_id,
            outcome="denied",
        )
        raise
    return _execute_import(
        db,
        envelope=envelope,
        tenant_id=tenant.tenant_id,
        site_id=tenant.site_id,
        actor_sub=principal.subject,
        correlation_id=request.state.request_id,
        idempotency_key=idempotency_key or "",
        import_format="fhir-r4",
    )


@router.post("/imports/csv/{resource_type}")
async def import_csv(
    resource_type: str,
    request: Request,
    source_system: str,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(_require_m5_role("integration_service")),
    db: Session = Depends(get_tenant_db_session),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
):
    _require_synthetic_purpose(principal, db, tenant, request, "patient_context.import")
    raw = await request.body()
    if len(raw) > 2_000_000:
        _record_import_failure(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            correlation_id=request.state.request_id,
            outcome="denied",
        )
        raise HTTPException(status_code=413, detail="CSV upload exceeds 2 MB")
    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        _record_import_failure(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            correlation_id=request.state.request_id,
            outcome="denied",
        )
        raise HTTPException(status_code=422, detail="CSV must be UTF-8 encoded") from exc
    try:
        envelope = csv_envelope(content, resource_type, source_system)
    except (HTTPException, ValidationError):
        _record_import_failure(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            correlation_id=request.state.request_id,
            outcome="denied",
        )
        raise
    return _execute_import(
        db,
        envelope=envelope,
        tenant_id=tenant.tenant_id,
        site_id=tenant.site_id,
        actor_sub=principal.subject,
        correlation_id=request.state.request_id,
        idempotency_key=idempotency_key or "",
        import_format="csv",
    )


@router.get("/patients")
def list_patients(
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(_require_m5_role("clinician")),
    db: Session = Depends(get_tenant_db_session),
):
    """List only synthetic patients with an active explicit access grant."""
    _require_synthetic_purpose(principal, db, tenant, request, "patient_context.list")
    items = list_accessible_synthetic_patients(
        db,
        tenant_id=tenant.tenant_id,
        subject=principal.subject,
        site_id=tenant.site_id,
    )
    append_audit_event(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        action="patient_context.list",
        resource_type="PatientCohort",
        resource_id=None,
        outcome="success",
        correlation_id=request.state.request_id,
        metadata={"returned_count": len(items), "synthetic_only": True},
    )
    db.commit()
    return {"items": items, "synthetic_only": True}


@router.get("/patients/{patient_id}")
def get_patient(
    patient_id: UUID,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(_require_m5_role("clinician")),
    db: Session = Depends(get_tenant_db_session),
):
    _require_synthetic_purpose(principal, db, tenant, request, "patient_context.read")
    from app.patient_context.service import read_patient_context

    try:
        result = read_patient_context(
            db,
            tenant_id=tenant.tenant_id,
            patient_id=str(patient_id),
            subject=principal.subject,
            site_id=tenant.site_id,
        )
    except HTTPException:
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action="patient_context.read",
            resource_type="Patient",
            resource_id=str(patient_id),
            outcome="denied",
            correlation_id=request.state.request_id,
        )
        db.commit()
        raise
    append_audit_event(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        action="patient_context.read",
        resource_type="Patient",
        resource_id=str(patient_id),
        outcome="success",
        correlation_id=request.state.request_id,
    )
    db.commit()
    return result


@router.get("/patients/{patient_id}/decision-context")
def get_patient_decision_context(
    patient_id: UUID,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(_require_m5_role("clinician")),
    db: Session = Depends(get_tenant_db_session),
):
    """Return a patient-specific synthetic context snapshot; this is not a clinical draft."""
    _require_synthetic_purpose(
        principal, db, tenant, request, "patient_context.decision_context.read"
    )
    try:
        result = read_synthetic_decision_context(
            db,
            tenant_id=tenant.tenant_id,
            patient_id=str(patient_id),
            subject=principal.subject,
            site_id=tenant.site_id,
        )
    except HTTPException:
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action="patient_context.decision_context.read",
            resource_type="Patient",
            resource_id=str(patient_id),
            outcome="denied",
            correlation_id=request.state.request_id,
        )
        db.commit()
        raise
    append_audit_event(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        action="patient_context.decision_context.read",
        resource_type="Patient",
        resource_id=str(patient_id),
        outcome="success",
        correlation_id=request.state.request_id,
        metadata={
            "synthetic_only": True,
            "snapshot_sha256": result["snapshot_sha256"],
            "resource_count": len(result["timeline"]),
            "clinical_draft_generation_enabled": False,
        },
    )
    db.commit()
    return result


@router.get("/patients/{patient_id}/timeline")
def get_patient_timeline(
    patient_id: UUID,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(_require_m5_role("clinician")),
    db: Session = Depends(get_tenant_db_session),
):
    _require_synthetic_purpose(principal, db, tenant, request, "patient_context.timeline.read")
    from sqlalchemy import select
    from app.patient_context.models import Patient
    from app.patient_context.models import (
        Encounter,
        Observation,
        MedicationStatement,
        AllergyIntolerance,
        Condition,
        PatientAccessGrant,
    )
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc)
    grant = db.scalar(
        select(PatientAccessGrant).where(
            PatientAccessGrant.tenant_id == tenant.tenant_id,
            PatientAccessGrant.patient_id == str(patient_id),
            PatientAccessGrant.subject == principal.subject,
            PatientAccessGrant.status == "active",
            (PatientAccessGrant.valid_from.is_(None) | (PatientAccessGrant.valid_from <= now)),
            (PatientAccessGrant.valid_until.is_(None) | (PatientAccessGrant.valid_until > now)),
            PatientAccessGrant.site_id == tenant.site_id
            if tenant.site_id
            else PatientAccessGrant.site_id.is_(None),
        )
    )
    if grant is None:
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action="patient_context.timeline.read",
            resource_type="Patient",
            resource_id=str(patient_id),
            outcome="denied",
            correlation_id=request.state.request_id,
        )
        db.commit()
        raise HTTPException(status_code=404, detail="Patient context is unavailable")
    patient = db.scalar(
        select(Patient).where(
            Patient.id == str(patient_id),
            Patient.tenant_id == tenant.tenant_id,
            Patient.synthetic.is_(True),
            Patient.site_id == tenant.site_id if tenant.site_id else Patient.site_id.is_(None),
        )
    )
    if patient is None:
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action="patient_context.timeline.read",
            resource_type="Patient",
            resource_id=str(patient_id),
            outcome="denied",
            correlation_id=request.state.request_id,
        )
        db.commit()
        raise HTTPException(status_code=404, detail="Patient context is unavailable")
    result = []
    models: list[tuple[Any, str, str | None]] = [
        (Encounter, "Encounter", "period_start"),
        (Observation, "Observation", "effective_at"),
        (MedicationStatement, "MedicationStatement", "effective_start"),
        (AllergyIntolerance, "AllergyIntolerance", None),
        (Condition, "Condition", None),
    ]
    for model, kind, date_field in models:
        rows = db.scalars(
            select(model).where(
                model.tenant_id == tenant.tenant_id,
                model.patient_id == str(patient_id),
                model.site_id == tenant.site_id if tenant.site_id else model.site_id.is_(None),
            )
        ).all()
        for row in rows:
            result.append(
                {
                    "resource_type": kind,
                    "resource_id": row.id,
                    "effective_time": getattr(row, date_field) if date_field else None,
                    "source_record_id": row.source_record_id,
                    "provenance": _source_provenance(db, row.source_record_id),
                    "resource_data": row.resource_data,
                }
            )
    result.sort(key=lambda row: row["effective_time"] or "", reverse=True)
    append_audit_event(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        action="patient_context.timeline.read",
        resource_type="Patient",
        resource_id=str(patient_id),
        outcome="success",
        correlation_id=request.state.request_id,
    )
    db.commit()
    return {"patient_id": str(patient_id), "items": result}


@router.put("/policies/freshness")
def set_freshness_policy(
    body: FreshnessPolicyRequest,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(_require_m5_role("tenant_admin")),
    db: Session = Depends(get_tenant_db_session),
):
    _require_synthetic_purpose(
        principal, db, tenant, request, "patient_context.freshness_policy.set"
    )
    tenant_admin_membership = db.scalar(
        select(UserMembership.id).where(
            UserMembership.tenant_id == tenant.tenant_id,
            UserMembership.site_id.is_(None),
            UserMembership.subject == principal.subject,
            UserMembership.role == "tenant_admin",
            UserMembership.status == "active",
        )
    )
    if tenant_admin_membership is None:
        _audit_denial(
            db,
            tenant_id=tenant.tenant_id,
            principal=principal,
            request=request,
            action="patient_context.freshness_policy.authorization_denied",
        )
        raise HTTPException(
            status_code=403,
            detail="Tenant-wide freshness policy requires a tenant-level administrator",
        )
    policy = db.scalar(
        select(SourceFreshnessPolicy).where(
            SourceFreshnessPolicy.tenant_id == tenant.tenant_id,
            SourceFreshnessPolicy.source_system == body.source_system,
            SourceFreshnessPolicy.resource_type == body.resource_type,
        )
    )
    if policy is None:
        policy = SourceFreshnessPolicy(
            id=str(uuid4()),
            tenant_id=tenant.tenant_id,
            source_system=body.source_system,
            resource_type=body.resource_type,
            max_age_seconds=body.max_age_seconds,
            policy_version=body.policy_version,
            active=body.active,
            updated_by=principal.subject,
        )
        db.add(policy)
    else:
        policy.max_age_seconds = body.max_age_seconds
        policy.policy_version = body.policy_version
        policy.active = body.active
        policy.updated_by = principal.subject
    append_audit_event(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        action="patient_context.freshness_policy.set",
        resource_type="SourceFreshnessPolicy",
        resource_id=policy.id,
        outcome="success",
        correlation_id=request.state.request_id,
    )
    db.commit()
    return {
        "id": policy.id,
        "source_system": policy.source_system,
        "resource_type": policy.resource_type,
        "max_age_seconds": policy.max_age_seconds,
        "policy_version": policy.policy_version,
        "active": policy.active,
    }


@router.post("/patients/{patient_id}/access-grants")
def create_patient_access_grant(
    patient_id: UUID,
    body: AccessGrantRequest,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(_require_m5_role("tenant_admin")),
    db: Session = Depends(get_tenant_db_session),
):
    _require_synthetic_purpose(
        principal, db, tenant, request, "patient_context.access_grant.create"
    )
    patient = db.scalar(
        select(Patient).where(
            Patient.id == str(patient_id),
            Patient.tenant_id == tenant.tenant_id,
            Patient.synthetic.is_(True),
            Patient.site_id == tenant.site_id if tenant.site_id else Patient.site_id.is_(None),
        )
    )
    if patient is None:
        _audit_denial(
            db,
            tenant_id=tenant.tenant_id,
            principal=principal,
            request=request,
            action="patient_context.access_grant.patient_not_found",
        )
        raise HTTPException(status_code=404, detail="Patient context is unavailable")
    clinician_membership = db.scalar(
        select(UserMembership).where(
            UserMembership.tenant_id == tenant.tenant_id,
            UserMembership.site_id == tenant.site_id
            if tenant.site_id
            else UserMembership.site_id.is_(None),
            UserMembership.subject == body.subject,
            UserMembership.role == "clinician",
            UserMembership.status == "active",
        )
    )
    if clinician_membership is None:
        _audit_denial(
            db,
            tenant_id=tenant.tenant_id,
            principal=principal,
            request=request,
            action="patient_context.access_grant.target_membership_denied",
        )
        raise HTTPException(
            status_code=422,
            detail="Target subject has no active clinician membership at this scope",
        )
    existing = db.scalar(
        select(PatientAccessGrant).where(
            PatientAccessGrant.tenant_id == tenant.tenant_id,
            PatientAccessGrant.patient_id == str(patient_id),
            PatientAccessGrant.subject == body.subject,
            PatientAccessGrant.site_id == tenant.site_id
            if tenant.site_id
            else PatientAccessGrant.site_id.is_(None),
            PatientAccessGrant.status == "active",
        )
    )
    if existing is not None:
        _audit_denial(
            db,
            tenant_id=tenant.tenant_id,
            principal=principal,
            request=request,
            action="patient_context.access_grant.duplicate_denied",
        )
        raise HTTPException(status_code=409, detail="An active grant already exists")
    grant = PatientAccessGrant(
        id=str(uuid4()),
        tenant_id=tenant.tenant_id,
        patient_id=str(patient_id),
        site_id=tenant.site_id,
        subject=body.subject,
        status="active",
    )
    db.add(grant)
    append_audit_event(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        action="patient_context.access_grant.create",
        resource_type="PatientAccessGrant",
        resource_id=grant.id,
        outcome="success",
        correlation_id=request.state.request_id,
    )
    db.commit()
    return {
        "grant_id": grant.id,
        "patient_id": str(patient_id),
        "subject": grant.subject,
        "site_id": grant.site_id,
        "status": grant.status,
    }


@router.delete("/access-grants/{grant_id}")
def revoke_patient_access_grant(
    grant_id: UUID,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(_require_m5_role("tenant_admin")),
    db: Session = Depends(get_tenant_db_session),
):
    _require_synthetic_purpose(
        principal, db, tenant, request, "patient_context.access_grant.revoke"
    )
    grant = db.scalar(
        select(PatientAccessGrant).where(
            PatientAccessGrant.id == str(grant_id),
            PatientAccessGrant.tenant_id == tenant.tenant_id,
            PatientAccessGrant.site_id == tenant.site_id
            if tenant.site_id
            else PatientAccessGrant.site_id.is_(None),
            PatientAccessGrant.status == "active",
        )
    )
    if grant is None:
        _audit_denial(
            db,
            tenant_id=tenant.tenant_id,
            principal=principal,
            request=request,
            action="patient_context.access_grant.revoke_denied",
        )
        raise HTTPException(status_code=404, detail="Active access grant is unavailable")
    grant.status = "revoked"
    append_audit_event(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        action="patient_context.access_grant.revoke",
        resource_type="PatientAccessGrant",
        resource_id=grant.id,
        outcome="success",
        correlation_id=request.state.request_id,
    )
    db.commit()
    return {"grant_id": grant.id, "status": grant.status}
