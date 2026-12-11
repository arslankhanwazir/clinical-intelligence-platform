import hashlib
import hmac
from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, ValidationError
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.authorization import TenantContext, get_tenant_context
from app.core.config import get_settings
from app.core.identity import Principal
from app.core.security import get_current_principal
from app.db.audit import append_audit_event
from app.db.models import AuditEvent, UserMembership
from app.db.dependencies import active_memberships, get_tenant_db_session
from app.patient_context.models import (
    Patient,
    PatientAccessGrant,
    PatientContextReplay,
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
    canonical_json,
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


REPLAY_SNAPSHOT_VERSION = "northstar.synthetic-patient-context-replay.v1"
REPLAY_SCOPE = "synthetic_nonclinical_encounter_context_replay"
MAX_REPLAY_SNAPSHOT_BYTES = 1_000_000


class CreateSyntheticContextReplayRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    encounter_id: UUID


def _replay_snapshot_sha256(snapshot: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_json(snapshot)).hexdigest()


DECISION_REPLAY_ENVELOPE_VERSION = "northstar.synthetic-patient-decision-replay-envelope.v1"


def _replay_created_at_isoformat(row: PatientContextReplay) -> str:
    captured_at = row.created_at
    if captured_at.tzinfo is None:
        captured_at = captured_at.replace(tzinfo=timezone.utc)
    return captured_at.astimezone(timezone.utc).isoformat()


def _replay_integrity_status(row: PatientContextReplay) -> str:
    calculated = _replay_snapshot_sha256(row.snapshot_json)
    return "verified" if hmac.compare_digest(calculated, row.snapshot_sha256) else "failed"


def _decision_replay_envelope(
    row: PatientContextReplay, *, integrity_status: str
) -> dict[str, Any]:
    """Derive a deterministic, non-clinical replay envelope from the immutable context capture.

    A patient-specific AI DecisionRun is deliberately not fabricated or inferred from the
    fixed SYNTH-CASE-001 regression path. E8 input mapping is not approved, so the only
    truthful current state is an explicit unlinked decision-run reference.
    """
    snapshot = row.snapshot_json
    patient = snapshot.get("patient") or {}
    timeline = snapshot.get("timeline") or []
    source_manifest: list[dict[str, Any]] = []
    for item in timeline:
        provenance = item.get("provenance") or {}
        source_manifest.append(
            {
                "resource_type": item.get("resource_type"),
                "resource_id": item.get("resource_id"),
                "relationship_scope": item.get("relationship_scope"),
                "encounter_id": item.get("encounter_id"),
                "effective_time": item.get("effective_time"),
                "source_record_id": item.get("source_record_id"),
                "source_system": provenance.get("source_system"),
                "source_record_id_external": provenance.get("source_record_id_external"),
                "source_version_id": provenance.get("source_version_id"),
                "source_payload_sha256": provenance.get("payload_sha256"),
                "source_last_updated_at": provenance.get("source_last_updated_at"),
                "source_recorded_at": provenance.get("source_recorded_at"),
                "received_at": provenance.get("received_at"),
                "transform_version": provenance.get("transform_version"),
                "import_batch_id": provenance.get("import_batch_id"),
            }
        )

    quality_flags = list(patient.get("data_quality") or [])
    mapping_state = dict(
        snapshot.get("clinical_input_mapping")
        or {
            "status": "not_approved",
            "version": None,
            "clinical_draft_generation_enabled": False,
            "reason_code": "clinician_input_mapping_not_approved",
        }
    )
    envelope: dict[str, Any] = {
        "schema_version": DECISION_REPLAY_ENVELOPE_VERSION,
        "scope": "synthetic_nonclinical_decision_replay_envelope",
        "synthetic_only": True,
        "replay_id": row.id,
        "patient_id": row.patient_id,
        "encounter_id": row.encounter_id,
        "captured_at": _replay_created_at_isoformat(row),
        "context_snapshot_version": row.snapshot_version,
        "context_snapshot_sha256": row.snapshot_sha256,
        "context_integrity_status": integrity_status,
        "source_record_count": len(source_manifest),
        "source_record_manifest": source_manifest,
        "data_quality_flag_count": len(quality_flags),
        "data_quality_flags": quality_flags,
        "clinical_input_mapping": mapping_state,
        "clinical_draft_generation_enabled": False,
        "decision_run_link": {
            "status": "not_linked",
            "decision_run_id": None,
            "reason_code": "patient_specific_decision_execution_not_enabled",
        },
        "interpretation": "none_context_provenance_only",
    }
    envelope["envelope_sha256"] = _replay_snapshot_sha256(envelope)
    return envelope


def _replay_summary(row: PatientContextReplay) -> dict[str, Any]:
    integrity_status = _replay_integrity_status(row)
    envelope = _decision_replay_envelope(row, integrity_status=integrity_status)
    return {
        "replay_id": row.id,
        "patient_id": row.patient_id,
        "encounter_id": row.encounter_id,
        "created_at": _replay_created_at_isoformat(row),
        "snapshot_version": row.snapshot_version,
        "snapshot_sha256": row.snapshot_sha256,
        "resource_count": row.resource_count,
        "scope": row.scope,
        "integrity_status": integrity_status,
        "clinical_draft_generation_enabled": False,
        "decision_replay_envelope_version": envelope["schema_version"],
        "decision_replay_envelope_sha256": envelope["envelope_sha256"],
        "source_record_count": envelope["source_record_count"],
        "data_quality_flag_count": envelope["data_quality_flag_count"],
        "decision_run_link_status": envelope["decision_run_link"]["status"],
    }


def _replay_detail(row: PatientContextReplay) -> dict[str, Any]:
    summary = _replay_summary(row)
    envelope = _decision_replay_envelope(row, integrity_status=summary["integrity_status"])
    return {
        **summary,
        "snapshot": row.snapshot_json,
        "decision_replay_envelope": envelope,
    }


def _require_replay_snapshot_access(
    db: Session,
    *,
    tenant: TenantContext,
    principal: Principal,
    patient_id: str,
) -> None:
    from app.patient_context.service import read_patient_context

    read_patient_context(
        db,
        tenant_id=tenant.tenant_id,
        patient_id=patient_id,
        subject=principal.subject,
        site_id=tenant.site_id,
    )


@router.post("/patients/{patient_id}/decision-replays", status_code=201)
def create_synthetic_context_replay(
    patient_id: UUID,
    body: CreateSyntheticContextReplayRequest,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(_require_m5_role("clinician")),
    db: Session = Depends(get_tenant_db_session),
):
    """Freeze an encounter-scoped synthetic context; this is not an AI or clinical decision."""
    _require_synthetic_purpose(
        principal, db, tenant, request, "patient_context.decision_replay.create"
    )
    try:
        context = read_synthetic_decision_context(
            db,
            tenant_id=tenant.tenant_id,
            patient_id=str(patient_id),
            subject=principal.subject,
            site_id=tenant.site_id,
            encounter_id=str(body.encounter_id),
        )
    except HTTPException:
        _audit_denial(
            db,
            tenant_id=tenant.tenant_id,
            principal=principal,
            request=request,
            action="patient_context.decision_replay.create",
        )
        raise

    snapshot: dict[str, Any] = {
        "schema_version": REPLAY_SNAPSHOT_VERSION,
        "scope": REPLAY_SCOPE,
        "synthetic_only": True,
        "patient_id": str(patient_id),
        "encounter_id": str(body.encounter_id),
        "patient": context["patient"],
        "timeline": context["timeline"],
        "resource_counts": context["resource_counts"],
        "quality_flag_count": context["quality_flag_count"],
        "clinical_input_mapping": {
            "status": "not_approved",
            "version": None,
            "clinical_draft_generation_enabled": False,
            "reason_code": "clinician_input_mapping_not_approved",
        },
        "clinical_draft_generation_enabled": False,
        "interpretation": "none_context_capture_only",
    }
    encoded_snapshot = canonical_json(snapshot)
    if len(encoded_snapshot) > MAX_REPLAY_SNAPSHOT_BYTES:
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action="patient_context.decision_replay.rejected",
            resource_type="PatientContextReplay",
            resource_id=None,
            outcome="rejected",
            correlation_id=request.state.request_id,
            metadata={"reason": "snapshot_size_limit", "max_bytes": MAX_REPLAY_SNAPSHOT_BYTES},
        )
        db.commit()
        raise HTTPException(
            status_code=413,
            detail="The synthetic encounter context is too large to capture as one replay",
        )

    snapshot_sha256 = hashlib.sha256(encoded_snapshot).hexdigest()
    row = PatientContextReplay(
        id=str(uuid4()),
        tenant_id=tenant.tenant_id,
        patient_id=str(patient_id),
        encounter_id=str(body.encounter_id),
        actor_sub=principal.subject,
        request_id=request.state.request_id,
        scope=REPLAY_SCOPE,
        snapshot_version=REPLAY_SNAPSHOT_VERSION,
        snapshot_sha256=snapshot_sha256,
        snapshot_json=snapshot,
        resource_count=len(context["timeline"]),
    )
    try:
        db.add(row)
        db.flush()
        envelope = _decision_replay_envelope(row, integrity_status="verified")
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action="patient_context.decision_replay.created",
            resource_type="PatientContextReplay",
            resource_id=row.id,
            outcome="success",
            correlation_id=request.state.request_id,
            metadata={
                "synthetic_only": True,
                "patient_id": str(patient_id),
                "encounter_id": str(body.encounter_id),
                "snapshot_sha256": snapshot_sha256,
                "decision_replay_envelope_sha256": envelope["envelope_sha256"],
                "decision_run_link_status": envelope["decision_run_link"]["status"],
                "source_record_count": envelope["source_record_count"],
                "resource_count": row.resource_count,
                "clinical_draft_generation_enabled": False,
            },
        )
        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="The replay and its audit record could not be committed together",
        ) from exc
    return _replay_detail(row)


