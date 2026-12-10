from datetime import date, timedelta
from hashlib import sha256
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.core.identity import Principal
from app.core.security import get_current_principal
from app.db.models import UserMembership
from app.evidence.models import EvidenceDocumentBlob, EvidenceSection
from app.main import app
from conftest import admin_session


def _make_pdf(text: str) -> bytes:
    escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = f"BT /F1 12 Tf 20 220 Td ({escaped}) Tj ET".encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 300] "
            b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>"
        ),
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    payload = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for object_id, body in enumerate(objects, start=1):
        offsets.append(len(payload))
        payload.extend(f"{object_id} 0 obj\n".encode())
        payload.extend(body + b"\nendobj\n")
    xref_offset = len(payload)
    payload.extend(f"xref\n0 {len(offsets)}\n".encode())
    payload.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        payload.extend(f"{offset:010d} 00000 n \n".encode())
    payload.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode()
    )
    return bytes(payload)


def _set_actor(tenant_id: str, subject: str, role: str) -> None:
    db = admin_session()
    try:
        existing = (
            db.query(UserMembership)
            .filter_by(
                tenant_id=tenant_id,
                site_id=None,
                subject=subject,
                role=role,
                status="active",
            )
            .first()
        )
        if existing is None:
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
    principal = Principal(
        subject=subject,
        roles=frozenset({role}),
        tenant_ids=frozenset({tenant_id}),
        site_ids=frozenset(),
        acr="2",
    )
    app.dependency_overrides[get_current_principal] = lambda: principal


def _source_body(source_id: str, *, effective_to: date | None = None) -> dict:
    today = date.today()
    return {
        "source_id": source_id,
        "version": "1.0",
        "publisher": "Project-authored synthetic test",
        "title": "Synthetic evidence retrieval policy",
        "jurisdiction": "ZZ",
        "language": "en",
        "publication_date": today.isoformat(),
        "effective_from": (
            effective_to - timedelta(days=30) if effective_to else today
        ).isoformat(),
        "effective_to": effective_to.isoformat() if effective_to else None,
        "review_due_date": (today + timedelta(days=90)).isoformat(),
        "licence": "Synthetic fixture only; not a third-party licence",
        "source_locator": f"fixture://{source_id}",
    }


