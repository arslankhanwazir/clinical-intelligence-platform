"""Read-only decision lineage: record, clinician review and finalisation, with an explicit not_linked patient link."""

from test_draft_review import _as, _clear, _insert_draft_run, _post_review


def _lineage(client, tenant_id, run_id):
    return client.get(f"/api/v1/ai/drafts/{run_id}/lineage", headers={"X-Tenant-ID": tenant_id})


def test_lineage_before_review_shows_no_review_and_not_linked(client, tenant_id):
    run_id = _insert_draft_run(tenant_id)
    _as(tenant_id)
    try:
        response = _lineage(client, tenant_id, run_id)
        assert response.status_code == 200
        body = response.json()
        assert body["run"]["id"] == run_id
        assert body["review"] is None
        assert body["finalisation"] is None
        assert body["patient_link"]["status"] == "not_linked"
    finally:
        _clear()


def test_lineage_after_review_shows_the_recorded_decision(client, tenant_id):
    run_id = _insert_draft_run(tenant_id)
    _as(tenant_id)
    try:
        review = _post_review(
            client,
            tenant_id,
            run_id,
            {"decision": "accepted", "rationale": "Reviewed synthetic draft."},
        )
        assert review.status_code in (200, 201)
        body = _lineage(client, tenant_id, run_id).json()
        assert body["review"]["decision"] == "accepted"
        assert body["review"]["run_id"] == run_id
        assert body["finalisation"] is None
    finally:
        _clear()


def test_lineage_unknown_run_returns_404(client, tenant_id):
    _as(tenant_id)
    try:
        response = _lineage(client, tenant_id, "00000000-0000-4000-8000-000000000000")
        assert response.status_code == 404
    finally:
        _clear()


OTHER_TENANT = "22222222-2222-4222-8222-222222222222"


def test_lineage_is_refused_for_a_tenant_the_user_does_not_belong_to(client, tenant_id):
    run_id = _insert_draft_run(tenant_id)
    _as(tenant_id)
    try:
        response = _lineage(client, OTHER_TENANT, run_id)
        assert response.status_code == 403
        assert "run" not in response.json()
    finally:
        _clear()


def test_lineage_exposes_evidence_references_and_integrity_checks(client, tenant_id):
    run_id = _insert_draft_run(tenant_id)
    _as(tenant_id)
    try:
        body = _lineage(client, tenant_id, run_id).json()
        assert isinstance(body["run"]["evidence_references"], list)
        assert len(body["run"]["evidence_references"]) == body["run"]["evidence_reference_count"]
        assert body["integrity"]["status"] == "internally_consistent"
        assert all(body["integrity"]["checks"].values())
        assert "cannot be recomputed" in body["integrity"]["limitation"]
    finally:
        _clear()


def test_lineage_flags_a_malformed_stored_hash(tenant_id):
    """The database refuses to modify stored decisions (append-only). This checks the integrity logic on an
    in-memory copy with a malformed hash, which is what a tampered record would look like."""
    from app.ai_gateway.models import DecisionRun
    from app.api.routes.ai import _lineage_integrity
    from tests.conftest import admin_session

    run_id = _insert_draft_run(tenant_id)
    db = admin_session()
    try:
        row = db.get(DecisionRun, run_id)
        assert row is not None
        row.draft_sha256 = "not-a-real-hash"
        result = _lineage_integrity(row)
        assert result.status == "inconsistent"
        assert result.checks["draft_sha256_well_formed"] is False
    finally:
        db.rollback()
        db.close()


def test_lineage_recomputes_the_draft_hash_from_the_stored_body(tenant_id):
    from app.ai_gateway.decision_run import draft_body_sha256
    from app.ai_gateway.models import DecisionRun
    from app.api.routes.ai import _lineage_integrity
    from tests.conftest import admin_session

    body = {
        "status": "draft",
        "claims": [{"text": "Synthetic claim."}],
        "case_id": "SYNTH-CASE-001",
    }
    run_id = _insert_draft_run(tenant_id)
    db = admin_session()
    try:
        row = db.get(DecisionRun, run_id)
        row.draft_body = body
        row.draft_sha256 = draft_body_sha256(body)
        result = _lineage_integrity(row)
        assert result.status == "verified"
        assert result.checks["draft_sha256_recomputes_from_body"] is True
    finally:
        db.rollback()
        db.close()


def test_lineage_detects_a_changed_stored_body(tenant_id):
    from app.ai_gateway.decision_run import draft_body_sha256
    from app.ai_gateway.models import DecisionRun
    from app.api.routes.ai import _lineage_integrity
    from tests.conftest import admin_session

    original = {"status": "draft", "claims": [{"text": "Synthetic claim."}]}
    run_id = _insert_draft_run(tenant_id)
    db = admin_session()
    try:
        row = db.get(DecisionRun, run_id)
        row.draft_sha256 = draft_body_sha256(original)
        row.draft_body = {"status": "draft", "claims": [{"text": "Altered claim."}]}
        result = _lineage_integrity(row)
        assert result.status == "inconsistent"
        assert result.checks["draft_sha256_recomputes_from_body"] is False
    finally:
        db.rollback()
        db.close()


def test_lineage_is_refused_for_a_user_without_the_clinician_role(client, tenant_id):
    run_id = _insert_draft_run(tenant_id)
    _as(tenant_id, roles={"viewer"})
    try:
        response = _lineage(client, tenant_id, run_id)
        assert response.status_code == 403
        assert "run" not in response.json()
    finally:
        _clear()


def test_lineage_returns_the_stored_draft_body(client, tenant_id):
    from app.ai_gateway.decision_run import draft_body_sha256

    body = {"status": "draft", "claims": [{"text": "Synthetic stored claim."}]}
    run_id = _insert_draft_run(tenant_id, draft_body=body, draft_sha256=draft_body_sha256(body))
    _as(tenant_id)
    try:
        data = _lineage(client, tenant_id, run_id).json()
        assert data["run"]["draft_body_stored"] is True
        assert data["run"]["draft_body"] == body
        assert data["integrity"]["status"] == "verified"
    finally:
        _clear()


def test_lineage_is_denied_after_the_clinician_role_is_revoked_following_review(client, tenant_id):
    run_id = _insert_draft_run(tenant_id)
    _as(tenant_id)
    try:
        review = _post_review(
            client,
            tenant_id,
            run_id,
            {"decision": "accepted", "rationale": "Reviewed synthetic draft."},
        )
        assert review.status_code in (200, 201)
        assert _lineage(client, tenant_id, run_id).status_code == 200
    finally:
        _clear()
    _as(tenant_id, roles={"viewer"})
    try:
        response = _lineage(client, tenant_id, run_id)
        assert response.status_code == 403
        assert "run" not in response.json()
    finally:
        _clear()


def _set_clinician_membership_status(tenant_id: str, status: str) -> None:
    from app.db.models import UserMembership
    from tests.conftest import admin_session

    db = admin_session()
    try:
        membership = (
            db.query(UserMembership)
            .filter_by(tenant_id=tenant_id, subject="test-user-001", role="clinician")
            .one()
        )
        membership.status = status
        db.commit()
    finally:
        db.close()


def test_lineage_denied_after_database_membership_is_suspended(client, tenant_id):
    run_id = _insert_draft_run(tenant_id)
    _as(tenant_id)
    try:
        assert _lineage(client, tenant_id, run_id).status_code == 200
        _set_clinician_membership_status(tenant_id, "suspended")
        response = _lineage(client, tenant_id, run_id)
        assert response.status_code == 403
        assert "run" not in response.json()
    finally:
        _set_clinician_membership_status(tenant_id, "active")
        _clear()