@router.get("/patients/{patient_id}/decision-replays")
def list_synthetic_context_replays(
    patient_id: UUID,
    request: Request,
    limit: int = Query(default=20, ge=1, le=100),
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(_require_m5_role("clinician")),
    db: Session = Depends(get_tenant_db_session),
):
    """List immutable synthetic context captures visible under the current patient grant."""
    _require_synthetic_purpose(
        principal, db, tenant, request, "patient_context.decision_replay.list"
    )
    try:
        _require_replay_snapshot_access(
            db, tenant=tenant, principal=principal, patient_id=str(patient_id)
        )
    except HTTPException:
        _audit_denial(
            db,
            tenant_id=tenant.tenant_id,
            principal=principal,
            request=request,
            action="patient_context.decision_replay.list",
        )
        raise

    rows = db.scalars(
        select(PatientContextReplay)
        .where(
            PatientContextReplay.tenant_id == tenant.tenant_id,
            PatientContextReplay.patient_id == str(patient_id),
        )
        .order_by(PatientContextReplay.created_at.desc(), PatientContextReplay.id.desc())
        .limit(limit)
    ).all()
    append_audit_event(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        action="patient_context.decision_replay.list",
        resource_type="PatientContextReplayCollection",
        resource_id=str(patient_id),
        outcome="success",
        correlation_id=request.state.request_id,
        metadata={"returned_count": len(rows), "synthetic_only": True},
    )
    db.commit()
    return {"items": [_replay_summary(row) for row in rows], "synthetic_only": True}


