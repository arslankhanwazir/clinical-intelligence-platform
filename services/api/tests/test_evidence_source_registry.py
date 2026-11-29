from datetime import date
from uuid import uuid4

from fastapi import status

from app.core.security import get_current_principal
from app.db.models import AuditEvent, UserMembership
from app.evidence.models import EvidenceSourceVersion
from app.main import app
from conftest import admin_session, principal_for


def _manager(tenant_id: str, site_ids: set[str] | None = None):
    return principal_for(
        tenant_id,
        {"clinical_safety_reviewer"},
        acr="2",
        site_ids=site_ids,
    )


def _source_body(source_id: str = "synthetic.source", version: str = "1.0") -> dict:
    return {
        "source_id": source_id,
        "version": version,
        "publisher": "Project-authored synthetic test metadata",
        "title": "Synthetic registry test source",
        "jurisdiction": "ZZ",
        "language": "en",
        "publication_date": "2026-11-29",
        "effective_from": "2026-11-29",
        "effective_to": "2027-11-28",
        "review_due_date": "2027-01-31",
        "licence": "Synthetic test fixture only",
        "source_locator": "fixture://source/test",
    }


def _add_manager_membership(tenant_id: str, site_id: str | None = None) -> None:
    db = admin_session()
    try:
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=site_id,
                subject="test-user-001",
                role="clinical_safety_reviewer",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()


def test_registry_manager_can_create_and_list_unreviewed_source_draft(client, tenant_id):
    _add_manager_membership(tenant_id)
    app.dependency_overrides[get_current_principal] = lambda: _manager(tenant_id)
    headers = {"X-Tenant-ID": tenant_id}

    created = client.post(
        "/api/v1/evidence/sources",
        headers=headers,
        json=_source_body(),
    )
    assert created.status_code == status.HTTP_201_CREATED, created.text
    record = created.json()
    assert record["source_id"] == "synthetic.source"
    assert record["version"] == "1.0"
    assert record["rights_state"] == "unreviewed"
    assert record["review_state"] == "draft"
    assert record["document_sha256"] is None
    assert len(record["manifest_sha256"]) == 64
    assert record["created_by"] == "test-user-001"

    listed = client.get("/api/v1/evidence/sources", headers=headers)
    assert listed.status_code == status.HTTP_200_OK, listed.text
    assert len(listed.json()["items"]) == 1
    assert listed.json()["items"][0]["id"] == record["id"]

    db = admin_session()
    try:
        event = (
            db.query(AuditEvent)
            .filter(
                AuditEvent.tenant_id == tenant_id,
                AuditEvent.resource_type == "evidence_source_version",
                AuditEvent.resource_id == record["id"],
            )
            .one()
        )
        assert event.action == "evidence.source_version.created"
        assert event.outcome == "success"
    finally:
        db.close()


def test_clinician_role_cannot_manage_evidence_registry(client, tenant_id):
    app.dependency_overrides[get_current_principal] = lambda: principal_for(
        tenant_id, {"clinician"}, acr="2"
    )
    response = client.get(
        "/api/v1/evidence/sources",
        headers={"X-Tenant-ID": tenant_id},
    )
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_site_level_reviewer_cannot_manage_tenant_evidence_registry(client, tenant_id):
    db = admin_session()
    site_id = str(uuid4())
    try:
        from app.db.models import Site

        db.add(Site(id=site_id, tenant_id=tenant_id, name="Synthetic site", status="active"))
        db.commit()
    finally:
        db.close()

    _add_manager_membership(tenant_id, site_id=site_id)
    app.dependency_overrides[get_current_principal] = lambda: _manager(
        tenant_id, site_ids={site_id}
    )
    response = client.get(
        "/api/v1/evidence/sources",
        headers={"X-Tenant-ID": tenant_id, "X-Site-ID": site_id},
    )
    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_registry_rejects_client_claims_of_rights_clearance_or_approval(client, tenant_id):
    _add_manager_membership(tenant_id)
    app.dependency_overrides[get_current_principal] = lambda: _manager(tenant_id)
    headers = {"X-Tenant-ID": tenant_id}

    rights_claim = _source_body("synthetic.rights-claim")
    rights_claim["rights_state"] = "cleared"
    approval_claim = _source_body("synthetic.approval-claim")
    approval_claim["review_state"] = "approved"
    approval_claim["reviewed_by"] = "unverified"
    approval_claim["review_reference"] = "self-asserted"

    for body in (rights_claim, approval_claim):
        response = client.post("/api/v1/evidence/sources", headers=headers, json=body)
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    db = admin_session()
    try:
        assert (
            db.query(EvidenceSourceVersion)
            .filter(EvidenceSourceVersion.tenant_id == tenant_id)
            .count()
            == 0
        )
    finally:
        db.close()


