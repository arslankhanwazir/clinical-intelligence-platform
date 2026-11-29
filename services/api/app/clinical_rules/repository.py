from uuid import uuid4

from sqlalchemy.orm import Session

from app.clinical_rules.engine import pack_manifest_sha256
from app.clinical_rules.models import RulePackVersion
from app.clinical_rules.schemas import RulePackManifest, RulePackState
from app.db.audit import append_audit_event


def create_draft_rule_pack_version(
    db: Session,
    *,
    tenant_id: str,
    actor_sub: str,
    correlation_id: str,
    pack: RulePackManifest,
) -> RulePackVersion:
    """Persist one immutable draft manifest and its audit event in the caller's transaction.

    The caller must obtain tenant_id and actor_sub from the authenticated, tenant-scoped request
    context (for example, get_tenant_db_session and get_current_principal). Never pass client-
    supplied tenant or actor values. PostgreSQL RLS supplies a second tenant boundary.

    This write path intentionally accepts draft packs only. Promotion to review/approved/retired
    states requires a separate trusted workflow that verifies approvals and rights evidence; that
    workflow is not implemented here. A new immutable row is required for every version/state
    snapshot. The manifest must contain rule metadata only, never patient values or PHI.
    """
    if pack.state != RulePackState.DRAFT:
        raise ValueError("only draft rule packs can be created through this write path")
    if not tenant_id.strip() or not actor_sub.strip() or not correlation_id.strip():
        raise ValueError("tenant, actor and correlation identifiers are required")

    row = RulePackVersion(
        id=str(uuid4()),
        tenant_id=tenant_id,
        pack_id=pack.pack_id,
        version=pack.version,
        jurisdiction=pack.jurisdiction,
        care_pathway=pack.care_pathway,
        state=pack.state.value,
        effective_from=pack.effective_from,
        effective_to=pack.effective_to,
        manifest_sha256=pack_manifest_sha256(pack),
        manifest_json=pack.model_dump(mode="json"),
        created_by=actor_sub,
    )
    db.add(row)
    db.flush()

    append_audit_event(
        db,
        tenant_id=tenant_id,
        actor_sub=actor_sub,
        action="clinical_rules.rule_pack_version.created",
        resource_type="rule_pack_version",
        resource_id=row.id,
        outcome="success",
        correlation_id=correlation_id,
    )
    return row