@router.get("/patients/{patient_id}/decision-replays/{replay_id}")
def get_synthetic_context_replay(
    patient_id: UUID,
    replay_id: UUID,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(_require_m5_role("clinician")),
    db: Session = Depends(get_tenant_db_session),
):
    """Return the exact stored snapshot after rechecking current patient access and its digest."""
    _require_synthetic_purpose(
        principal, db, tenant, request, "patient_context.decision_replay.read"
    )
    try:
        _require_replay_snapshot_access(
            db, tenant=tenant, principal=principal, patient_id=str(patient_id)
        )
    except HTTPException:
        _audit_denial(
            db,
            tenant_id=tenant.tenant_id,
            principal=principal,
            request=request,
            action="patient_context.decision_replay.read",
        )
        raise

    row = db.scalar(
        select(PatientContextReplay).where(
            PatientContextReplay.id == str(replay_id),
            PatientContextReplay.tenant_id == tenant.tenant_id,
            PatientContextReplay.patient_id == str(patient_id),
        )
    )
    if row is None:
        _audit_denial(
            db,
            tenant_id=tenant.tenant_id,
            principal=principal,
            request=request,
            action="patient_context.decision_replay.read",
        )
        raise HTTPException(status_code=404, detail="Context replay is unavailable")

    calculated = _replay_snapshot_sha256(row.snapshot_json)
    if not hmac.compare_digest(calculated, row.snapshot_sha256):
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action="patient_context.decision_replay.integrity_failed",
            resource_type="PatientContextReplay",
            resource_id=row.id,
            outcome="error",
            correlation_id=request.state.request_id,
            metadata={"stored_snapshot_sha256": row.snapshot_sha256},
        )
        db.commit()
        raise HTTPException(
            status_code=409, detail="Stored context replay failed integrity verification"
        )

    append_audit_event(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        action="patient_context.decision_replay.read",
        resource_type="PatientContextReplay",
        resource_id=row.id,
        outcome="success",
        correlation_id=request.state.request_id,
        metadata={"snapshot_sha256": row.snapshot_sha256, "integrity_status": "verified"},
    )
    db.commit()
    return _replay_detail(row)