def test_registry_rejects_document_content_or_hash_in_draft_request(client, tenant_id):
    _add_manager_membership(tenant_id)
    app.dependency_overrides[get_current_principal] = lambda: _manager(tenant_id)
    body = _source_body()
    body["document_sha256"] = "a" * 64
    body["source_text"] = "Synthetic content must be ingested through a separate workflow."

    response = client.post(
        "/api/v1/evidence/sources",
        headers={"X-Tenant-ID": tenant_id},
        json=body,
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    db = admin_session()
    try:
        assert (
            db.query(EvidenceSourceVersion)
            .filter(EvidenceSourceVersion.tenant_id == tenant_id)
            .count()
            == 0
        )
    finally:
        db.close()


def test_duplicate_source_version_returns_conflict_and_is_audited(client, tenant_id):
    _add_manager_membership(tenant_id)
    app.dependency_overrides[get_current_principal] = lambda: _manager(tenant_id)
    headers = {"X-Tenant-ID": tenant_id}
    first = client.post(
        "/api/v1/evidence/sources",
        headers=headers,
        json=_source_body(),
    )
    second = client.post(
        "/api/v1/evidence/sources",
        headers=headers,
        json=_source_body(),
    )

    assert first.status_code == status.HTTP_201_CREATED
    assert second.status_code == status.HTTP_409_CONFLICT

    db = admin_session()
    try:
        conflict = (
            db.query(AuditEvent)
            .filter(
                AuditEvent.tenant_id == tenant_id,
                AuditEvent.action == "evidence.source_version.create_conflict",
            )
            .one()
        )
        assert conflict.outcome == "denied"
        assert (
            db.query(EvidenceSourceVersion)
            .filter(EvidenceSourceVersion.tenant_id == tenant_id)
            .count()
            == 1
        )
    finally:
        db.close()


def test_evidence_registry_lists_only_current_tenant_rows(client, tenant_id, other_tenant_id):
    _add_manager_membership(tenant_id)
    db = admin_session()
    try:
        for current_tenant, suffix in ((tenant_id, "a"), (other_tenant_id, "b")):
            db.add(
                EvidenceSourceVersion(
                    id=str(uuid4()),
                    tenant_id=current_tenant,
                    source_id=f"synthetic.tenant-{suffix}",
                    version="1.0",
                    publisher="Synthetic",
                    title="Synthetic tenant fixture",
                    jurisdiction="ZZ",
                    language="en",
                    publication_date=date(2026, 11, 29),
                    effective_from=None,
                    effective_to=None,
                    review_due_date=date(2027, 1, 31),
                    licence="Fixture only",
                    source_locator="fixture://tenant",
                    rights_state="unreviewed",
                    review_state="draft",
                    document_sha256=None,
                    manifest_sha256=suffix * 64,
                    manifest_json={"synthetic": True},
                    created_by="synthetic-test-actor",
                )
            )
        db.commit()
    finally:
        db.close()

    app.dependency_overrides[get_current_principal] = lambda: _manager(tenant_id)
    response = client.get(
        "/api/v1/evidence/sources",
        headers={"X-Tenant-ID": tenant_id},
    )
    assert response.status_code == status.HTTP_200_OK, response.text
    items = response.json()["items"]
    assert len(items) == 1
    assert items[0]["source_id"] == "synthetic.tenant-a"
