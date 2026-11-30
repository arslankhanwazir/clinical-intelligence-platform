from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.db.audit import verify_audit_chain
from app.db.models import AuditEvent, Tenant


@dataclass(frozen=True)
class TenantAuditVerificationResult:
    tenant_id: str
    total_events: int
    is_valid: bool
    broken_sequence_id: str | None = None
    failure_reason: str | None = None


def verify_tenant_audit_ledger(
    session: Session,
    tenant_id: str,
) -> TenantAuditVerificationResult:
    """Verify the complete ordered audit chain for a specific tenant.

    Respects PostgreSQL RLS and tenant boundaries without superuser bypass.
    Emits a content-free verification report.
    """
    # Set the tenant context before reading the RLS-protected audit ledger.
    if session.get_bind().dialect.name == "postgresql":
        session.execute(
            text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
            {"tenant_id": tenant_id},
        )

    events = session.scalars(
        select(AuditEvent)
        .where(AuditEvent.tenant_id == tenant_id)
        .order_by(AuditEvent.occurred_at.asc(), AuditEvent.id.asc())
    ).all()

    if not events:
        return TenantAuditVerificationResult(
            tenant_id=tenant_id,
            total_events=0,
            is_valid=True,
        )

    # Validate unbroken chain
    event_list = list(events)
    is_valid = verify_audit_chain(event_list)

    if is_valid:
        return TenantAuditVerificationResult(
            tenant_id=tenant_id,
            total_events=len(event_list),
            is_valid=True,
        )

    # If invalid, isolate the exact broken event ID without leaking event payload
    broken_id = None
    reason = "Hash chain broken or payload tampered"
    for i in range(1, len(event_list) + 1):
        if not verify_audit_chain(event_list[:i]):
            broken_id = event_list[i - 1].id
            break

    return TenantAuditVerificationResult(
        tenant_id=tenant_id,
        total_events=len(event_list),
        is_valid=False,
        broken_sequence_id=broken_id,
        failure_reason=reason,
    )


def verify_all_tenants_audit_ledgers(
    session: Session,
) -> dict[str, Any]:
    """Verify all tenant audit chains sequentially across active tenants."""
    tenants = session.scalars(select(Tenant)).all()
    results = []
    all_valid = True
    total_events_checked = 0

    for tenant in tenants:
        res = verify_tenant_audit_ledger(session, tenant.id)
        results.append(
            {
                "tenant_id": res.tenant_id,
                "total_events": res.total_events,
                "is_valid": res.is_valid,
                "broken_sequence_id": res.broken_sequence_id,
            }
        )
        total_events_checked += res.total_events
        if not res.is_valid:
            all_valid = False

    return {
        "status": "passed" if all_valid else "failed",
        "tenants_checked": len(tenants),
        "total_events_verified": total_events_checked,
        "results": results,
    }