CONTEXT_COMPARISON_VERSION = "northstar.synthetic-context-replay-comparison.v1"
CONTEXT_COMPARISON_SCOPE = "synthetic_nonclinical_context_change_comparison"
MAX_CONTEXT_COMPARISON_RECORDS = 2000
MAX_CONTEXT_COMPARISON_RESULT_BYTES = 1_000_000
CONTEXT_COMPARISON_CREATED_ACTION = "patient_context.decision_replay.comparison.created"


def _comparison_record_identity(item: dict[str, Any]) -> dict[str, str]:
    provenance = item.get("provenance") or {}
    return {
        "resource_type": str(item.get("resource_type") or "Unknown"),
        "source_system": str(provenance.get("source_system") or "unknown"),
        "source_record_id_external": str(
            provenance.get("source_record_id_external")
            or provenance.get("source_record_id")
            or item.get("resource_id")
            or "unknown"
        ),
    }


def _comparison_record_key(identity: dict[str, str]) -> tuple[str, str, str]:
    return (
        identity["resource_type"],
        identity["source_system"],
        identity["source_record_id_external"],
    )


def _comparison_record_sha256(item: dict[str, Any]) -> str:
    payload = {
        "resource_type": item.get("resource_type"),
        "encounter_id": item.get("encounter_id"),
        "relationship_scope": item.get("relationship_scope"),
        "effective_time": item.get("effective_time"),
        "provenance": item.get("provenance"),
        "resource_data": item.get("resource_data"),
    }
    return hashlib.sha256(canonical_json(payload)).hexdigest()


def _comparison_snapshot_records(snapshot: dict[str, Any]) -> list[dict[str, Any]]:
    patient = snapshot.get("patient")
    timeline = snapshot.get("timeline")
    if not isinstance(patient, dict) or not isinstance(timeline, list):
        raise HTTPException(
            status_code=409,
            detail="Stored context replay has an invalid snapshot shape",
        )

    patient_record = {
        "resource_type": "Patient",
        "resource_id": patient.get("patient_id"),
        "encounter_id": snapshot.get("encounter_id"),
        "relationship_scope": "patient",
        "effective_time": (patient.get("provenance") or {}).get("effective_time"),
        "provenance": patient.get("provenance") or {},
        "resource_data": patient.get("resource_data") or {},
    }
    records = [patient_record]
    for item in timeline:
        if not isinstance(item, dict):
            raise HTTPException(
                status_code=409,
                detail="Stored context replay contains an invalid record",
            )
        records.append(item)

    if len(records) > MAX_CONTEXT_COMPARISON_RECORDS:
        raise HTTPException(
            status_code=413,
            detail="The context contains too many records for one comparison",
        )
    return records


def _comparison_record_descriptor(item: dict[str, Any]) -> dict[str, Any]:
    provenance = item.get("provenance") or {}
    return {
        **_comparison_record_identity(item),
        "source_version_id": provenance.get("source_version_id"),
        "source_payload_sha256": provenance.get("payload_sha256"),
        "record_sha256": _comparison_record_sha256(item),
        "effective_time": item.get("effective_time"),
        "source_last_updated_at": provenance.get("source_last_updated_at"),
        "received_at": provenance.get("received_at"),
        "transform_version": provenance.get("transform_version"),
        "import_batch_id": provenance.get("import_batch_id"),
    }


def _compare_context_record_sets(
    baseline_records: list[dict[str, Any]],
    current_records: list[dict[str, Any]],
) -> tuple[dict[str, int], list[dict[str, Any]]]:
    def group(records: list[dict[str, Any]]) -> dict[tuple[str, str, str], list[dict[str, Any]]]:
        grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
        for item in records:
            identity = _comparison_record_identity(item)
            grouped.setdefault(_comparison_record_key(identity), []).append(item)
        return grouped

    baseline = group(baseline_records)
    current = group(current_records)
    counts = {
        "baseline_records": len(baseline_records),
        "current_records": len(current_records),
        "added": 0,
        "changed": 0,
        "missing": 0,
        "ambiguous": 0,
        "unchanged": 0,
    }
    changes: list[dict[str, Any]] = []

    for key in sorted(set(baseline) | set(current)):
        before = baseline.get(key, [])
        after = current.get(key, [])
        identity = {
            "resource_type": key[0],
            "source_system": key[1],
            "source_record_id_external": key[2],
        }
        if len(before) > 1 or len(after) > 1:
            counts["ambiguous"] += 1
            changes.append(
                {
                    "status": "ambiguous",
                    "identity": identity,
                    "baseline": [_comparison_record_descriptor(item) for item in before],
                    "current": [_comparison_record_descriptor(item) for item in after],
                }
            )
            continue
        if not before:
            counts["added"] += 1
            changes.append(
                {
                    "status": "added",
                    "identity": identity,
                    "baseline": None,
                    "current": _comparison_record_descriptor(after[0]),
                }
            )
            continue
        if not after:
            counts["missing"] += 1
            changes.append(
                {
                    "status": "missing",
                    "identity": identity,
                    "baseline": _comparison_record_descriptor(before[0]),
                    "current": None,
                }
            )
            continue
        before_hash = _comparison_record_sha256(before[0])
        after_hash = _comparison_record_sha256(after[0])
        if before_hash == after_hash:
            counts["unchanged"] += 1
        else:
            counts["changed"] += 1
            changes.append(
                {
                    "status": "changed",
                    "identity": identity,
                    "baseline": _comparison_record_descriptor(before[0]),
                    "current": _comparison_record_descriptor(after[0]),
                }
            )

    return counts, changes