def _create_source(
    client, tenant_id: str, source_id: str, *, effective_to: date | None = None
) -> str:
    _set_actor(tenant_id, f"author-{source_id}", "tenant_admin")
    response = client.post(
        "/api/v1/evidence/sources",
        headers={"X-Tenant-ID": tenant_id},
        json=_source_body(source_id, effective_to=effective_to),
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _rights_clear(client, tenant_id: str, source_version_id: str, subject: str) -> None:
    _set_actor(tenant_id, subject, "source_rights_reviewer")
    response = client.post(
        f"/api/v1/evidence/sources/{source_version_id}/rights-review",
        headers={"X-Tenant-ID": tenant_id},
        json={
            "decision": "cleared",
            "evidence_reference": "SYNTHETIC-TEST-ONLY-NOT-A-LICENCE",
            "approval_sha256": "a" * 64,
        },
    )
    assert response.status_code == 201, response.text


def _upload_and_submit(
    client,
    tenant_id: str,
    source_version_id: str,
    tmp_path,
    monkeypatch,
    *,
    pdf_text: str = "NORTHSTAR synthetic evidence retrieval policy page one",
) -> bytes:
    settings = SimpleNamespace(
        evidence_storage_dir=tmp_path,
        evidence_max_upload_bytes=2_000_000,
        evidence_max_pages=20,
        evidence_max_chunk_chars=1200,
    )
    monkeypatch.setattr("app.api.routes.evidence.get_settings", lambda: settings)
    pdf_bytes = _make_pdf(pdf_text)
    _set_actor(tenant_id, "uploader-admin", "tenant_admin")
    uploaded = client.post(
        f"/api/v1/evidence/sources/{source_version_id}/document",
        headers={"X-Tenant-ID": tenant_id, "Content-Type": "application/pdf"},
        content=pdf_bytes,
    )
    assert uploaded.status_code == 201, uploaded.text
    assert uploaded.json()["state"] == "staged_not_searchable_until_clinical_review"

    _set_actor(tenant_id, "clinical-submitter", "clinical_safety_reviewer")
    submitted = client.post(
        f"/api/v1/evidence/sources/{source_version_id}/submit-review",
        headers={"X-Tenant-ID": tenant_id},
    )
    assert submitted.status_code == 201, submitted.text
    return pdf_bytes


def _approve(client, tenant_id: str, source_version_id: str) -> None:
    _set_actor(tenant_id, "independent-clinical-reviewer", "clinical_safety_reviewer")
    reviewed = client.post(
        f"/api/v1/evidence/sources/{source_version_id}/review",
        headers={"X-Tenant-ID": tenant_id},
        json={
            "decision": "approved",
            "evidence_reference": "SYNTHETIC-REVIEW-TEST-ONLY",
            "approval_sha256": "b" * 64,
        },
    )
    assert reviewed.status_code == 201, reviewed.text


def test_pdf_is_staged_persisted_and_searchable_only_after_independent_review(
    client, tenant_id, tmp_path, monkeypatch
):
    source_id = _create_source(client, tenant_id, "synthetic.m7.lifecycle")
    _rights_clear(client, tenant_id, source_id, "rights-reviewer")
    pdf_bytes = _upload_and_submit(client, tenant_id, source_id, tmp_path, monkeypatch)

    # The document and chunks persist, but a draft/in-review source is not retrievable.
    db = admin_session()
    try:
        blob = db.query(EvidenceDocumentBlob).filter_by(source_version_id=source_id).one()
        sections = db.query(EvidenceSection).filter_by(source_version_id=source_id).all()
        assert blob.content_sha256 == sha256(pdf_bytes).hexdigest()
        assert len(sections) == 1
        assert sections[0].page_number == 1
    finally:
        db.close()

    _set_actor(tenant_id, "test-user-001", "clinician")
    before = client.get(
        "/api/v1/evidence/search",
        headers={"X-Tenant-ID": tenant_id},
        params={"q": "synthetic evidence policy", "jurisdiction": "ZZ"},
    )
    assert before.status_code == 200
    assert before.json()["status"] == "not_found"

    # Tenant-level reviewers/admins can inspect a rights-cleared draft for review.
    _set_actor(tenant_id, "tenant-admin-reviewer", "tenant_admin")
    manager_draft_download = client.get(
        f"/api/v1/evidence/sources/{source_id}/document",
        headers={"X-Tenant-ID": tenant_id},
    )
    assert manager_draft_download.status_code == 200
    assert manager_draft_download.content == pdf_bytes

    # Clinicians may open only approved, rights-cleared originals.
    _set_actor(tenant_id, "test-user-001", "clinician")
    draft_download = client.get(
        f"/api/v1/evidence/sources/{source_id}/document",
        headers={"X-Tenant-ID": tenant_id},
    )
    assert draft_download.status_code == 404

    # The person who submitted the source for review cannot be its approver.
    _set_actor(tenant_id, "clinical-submitter", "clinical_safety_reviewer")
    self_review = client.post(
        f"/api/v1/evidence/sources/{source_id}/review",
        headers={"X-Tenant-ID": tenant_id},
        json={
            "decision": "approved",
            "evidence_reference": "NOT-ALLOWED",
            "approval_sha256": "c" * 64,
        },
    )
    assert self_review.status_code == 403

    _approve(client, tenant_id, source_id)
    _set_actor(tenant_id, "test-user-001", "clinician")
    found = client.get(
        "/api/v1/evidence/search",
        headers={"X-Tenant-ID": tenant_id},
        params={"q": "synthetic evidence policy", "jurisdiction": "ZZ"},
    )
    assert found.status_code == 200, found.text
    body = found.json()
    assert body["status"] == "available"
    citation = body["citations"][0]
    assert citation["source_id"] == "synthetic.m7.lifecycle"
    assert citation["version"] == "1.0"
    assert citation["page_number"] == 1
    assert citation["section_locator"] == "p1#pdf-page"
    assert citation["document_sha256"] == sha256(pdf_bytes).hexdigest()
    assert len(citation["chunk_sha256"]) == 64

    clinician_download = client.get(
        f"/api/v1/evidence/sources/{source_id}/document",
        headers={"X-Tenant-ID": tenant_id},
    )
    assert clinician_download.status_code == 200
    assert clinician_download.content == pdf_bytes

    _set_actor(tenant_id, "uploader-admin", "tenant_admin")
    downloaded = client.get(
        f"/api/v1/evidence/sources/{source_id}/document",
        headers={"X-Tenant-ID": tenant_id},
    )
    assert downloaded.status_code == 200
    assert downloaded.content == pdf_bytes

    history = client.get(
        f"/api/v1/evidence/sources/{source_id}/history",
        headers={"X-Tenant-ID": tenant_id},
    )
    assert history.status_code == 200
    assert history.json()["integrity_valid"] is True
    assert [event["state"] for event in history.json()["events"]] == [
        "rights_cleared",
        "in_review",
        "approved",
    ]


def test_search_fails_closed_when_approval_history_hash_chain_is_invalid(
    client, tenant_id, tmp_path, monkeypatch
):
    from types import SimpleNamespace

    from app.api.routes import evidence as evidence_route

    source_id = _create_source(client, tenant_id, "synthetic.m7.tampered-history")
    _rights_clear(client, tenant_id, source_id, "rights-reviewer-tampered")
    _upload_and_submit(client, tenant_id, source_id, tmp_path, monkeypatch)
    _approve(client, tenant_id, source_id)

    original_list_events = evidence_route.list_source_workflow_events

    def corrupted_events(db, *, tenant_id: str, source_version_id: str):
        events = original_list_events(db, tenant_id=tenant_id, source_version_id=source_version_id)
        copies = [
            SimpleNamespace(
                **{column.name: getattr(event, column.name) for column in event.__table__.columns}
            )
            for event in events
        ]
        copies[-1].event_sha256 = "f" * 64
        return copies

    monkeypatch.setattr(evidence_route, "list_source_workflow_events", corrupted_events)
    _set_actor(tenant_id, "integrity-check-clinician", "clinician")
    response = client.get(
        "/api/v1/evidence/search",
        headers={"X-Tenant-ID": tenant_id},
        params={"q": "synthetic evidence retrieval policy", "jurisdiction": "ZZ"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "not_found"
    assert response.json()["citations"] == []
    assert "source_workflow_history_integrity_failed" in response.json()["reason_codes"]


def test_retrieval_requires_all_query_terms_and_returns_exact_citations(
    client, tenant_id, tmp_path, monkeypatch
):
    alpha_id = _create_source(client, tenant_id, "synthetic.m7.alpha")
    _rights_clear(client, tenant_id, alpha_id, "rights-reviewer-alpha")
    alpha_pdf = _upload_and_submit(
        client,
        tenant_id,
        alpha_id,
        tmp_path,
        monkeypatch,
        pdf_text="Synthetic policy alpha beta is supported by this exact source page.",
    )
    _approve(client, tenant_id, alpha_id)

    gamma_id = _create_source(client, tenant_id, "synthetic.m7.gamma")
    _rights_clear(client, tenant_id, gamma_id, "rights-reviewer-gamma")
    _upload_and_submit(
        client,
        tenant_id,
        gamma_id,
        tmp_path,
        monkeypatch,
        pdf_text="Synthetic policy alpha gamma is a different source page.",
    )
    _approve(client, tenant_id, gamma_id)

    _set_actor(tenant_id, "retrieval-quality-clinician", "clinician")
    exact = client.get(
        "/api/v1/evidence/search",
        headers={"X-Tenant-ID": tenant_id},
        params={"q": "alpha beta", "jurisdiction": "ZZ"},
    )
    assert exact.status_code == 200, exact.text
    exact_body = exact.json()
    assert exact_body["status"] == "available"
    assert len(exact_body["citations"]) == 1
    citation = exact_body["citations"][0]
    assert citation["source_id"] == "synthetic.m7.alpha"
    assert citation["source_version_id"] == alpha_id
    assert citation["snippet"] == (
        "Synthetic policy alpha beta is supported by this exact source page."
    )
    assert citation["document_sha256"] == sha256(alpha_pdf).hexdigest()

    unsupported = client.get(
        "/api/v1/evidence/search",
        headers={"X-Tenant-ID": tenant_id},
        params={"q": "alpha delta", "jurisdiction": "ZZ"},
    )
    assert unsupported.status_code == 200, unsupported.text
    assert unsupported.json()["status"] == "not_found"
    assert unsupported.json()["citations"] == []


def test_upload_requires_rights_clearance_and_pdf_content_type(
    client, tenant_id, tmp_path, monkeypatch
):
    source_id = _create_source(client, tenant_id, "synthetic.m7.upload-gates")
    settings = SimpleNamespace(
        evidence_storage_dir=tmp_path,
        evidence_max_upload_bytes=2_000_000,
        evidence_max_pages=20,
        evidence_max_chunk_chars=1200,
    )
    monkeypatch.setattr("app.api.routes.evidence.get_settings", lambda: settings)
    _set_actor(tenant_id, "uploader-admin", "tenant_admin")
    blocked = client.post(
        f"/api/v1/evidence/sources/{source_id}/document",
        headers={"X-Tenant-ID": tenant_id, "Content-Type": "application/pdf"},
        content=_make_pdf("Synthetic text"),
    )
    assert blocked.status_code == 409

    _rights_clear(client, tenant_id, source_id, "rights-reviewer")
    _set_actor(tenant_id, "uploader-admin", "tenant_admin")
    wrong_type = client.post(
        f"/api/v1/evidence/sources/{source_id}/document",
        headers={"X-Tenant-ID": tenant_id, "Content-Type": "text/plain"},
        content=_make_pdf("Synthetic text"),
    )
    assert wrong_type.status_code == 415


def test_withdrawn_expired_and_wrong_jurisdiction_sources_are_not_retrieved(
    client, tenant_id, tmp_path, monkeypatch
):
    source_id = _create_source(client, tenant_id, "synthetic.m7.withdrawn")
    _rights_clear(client, tenant_id, source_id, "rights-reviewer")
    _upload_and_submit(client, tenant_id, source_id, tmp_path, monkeypatch)
    _approve(client, tenant_id, source_id)

    _set_actor(tenant_id, "independent-clinical-reviewer", "clinical_safety_reviewer")
    withdrawn = client.post(
        f"/api/v1/evidence/sources/{source_id}/withdraw",
        headers={"X-Tenant-ID": tenant_id},
        json={
            "evidence_reference": "SYNTHETIC-WITHDRAWAL-TEST",
            "approval_sha256": "d" * 64,
        },
    )
    assert withdrawn.status_code == 201, withdrawn.text

    _set_actor(tenant_id, "test-user-001", "clinician")
    result = client.get(
        "/api/v1/evidence/search",
        headers={"X-Tenant-ID": tenant_id},
        params={"q": "synthetic evidence policy", "jurisdiction": "ZZ"},
    )
    assert result.status_code == 200
    assert result.json()["status"] == "not_found"

    # A source that is approved but beyond its effective end date is equally unavailable.
    expired_to = date.today() - timedelta(days=1)
    expired_id = _create_source(client, tenant_id, "synthetic.m7.expired", effective_to=expired_to)
    _rights_clear(client, tenant_id, expired_id, "rights-reviewer-expired")
    _upload_and_submit(client, tenant_id, expired_id, tmp_path, monkeypatch)
    _approve(client, tenant_id, expired_id)

    _set_actor(tenant_id, "test-user-001", "clinician")
    expired_result = client.get(
        "/api/v1/evidence/search",
        headers={"X-Tenant-ID": tenant_id},
        params={"q": "synthetic evidence policy", "jurisdiction": "ZZ"},
    )
    assert expired_result.status_code == 200
    assert expired_result.json()["status"] == "not_found"

    wrong_jurisdiction = client.get(
        "/api/v1/evidence/search",
        headers={"X-Tenant-ID": tenant_id},
        params={"q": "synthetic evidence policy", "jurisdiction": "US"},
    )
    assert wrong_jurisdiction.status_code == 200
    assert wrong_jurisdiction.json()["status"] == "not_found"


@pytest.mark.parametrize(
    "tamper",
    ["historical_event", "previous_event_hash", "latest_approval_event"],
)
def test_pdf_download_fails_closed_on_corrupted_approval_history(
    client, tenant_id, tmp_path, monkeypatch, tamper
):
    from types import SimpleNamespace

    from app.api.routes import evidence as evidence_route

    source_id = _create_source(client, tenant_id, f"synthetic.m7.download-{tamper}")
    _rights_clear(client, tenant_id, source_id, f"rights-reviewer-{tamper}")
    pdf_bytes = _upload_and_submit(client, tenant_id, source_id, tmp_path, monkeypatch)
    _approve(client, tenant_id, source_id)

    original_list_events = evidence_route.list_source_workflow_events

    def corrupted_events(db, *, tenant_id: str, source_version_id: str):
        events = original_list_events(db, tenant_id=tenant_id, source_version_id=source_version_id)
        copies = [
            SimpleNamespace(
                **{column.name: getattr(event, column.name) for column in event.__table__.columns}
            )
            for event in events
        ]
        if tamper == "historical_event":
            copies[0].event_sha256 = "f" * 64
        elif tamper == "previous_event_hash":
            copies[1].previous_event_sha256 = "e" * 64
        else:
            copies[-1].state = "withdrawn"
        return copies

    monkeypatch.setattr(evidence_route, "list_source_workflow_events", corrupted_events)
    _set_actor(tenant_id, f"download-clinician-{tamper}", "clinician")
    response = client.get(
        f"/api/v1/evidence/sources/{source_id}/document",
        headers={"X-Tenant-ID": tenant_id},
    )
    assert response.status_code == 503
    assert response.content != pdf_bytes
    assert b"%PDF-" not in response.content


def test_pdf_download_denies_rights_uncleared_source(client, tenant_id):
    source_id = _create_source(client, tenant_id, "synthetic.m7.download-rights-uncleared")
    _set_actor(tenant_id, "rights-uncleared-reviewer", "tenant_admin")
    response = client.get(
        f"/api/v1/evidence/sources/{source_id}/document",
        headers={"X-Tenant-ID": tenant_id},
    )
    assert response.status_code == 404
    assert b"%PDF-" not in response.content


def test_pdf_download_denies_cross_tenant_access(
    client, tenant_id, other_tenant_id, tmp_path, monkeypatch
):
    source_id = _create_source(client, tenant_id, "synthetic.m7.download-cross-tenant")
    _rights_clear(client, tenant_id, source_id, "cross-tenant-rights-reviewer")
    pdf_bytes = _upload_and_submit(client, tenant_id, source_id, tmp_path, monkeypatch)
    _approve(client, tenant_id, source_id)

    _set_actor(other_tenant_id, "other-tenant-clinician", "clinician")
    response = client.get(
        f"/api/v1/evidence/sources/{source_id}/document",
        headers={"X-Tenant-ID": other_tenant_id},
    )
    assert response.status_code == 404
    assert response.content != pdf_bytes
    assert b"%PDF-" not in response.content


def test_approved_clinician_download_returns_original_pdf_bytes(
    client, tenant_id, tmp_path, monkeypatch
):
    source_id = _create_source(client, tenant_id, "synthetic.m7.download-approved-clinician")
    _rights_clear(client, tenant_id, source_id, "download-clinician-rights-reviewer")
    pdf_bytes = _upload_and_submit(client, tenant_id, source_id, tmp_path, monkeypatch)
    _approve(client, tenant_id, source_id)

    _set_actor(tenant_id, "approved-original-clinician", "clinician")
    response = client.get(
        f"/api/v1/evidence/sources/{source_id}/document",
        headers={"X-Tenant-ID": tenant_id},
    )

    assert response.status_code == 200, response.text
    assert response.content == pdf_bytes
    assert response.headers["content-type"] == "application/pdf"
    assert f"evidence-{source_id}.pdf" in response.headers["content-disposition"]


def test_authorised_admin_can_download_rights_cleared_staged_pdf_for_review(
    client, tenant_id, tmp_path, monkeypatch
):
    source_id = _create_source(client, tenant_id, "synthetic.m7.download-staged-review")
    _rights_clear(client, tenant_id, source_id, "staged-download-rights-reviewer")
    pdf_bytes = _upload_and_submit(client, tenant_id, source_id, tmp_path, monkeypatch)

    _set_actor(tenant_id, "staged-review-admin", "tenant_admin")
    response = client.get(
        f"/api/v1/evidence/sources/{source_id}/document",
        headers={"X-Tenant-ID": tenant_id},
    )

    assert response.status_code == 200, response.text
    assert response.content == pdf_bytes
    assert response.headers["content-type"] == "application/pdf"


def test_independent_second_reviewer_can_approve_after_different_submitter(
    client, tenant_id, tmp_path, monkeypatch
):
    source_key = "synthetic.m7.e5-second-reviewer"
    author_sub = f"author-{source_key}"
    rights_sub = "e5-rights-reviewer"
    submitter_sub = "e5-submitter"
    second_reviewer_sub = "e5-second-reviewer"

    source_id = _create_source(client, tenant_id, source_key)
    _rights_clear(client, tenant_id, source_id, rights_sub)

    settings = SimpleNamespace(
        evidence_storage_dir=tmp_path,
        evidence_max_upload_bytes=2_000_000,
        evidence_max_pages=20,
        evidence_max_chunk_chars=1200,
    )
    monkeypatch.setattr("app.api.routes.evidence.get_settings", lambda: settings)
    pdf_bytes = _make_pdf("NORTHSTAR E5 second reviewer separation test")

    _set_actor(tenant_id, submitter_sub, "clinical_safety_reviewer")
    uploaded = client.post(
        f"/api/v1/evidence/sources/{source_id}/document",
        headers={"X-Tenant-ID": tenant_id, "Content-Type": "application/pdf"},
        content=pdf_bytes,
    )
    assert uploaded.status_code == 201, uploaded.text

    submitted = client.post(
        f"/api/v1/evidence/sources/{source_id}/submit-review",
        headers={"X-Tenant-ID": tenant_id},
    )
    assert submitted.status_code == 201, submitted.text

    for blocked_subject in (author_sub, rights_sub, submitter_sub):
        _set_actor(tenant_id, blocked_subject, "clinical_safety_reviewer")
        denied = client.post(
            f"/api/v1/evidence/sources/{source_id}/review",
            headers={"X-Tenant-ID": tenant_id},
            json={
                "decision": "approved",
                "evidence_reference": "E5-DENIED-SELF-APPROVAL",
                "approval_sha256": "a" * 64,
            },
        )
        assert denied.status_code == 403

    _set_actor(tenant_id, second_reviewer_sub, "clinical_safety_reviewer")
    approved = client.post(
        f"/api/v1/evidence/sources/{source_id}/review",
        headers={"X-Tenant-ID": tenant_id},
        json={
            "decision": "approved",
            "evidence_reference": "E5-SECOND-REVIEWER-APPROVED",
            "approval_sha256": "b" * 64,
        },
    )
    assert approved.status_code == 201, approved.text
    assert approved.json()["state"] == "approved"
    assert approved.json()["actor_sub"] == second_reviewer_sub

    _set_actor(tenant_id, "e5-search-clinician", "clinician")
    search = client.get(
        "/api/v1/evidence/search",
        headers={"X-Tenant-ID": tenant_id},
        params={"q": "second reviewer separation", "jurisdiction": "ZZ"},
    )
    assert search.status_code == 200, search.text
    assert search.json()["status"] == "available"
