from uuid import uuid4

from fastapi import status

from app.core.security import get_current_principal
from app.clinical_rules.models import RulePackVersion
from app.db.models import AuditEvent, UserMembership
from app.main import app
from conftest import admin_session, principal_for


def _manager(tenant_id: str):
    return principal_for(tenant_id, {"clinical_safety_reviewer"}, acr="2")


def _pack_body(pack_id: str = "synthetic.api-pack", version: str = "0.1.0") -> dict:
    return {
        "pack_id": pack_id,
        "version": version,
        "jurisdiction": "XX",
        "care_pathway": "synthetic-test-only",
        "state": "draft",
        "required_inputs": [
            {
                "requirement_id": "synthetic-field",
                "input_path": "context.synthetic_field",
                "description": "Synthetic field metadata; no clinical meaning",
            }
        ],
    }


def _add_manager_membership(tenant_id: str) -> None:
    db = admin_session()
    try:
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                subject="test-user-001",
                role="clinical_safety_reviewer",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()


def test_clinical_safety_reviewer_can_create_and_list_draft_rule_pack(client, tenant_id):
    _add_manager_membership(tenant_id)
    app.dependency_overrides[get_current_principal] = lambda: _manager(tenant_id)

    created = client.post(
        "/api/v1/clinical-rules/rule-packs",
        headers={"X-Tenant-ID": tenant_id},
        json=_pack_body(),
    )
    assert created.status_code == status.HTTP_201_CREATED, created.text
    record = created.json()
    assert record["pack_id"] == "synthetic.api-pack"
    assert record["version"] == "0.1.0"
    assert record["state"] == "draft"
    assert len(record["manifest_sha256"]) == 64
    assert record["created_by"] == "test-user-001"

    listed = client.get(
        "/api/v1/clinical-rules/rule-packs",
        headers={"X-Tenant-ID": tenant_id},
    )
    assert listed.status_code == status.HTTP_200_OK, listed.text
    assert len(listed.json()["items"]) == 1
    assert listed.json()["items"][0]["id"] == record["id"]

    db = admin_session()
    try:
        event = (
            db.query(AuditEvent)
            .filter(
                AuditEvent.tenant_id == tenant_id,
                AuditEvent.resource_id == record["id"],
                AuditEvent.resource_type == "rule_pack_version",
            )
            .one()
        )
        assert event.action == "clinical_rules.rule_pack_version.created"
    finally:
        db.close()


def test_clinician_role_cannot_manage_rule_pack_registry(client, tenant_id):
    app.dependency_overrides[get_current_principal] = lambda: principal_for(
        tenant_id, {"clinician"}, acr="2"
    )
    response = client.get(
        "/api/v1/clinical-rules/rule-packs",
        headers={"X-Tenant-ID": tenant_id},
    )
    assert response.status_code == status.HTTP_403_FORBIDDEN


def _assert_draft_write_rejected_and_audited(client, tenant_id, body):
    _add_manager_membership(tenant_id)
    app.dependency_overrides[get_current_principal] = lambda: _manager(tenant_id)
    response = client.post(
        "/api/v1/clinical-rules/rule-packs",
        headers={"X-Tenant-ID": tenant_id},
        json=body,
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY, response.text

    db = admin_session()
    try:
        assert (
            db.query(RulePackVersion)
            .filter(RulePackVersion.tenant_id == tenant_id)
            .count()
            == 0
        )
        denial = (
            db.query(AuditEvent)
            .filter(
                AuditEvent.tenant_id == tenant_id,
                AuditEvent.action == "clinical_rules.rule_pack_version.create_rejected",
            )
            .one()
        )
        assert denial.outcome == "denied"
    finally:
        db.close()


def test_registry_rejects_non_draft_pack(client, tenant_id):
    body = _pack_body()
    body["state"] = "approved"
    _assert_draft_write_rejected_and_audited(client, tenant_id, body)


def test_registry_rejects_client_supplied_approval_metadata(client, tenant_id):
    body = _pack_body()
    body["approvals"] = [
        {
            "approver_subject": "unverified-claim",
            "approver_role": "qualified_clinician",
            "approval_scope": "synthetic-test-only",
            "approved_at": "2026-11-29T12:00:00Z",
            "approval_reference": "self-asserted",
        }
    ]
    _assert_draft_write_rejected_and_audited(client, tenant_id, body)


def test_registry_rejects_client_supplied_source_rights_clearance(client, tenant_id):
    body = _pack_body()
    body["evidence_sources"] = [
        {
            "source_id": "synthetic.source",
            "title": "Synthetic source metadata",
            "version": "0.0",
            "jurisdiction": "XX",
            "locator": "fixture-only",
            "rights_state": "cleared",
        }
    ]
    _assert_draft_write_rejected_and_audited(client, tenant_id, body)


def test_duplicate_rule_pack_version_returns_conflict_and_is_audited(client, tenant_id):
    _add_manager_membership(tenant_id)
    app.dependency_overrides[get_current_principal] = lambda: _manager(tenant_id)
    headers = {"X-Tenant-ID": tenant_id}
    first = client.post(
        "/api/v1/clinical-rules/rule-packs",
        headers=headers,
        json=_pack_body(),
    )
    second = client.post(
        "/api/v1/clinical-rules/rule-packs",
        headers=headers,
        json=_pack_body(),
    )

    assert first.status_code == status.HTTP_201_CREATED
    assert second.status_code == status.HTTP_409_CONFLICT

    db = admin_session()
    try:
        conflict = (
            db.query(AuditEvent)
            .filter(
                AuditEvent.tenant_id == tenant_id,
                AuditEvent.action == "clinical_rules.rule_pack_version.create_conflict",
            )
            .one()
        )
        assert conflict.outcome == "denied"
    finally:
        db.close()


def test_rule_pack_registry_lists_only_current_tenant_rows(client, tenant_id, other_tenant_id):
    _add_manager_membership(tenant_id)
    db = admin_session()
    try:
        for current_tenant, suffix in ((tenant_id, "a"), (other_tenant_id, "b")):
            db.add(
                RulePackVersion(
                    id=str(uuid4()),
                    tenant_id=current_tenant,
                    pack_id=f"synthetic.tenant-{suffix}",
                    version="0.1.0",
                    jurisdiction="XX",
                    care_pathway="synthetic-test-only",
                    state="draft",
                    manifest_sha256=suffix * 64,
                    manifest_json={"pack_id": f"synthetic.tenant-{suffix}"},
                    created_by="synthetic-test-actor",
                )
            )
        db.commit()
    finally:
        db.close()

    app.dependency_overrides[get_current_principal] = lambda: _manager(tenant_id)
    response = client.get(
        "/api/v1/clinical-rules/rule-packs",
        headers={"X-Tenant-ID": tenant_id},
    )
    assert response.status_code == status.HTTP_200_OK, response.text
    items = response.json()["items"]
    assert len(items) == 1
    assert items[0]["pack_id"] == "synthetic.tenant-a"