@router.post("/patients/{patient_id}/decision-replays/{replay_id}/compare-current", status_code=201)
def compare_synthetic_context_replay_to_current(
    patient_id: UUID,
    replay_id: UUID,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(_require_m5_role("clinician")),
    db: Session = Depends(get_tenant_db_session),
):
    """
    Compare stored and current synthetic context without clinical interpretation.
    """
    action = "patient_context.decision_replay.compare_current"
    _require_synthetic_purpose(principal, db, tenant, request, action)
    try:
        _require_replay_snapshot_access(
            db, tenant=tenant, principal=principal, patient_id=str(patient_id)
        )
    except HTTPException:
        _audit_denial(
            db,
            tenant_id=tenant.tenant_id,
            principal=principal,
            request=request,
            action=action,
        )
        raise

    row = db.scalar(
        select(PatientContextReplay).where(
            PatientContextReplay.id == str(replay_id),
            PatientContextReplay.tenant_id == tenant.tenant_id,
            PatientContextReplay.patient_id == str(patient_id),
        )
    )
    if row is None:
        _audit_denial(
            db,
            tenant_id=tenant.tenant_id,
            principal=principal,
            request=request,
            action=action,
        )
        raise HTTPException(status_code=404, detail="Context replay is unavailable")

    baseline_snapshot = row.snapshot_json
    calculated = _replay_snapshot_sha256(baseline_snapshot)
    baseline_mapping = (
        baseline_snapshot.get("clinical_input_mapping")
        if isinstance(baseline_snapshot, dict)
        else None
    )
    baseline_is_valid = (
        isinstance(baseline_snapshot, dict)
        and isinstance(baseline_mapping, dict)
        and hmac.compare_digest(calculated, row.snapshot_sha256)
        and row.scope == REPLAY_SCOPE
        and baseline_snapshot.get("scope") == REPLAY_SCOPE
        and baseline_snapshot.get("synthetic_only") is True
        and baseline_snapshot.get("patient_id") == str(patient_id)
        and baseline_snapshot.get("encounter_id") == row.encounter_id
        and baseline_snapshot.get("clinical_draft_generation_enabled") is False
        and baseline_mapping.get("status") == "not_approved"
    )
    if not baseline_is_valid:
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action=f"{action}.integrity_failed",
            resource_type="PatientContextReplay",
            resource_id=row.id,
            outcome="error",
            correlation_id=request.state.request_id,
            metadata={"stored_snapshot_sha256": row.snapshot_sha256},
        )
        db.commit()
        raise HTTPException(
            status_code=409,
            detail="Stored context replay failed integrity or synthetic-scope verification",
        )

    try:
        current_context = read_synthetic_decision_context(
            db,
            tenant_id=tenant.tenant_id,
            patient_id=str(patient_id),
            subject=principal.subject,
            site_id=tenant.site_id,
            encounter_id=row.encounter_id,
        )
        baseline_records = _comparison_snapshot_records(baseline_snapshot)
        current_records = _comparison_snapshot_records(
            {
                "patient": current_context["patient"],
                "timeline": current_context["timeline"],
                "encounter_id": row.encounter_id,
            }
        )
    except HTTPException:
        _audit_denial(
            db,
            tenant_id=tenant.tenant_id,
            principal=principal,
            request=request,
            action=action,
        )
        raise

    counts, changes = _compare_context_record_sets(baseline_records, current_records)
    if (
        counts["baseline_records"] > MAX_CONTEXT_COMPARISON_RECORDS
        or counts["current_records"] > MAX_CONTEXT_COMPARISON_RECORDS
    ):
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action=f"{action}.rejected",
            resource_type="PatientContextReplay",
            resource_id=row.id,
            outcome="rejected",
            correlation_id=request.state.request_id,
            metadata={"reason": "comparison_record_limit"},
        )
        db.commit()
        raise HTTPException(status_code=413, detail="Context comparison record limit exceeded")

    compared_at = datetime.now(timezone.utc).isoformat()
    comparison_payload = {
        "comparison_version": CONTEXT_COMPARISON_VERSION,
        "scope": CONTEXT_COMPARISON_SCOPE,
        "synthetic_only": True,
        "patient_id": str(patient_id),
        "encounter_id": row.encounter_id,
        "baseline": {
            "replay_id": row.id,
            "snapshot_sha256": row.snapshot_sha256,
            "captured_at": _replay_created_at_isoformat(row),
        },
        "current": {"snapshot_sha256": current_context["snapshot_sha256"]},
        "compared_at": compared_at,
        "counts": counts,
        "changes": changes,
        "clinical_input_mapping": {
            "status": "not_approved",
            "version": None,
            "clinical_draft_generation_enabled": False,
            "reason_code": "clinician_input_mapping_not_approved",
        },
        "clinical_draft_generation_enabled": False,
        "interpretation": "none_nonclinical_record_comparison_only",
    }
    encoded_comparison = canonical_json(comparison_payload)
    if len(encoded_comparison) > MAX_CONTEXT_COMPARISON_RESULT_BYTES:
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action=f"{action}.rejected",
            resource_type="PatientContextReplayComparison",
            resource_id=row.id,
            outcome="rejected",
            correlation_id=request.state.request_id,
            metadata={
                "reason": "comparison_result_size_limit",
                "max_bytes": MAX_CONTEXT_COMPARISON_RESULT_BYTES,
                "baseline_snapshot_sha256": row.snapshot_sha256,
                "current_context_sha256": current_context["snapshot_sha256"],
            },
        )
        db.commit()
        raise HTTPException(
            status_code=413,
            detail="The synthetic context comparison is too large to preserve as one audit artifact",
        )

    comparison_sha256 = hashlib.sha256(encoded_comparison).hexdigest()
    event = append_audit_event(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        action=CONTEXT_COMPARISON_CREATED_ACTION,
        resource_type="PatientContextReplayComparison",
        resource_id=row.id,
        outcome="success",
        correlation_id=request.state.request_id,
        metadata={
            "comparison_sha256": comparison_sha256,
            "comparison_payload": comparison_payload,
            "synthetic_only": True,
            "clinical_draft_generation_enabled": False,
        },
    )
    db.commit()
    return {
        **comparison_payload,
        "comparison_id": event.id,
        "comparison_sha256": comparison_sha256,
        "audit_event_hash": event.event_hash,
        "audit_event_previous_hash": event.previous_hash,
        "integrity_status": "recorded",
    }


