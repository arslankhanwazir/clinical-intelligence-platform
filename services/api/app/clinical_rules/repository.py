from uuid import uuid4

from sqlalchemy.orm import Session

from app.clinical_rules.engine import pack_manifest_sha256
from app.clinical_rules.models import RulePackVersion
from app.clinical_rules.schemas import RightsState, RulePackManifest, RulePackState
from app.db.audit import append_audit_event


def create_draft_rule_pack_version(
    db: Session,
    *,
    tenant_id: str,
    actor_sub: str,
    correlation_id: str,
    pack: RulePackManifest,
) -> RulePackVersion:
    """Persist one immutable, unapproved draft manifest and its audit event.

    The caller must obtain tenant_id and actor_sub from authenticated, tenant-scoped request
    context. PostgreSQL RLS supplies a second tenant boundary.

    Draft registration deliberately rejects client-supplied approval records and rights claims.
    Approval identity/credentials and source permissions must be verified by a separate trusted
    review process before any future state transition. This path accepts only unreviewed sources.
    A new immutable row is required for every version/state snapshot. The manifest must contain
    rule metadata only, never patient values or PHI.
    """
    if pack.state != RulePackState.DRAFT:
        raise ValueError("only draft rule packs can be created through this write path")
    if pack.approvals:
        raise ValueError("client-supplied approval metadata is not accepted by draft registration")
    if any(source.rights_state != RightsState.UNREVIEWED for source in pack.evidence_sources):
        raise ValueError("source rights must remain unreviewed until trusted verification")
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
