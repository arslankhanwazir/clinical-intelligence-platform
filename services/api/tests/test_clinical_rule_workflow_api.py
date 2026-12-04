from uuid import uuid4

from fastapi import status

from app.core.identity import Principal
from app.core.security import get_current_principal
from app.clinical_rules.models import RulePackVersion, RulePackWorkflowEvent
from app.db.models import AuditEvent, UserMembership
from app.main import app
from conftest import admin_session, principal_for


def _add_membership(tenant_id: str, subject: str, role: str) -> None:
    db = admin_session()
    try:
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                subject=subject,
                role=role,
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()


def _reviewer(tenant_id: str, subject: str = "reviewer-2") -> Principal:
    return Principal(
        subject=subject,
        roles=frozenset({"clinical_safety_reviewer"}),
        tenant_ids=frozenset({tenant_id}),
        site_ids=frozenset(),
        acr="2",
    )


def _workflow_pack_body() -> dict:
    return {
        "pack_id": "synthetic.workflow-api-pack",
        "version": "0.1.0",
        "jurisdiction": "ZZ",
        "care_pathway": "synthetic-routing-demonstration-only",
        "state": "draft",
        "effective_from": "2026-01-01",
        "effective_to": "2027-01-01",
        "evidence_sources": [
            {
                "source_id": "synthetic.source",
                "source_version_id": "00000000-0000-4000-8000-000000000011",
                "document_sha256": "a" * 64,
                "title": "Original synthetic metadata",
                "version": "fixture-1",
                "jurisdiction": "ZZ",
                "locator": "fixture:source#page-1",
                "rights_state": "unreviewed",
            }
        ],
        "required_inputs": [
            {
                "requirement_id": "synthetic-category",
                "input_path": "context.category",
                "description": "Synthetic category; no clinical meaning",
                "value_type": "string",
            }
        ],
        "rules": [
            {
                "rule_id": "synthetic.rule",
                "description": "Synthetic workflow-only rule",
                "result_code": "synthetic.workflow_result",
            }
        ],
    }


def test_api_workflow_requires_second_person_and_records_exact_manifest_approval(client, tenant_id):
    _add_membership(tenant_id, "test-user-001", "clinical_safety_reviewer")
    app.dependency_overrides[get_current_principal] = lambda: principal_for(
        tenant_id, {"clinical_safety_reviewer"}
    )
    headers = {"X-Tenant-ID": tenant_id}

    created = client.post(
        "/api/v1/clinical-rules/rule-packs",
        headers=headers,
        json=_workflow_pack_body(),
    )
    assert created.status_code == status.HTTP_201_CREATED, created.text
    record = created.json()
    digest = record["manifest_sha256"]
    version_id = record["id"]

    submitted = client.post(
        f"/api/v1/clinical-rules/rule-packs/{version_id}/submit",
        headers=headers,
        json={"manifest_sha256": digest},
    )
    assert submitted.status_code == status.HTTP_200_OK, submitted.text
    assert submitted.json()["workflow_state"] == "in_review"

    # The author cannot approve their own submitted pack.
    self_approval = client.post(
        f"/api/v1/clinical-rules/rule-packs/{version_id}/approve",
        headers=headers,
        json={
            "manifest_sha256": digest,
            "approval_reference": "sha256:" + "a" * 64,
        },
    )
    assert self_approval.status_code == status.HTTP_409_CONFLICT
    assert "author" in self_approval.json()["detail"]

    # A different tenant-level reviewer records a separate approval event bound to the exact
    # immutable manifest digest. M7 source permissions are independently checked at evaluation.
    _add_membership(tenant_id, "reviewer-2", "clinical_safety_reviewer")
    app.dependency_overrides[get_current_principal] = lambda: _reviewer(tenant_id)
    approved = client.post(
        f"/api/v1/clinical-rules/rule-packs/{version_id}/approve",
        headers=headers,
        json={
            "manifest_sha256": digest,
            "approval_reference": "sha256:" + "b" * 64,
        },
    )
    assert approved.status_code == status.HTTP_200_OK, approved.text
    approval_event = approved.json()["events"][0]
    assert approval_event["event_type"] == "approved"
    assert approval_event["manifest_sha256"] == digest
    assert approval_event["actor_sub"] == "reviewer-2"

    history = client.get(
        f"/api/v1/clinical-rules/rule-packs/{version_id}/history",
        headers=headers,
    )
    assert history.status_code == status.HTTP_200_OK, history.text
    assert history.json()["workflow_state"] == "approved"
    assert [event["event_type"] for event in history.json()["events"]] == [
        "submitted_for_review",
        "approved",
    ]

    db = admin_session()
    try:
        pack = db.get(RulePackVersion, version_id)
        assert pack is not None
        assert pack.state == "draft"  # base manifest row remains immutable
        workflow_events = (
            db.query(RulePackWorkflowEvent)
            .filter(RulePackWorkflowEvent.rule_pack_version_id == version_id)
            .all()
        )
        assert len(workflow_events) == 2
        assert workflow_events[-1].manifest_sha256 == digest
        assert workflow_events[-1].approval_reference == "sha256:" + "b" * 64
        denials = (
            db.query(AuditEvent)
            .filter(
                AuditEvent.tenant_id == tenant_id,
                AuditEvent.action == "clinical_rules.rule_pack.approve_rejected",
                AuditEvent.outcome == "denied",
            )
            .count()
        )
        assert denials == 1
    finally:
        db.close()


def test_tenant_admin_cannot_use_clinical_approval_route(client, tenant_id):
    _add_membership(tenant_id, "tenant-admin-2", "tenant_admin")
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        subject="tenant-admin-2",
        roles=frozenset({"tenant_admin"}),
        tenant_ids=frozenset({tenant_id}),
        site_ids=frozenset(),
        acr="2",
    )
    response = client.post(
        "/api/v1/clinical-rules/rule-packs/nonexistent/approve",
        headers={"X-Tenant-ID": tenant_id},
        json={
            "manifest_sha256": "a" * 64,
            "approval_reference": "sha256:" + "b" * 64,
        },
    )
    assert response.status_code == status.HTTP_403_FORBIDDEN