@router.get("/patients/{patient_id}/decision-replays/{replay_id}/comparisons/{comparison_id}")
def get_synthetic_context_replay_comparison(
    patient_id: UUID,
    replay_id: UUID,
    comparison_id: UUID,
    request: Request,
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(_require_m5_role("clinician")),
    db: Session = Depends(get_tenant_db_session),
):
    """Reopen a saved comparison artifact after rechecking current access and its digest."""
    action = "patient_context.decision_replay.comparison.read"
    _require_synthetic_purpose(principal, db, tenant, request, action)
    try:
        _require_replay_snapshot_access(
            db, tenant=tenant, principal=principal, patient_id=str(patient_id)
        )
    except HTTPException:
        _audit_denial(
            db,
            tenant_id=tenant.tenant_id,
            principal=principal,
            request=request,
            action=action,
        )
        raise

    replay = db.scalar(
        select(PatientContextReplay).where(
            PatientContextReplay.id == str(replay_id),
            PatientContextReplay.tenant_id == tenant.tenant_id,
            PatientContextReplay.patient_id == str(patient_id),
        )
    )
    if replay is None:
        _audit_denial(
            db,
            tenant_id=tenant.tenant_id,
            principal=principal,
            request=request,
            action=action,
        )
        raise HTTPException(status_code=404, detail="Context replay is unavailable")

    replay_hash = _replay_snapshot_sha256(replay.snapshot_json)
    if not hmac.compare_digest(replay_hash, replay.snapshot_sha256):
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action=f"{action}.replay_integrity_failed",
            resource_type="PatientContextReplay",
            resource_id=replay.id,
            outcome="error",
            correlation_id=request.state.request_id,
            metadata={"stored_snapshot_sha256": replay.snapshot_sha256},
        )
        db.commit()
        raise HTTPException(
            status_code=409, detail="Stored context replay failed integrity verification"
        )

    event = db.scalar(
        select(AuditEvent).where(
            AuditEvent.id == str(comparison_id),
            AuditEvent.tenant_id == tenant.tenant_id,
            AuditEvent.action == CONTEXT_COMPARISON_CREATED_ACTION,
            AuditEvent.resource_type == "PatientContextReplayComparison",
            AuditEvent.resource_id == replay.id,
            AuditEvent.outcome == "success",
        )
    )
    if event is None:
        _audit_denial(
            db,
            tenant_id=tenant.tenant_id,
            principal=principal,
            request=request,
            action=action,
        )
        raise HTTPException(status_code=404, detail="Saved context comparison is unavailable")

    metadata = event.metadata_json if isinstance(event.metadata_json, dict) else {}
    comparison_payload = metadata.get("comparison_payload")
    stored_comparison_sha256 = metadata.get("comparison_sha256")
    baseline_payload = (
        comparison_payload.get("baseline") if isinstance(comparison_payload, dict) else None
    )
    mapping_payload = (
        comparison_payload.get("clinical_input_mapping")
        if isinstance(comparison_payload, dict)
        else None
    )
    payload_is_valid = (
        isinstance(comparison_payload, dict)
        and isinstance(stored_comparison_sha256, str)
        and isinstance(baseline_payload, dict)
        and isinstance(mapping_payload, dict)
        and comparison_payload.get("scope") == CONTEXT_COMPARISON_SCOPE
        and comparison_payload.get("synthetic_only") is True
        and comparison_payload.get("patient_id") == str(patient_id)
        and comparison_payload.get("encounter_id") == replay.encounter_id
        and baseline_payload.get("replay_id") == replay.id
        and baseline_payload.get("snapshot_sha256") == replay.snapshot_sha256
        and comparison_payload.get("clinical_draft_generation_enabled") is False
        and mapping_payload.get("status") == "not_approved"
        and hmac.compare_digest(
            hashlib.sha256(canonical_json(comparison_payload)).hexdigest(),
            stored_comparison_sha256,
        )
    )
    if not payload_is_valid:
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action=f"{action}.integrity_failed",
            resource_type="PatientContextReplayComparison",
            resource_id=replay.id,
            outcome="error",
            correlation_id=request.state.request_id,
            metadata={
                "comparison_id": event.id,
                "stored_comparison_sha256": (
                    stored_comparison_sha256 if isinstance(stored_comparison_sha256, str) else None
                ),
            },
        )
        db.commit()
        raise HTTPException(
            status_code=409,
            detail="Saved context comparison failed integrity or synthetic-scope verification",
        )

    assert isinstance(comparison_payload, dict)
    assert isinstance(stored_comparison_sha256, str)
    append_audit_event(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        action=action,
        resource_type="PatientContextReplayComparison",
        resource_id=replay.id,
        outcome="success",
        correlation_id=request.state.request_id,
        metadata={
            "comparison_id": event.id,
            "comparison_sha256": stored_comparison_sha256,
            "integrity_status": "verified",
        },
    )
    db.commit()
    return {
        **comparison_payload,
        "comparison_id": event.id,
        "comparison_sha256": stored_comparison_sha256,
        "audit_event_hash": event.event_hash,
        "audit_event_previous_hash": event.previous_hash,
        "integrity_status": "verified",
    }


@router.get("/patients/{patient_id}/decision-replays/{replay_id}/comparisons")
def list_synthetic_context_replay_comparisons(
    patient_id: UUID,
    replay_id: UUID,
    request: Request,
    limit: int = Query(default=50, ge=1, le=100),
    tenant: TenantContext = Depends(get_tenant_context),
    principal: Principal = Depends(_require_m5_role("clinician")),
    db: Session = Depends(get_tenant_db_session),
):
    """List saved comparison receipts after rechecking patient access and artifact digests."""
    action = "patient_context.decision_replay.comparison.list"
    _require_synthetic_purpose(principal, db, tenant, request, action)
    try:
        _require_replay_snapshot_access(
            db, tenant=tenant, principal=principal, patient_id=str(patient_id)
        )
    except HTTPException:
        _audit_denial(
            db,
            tenant_id=tenant.tenant_id,
            principal=principal,
            request=request,
            action=action,
        )
        raise

    replay = db.scalar(
        select(PatientContextReplay).where(
            PatientContextReplay.id == str(replay_id),
            PatientContextReplay.tenant_id == tenant.tenant_id,
            PatientContextReplay.patient_id == str(patient_id),
        )
    )
    if replay is None:
        _audit_denial(
            db,
            tenant_id=tenant.tenant_id,
            principal=principal,
            request=request,
            action=action,
        )
        raise HTTPException(status_code=404, detail="Context replay is unavailable")

    replay_hash = _replay_snapshot_sha256(replay.snapshot_json)
    if not hmac.compare_digest(replay_hash, replay.snapshot_sha256):
        append_audit_event(
            db,
            tenant_id=tenant.tenant_id,
            actor_sub=principal.subject,
            action=f"{action}.replay_integrity_failed",
            resource_type="PatientContextReplay",
            resource_id=replay.id,
            outcome="error",
            correlation_id=request.state.request_id,
            metadata={"stored_snapshot_sha256": replay.snapshot_sha256},
        )
        db.commit()
        raise HTTPException(
            status_code=409, detail="Stored context replay failed integrity verification"
        )

    events = db.scalars(
        select(AuditEvent)
        .where(
            AuditEvent.tenant_id == tenant.tenant_id,
            AuditEvent.action == CONTEXT_COMPARISON_CREATED_ACTION,
            AuditEvent.resource_type == "PatientContextReplayComparison",
            AuditEvent.resource_id == replay.id,
            AuditEvent.outcome == "success",
        )
        .order_by(AuditEvent.occurred_at.desc(), AuditEvent.id.desc())
        .limit(limit)
    ).all()

    items: list[dict[str, Any]] = []
    integrity_failed_count = 0
    for event in events:
        metadata = event.metadata_json if isinstance(event.metadata_json, dict) else {}
        comparison_payload = metadata.get("comparison_payload")
        stored_comparison_sha256 = metadata.get("comparison_sha256")
        baseline_payload = (
            comparison_payload.get("baseline") if isinstance(comparison_payload, dict) else None
        )
        mapping_payload = (
            comparison_payload.get("clinical_input_mapping")
            if isinstance(comparison_payload, dict)
            else None
        )
        payload_is_valid = (
            isinstance(comparison_payload, dict)
            and isinstance(stored_comparison_sha256, str)
            and isinstance(baseline_payload, dict)
            and isinstance(mapping_payload, dict)
            and comparison_payload.get("scope") == CONTEXT_COMPARISON_SCOPE
            and comparison_payload.get("synthetic_only") is True
            and comparison_payload.get("patient_id") == str(patient_id)
            and comparison_payload.get("encounter_id") == replay.encounter_id
            and baseline_payload.get("replay_id") == replay.id
            and baseline_payload.get("snapshot_sha256") == replay.snapshot_sha256
            and comparison_payload.get("clinical_draft_generation_enabled") is False
            and mapping_payload.get("status") == "not_approved"
            and hmac.compare_digest(
                hashlib.sha256(canonical_json(comparison_payload)).hexdigest(),
                stored_comparison_sha256,
            )
        )
        counts_payload = (
            comparison_payload.get("counts")
            if isinstance(comparison_payload, dict)
            and isinstance(comparison_payload.get("counts"), dict)
            else None
        )
        compared_at = (
            comparison_payload.get("compared_at")
            if isinstance(comparison_payload, dict)
            and isinstance(comparison_payload.get("compared_at"), str)
            else None
        )
        if not payload_is_valid:
            integrity_failed_count += 1

        items.append(
            {
                "comparison_id": event.id,
                "comparison_sha256": (
                    stored_comparison_sha256 if isinstance(stored_comparison_sha256, str) else None
                ),
                "audit_event_hash": event.event_hash,
                "audit_event_previous_hash": event.previous_hash,
                "compared_at": compared_at,
                "counts": counts_payload,
                "integrity_status": "verified" if payload_is_valid else "failed",
            }
        )

    append_audit_event(
        db,
        tenant_id=tenant.tenant_id,
        actor_sub=principal.subject,
        action=action,
        resource_type="PatientContextReplayComparisonCollection",
        resource_id=replay.id,
        outcome="error" if integrity_failed_count else "success",
        correlation_id=request.state.request_id,
        metadata={
            "returned_count": len(items),
            "integrity_failed_count": integrity_failed_count,
            "synthetic_only": True,
        },
    )
    db.commit()
    return {"items": items, "synthetic_only": True}
