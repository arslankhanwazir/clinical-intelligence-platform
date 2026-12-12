"""M12 item 20: persisted clinician review of AI draft decision runs."""

from uuid import uuid4

import pytest
from sqlalchemy import select, text

from app.ai_gateway.models import DecisionRun
from app.ai_gateway.review import DraftReview, finalisation_blocker
from app.core.config import Settings, get_settings
from app.core.security import get_current_principal
from app.db.models import AuditEvent
from app.main import app
from app.evidence.models import utc_now
from conftest import admin_session, principal_for, tenant_scoped_session

HASH_A = "a" * 64
HASH_B = "b" * 64


def _insert_draft_run(tenant_id: str, draft_body=None, draft_sha256: str = HASH_B) -> str:
    run_id = str(uuid4())
    db = admin_session()
    try:
        db.add(
            DecisionRun(
                id=run_id,
                tenant_id=tenant_id,
                case_id="SYNTH-CASE-REVIEW",
                actor_sub="fixture",
                request_id="fixture-request",
                outcome="draft",
                patient_context_snapshot_sha256=HASH_A,
                rule_results_status="pass",
                evidence_refs=[],
                model="synthetic-test:1b",
                prompt_version="northstar-synthetic-draft-v1.1.0",
                verifier_version="northstar-verifier-v1.1.0",
                verification_status="passed",
                verification_reasons=[],
                reason_codes=[],
                draft_sha256=draft_sha256,
                draft_body=draft_body,
                created_at=utc_now(),
            )
        )
        db.commit()
    finally:
        db.close()
    return run_id


def _as(tenant_id: str, roles=None):
    app.dependency_overrides[get_current_principal] = lambda: principal_for(tenant_id, roles=roles)


def _clear():
    app.dependency_overrides.pop(get_current_principal, None)


def _post_review(client, tenant_id, run_id, body):
    return client.post(
        f"/api/v1/ai/drafts/{run_id}/reviews",
        headers={"X-Tenant-ID": tenant_id},
        json=body,
    )


def test_clinician_accepts_a_draft_once_and_the_decision_is_audited(client, tenant_id):
    run_id = _insert_draft_run(tenant_id)
    _as(tenant_id)
    try:
        created = _post_review(
            client, tenant_id, run_id, {"decision": "accepted", "rationale": "Matches the source."}
        )
        assert created.status_code == 201, created.text
        body = created.json()
        assert body["decision"] == "accepted"
        assert body["reviewed_draft_sha256"] == HASH_B
        assert body["edited_text_sha256"] is None
        assert body["reviewer_sub"] == "test-user-001"

        read = client.get(f"/api/v1/ai/drafts/{run_id}/review", headers={"X-Tenant-ID": tenant_id})
        assert read.status_code == 200 and read.json()["id"] == body["id"]

        again = _post_review(
            client, tenant_id, run_id, {"decision": "rejected", "rationale": "Second opinion."}
        )
        assert again.status_code == 409
    finally:
        _clear()

    db = tenant_scoped_session(tenant_id)
    try:
        event = db.scalars(
            select(AuditEvent).where(
                AuditEvent.tenant_id == tenant_id,
                AuditEvent.action == "ai.draft.reviewed",
                AuditEvent.resource_id == run_id,
            )
        ).one()
        assert event.metadata_json["review_id"] == body["id"]
        assert event.metadata_json["reviewed_draft_sha256"] == HASH_B
        assert finalisation_blocker(db, tenant_id=tenant_id, run_id=run_id) is None
    finally:
        db.close()


def test_edited_decision_needs_the_edited_text_hash_and_other_decisions_must_not_have_one(
    client, tenant_id
):
    run_id = _insert_draft_run(tenant_id)
    _as(tenant_id)
    try:
        missing = _post_review(
            client, tenant_id, run_id, {"decision": "edited", "rationale": "Changed dose wording."}
        )
        assert missing.status_code == 422
        extra = _post_review(
            client,
            tenant_id,
            run_id,
            {
                "decision": "accepted",
                "rationale": "Accepted as written.",
                "edited_text_sha256": HASH_A,
            },
        )
        assert extra.status_code == 422
        ok = _post_review(
            client,
            tenant_id,
            run_id,
            {
                "decision": "edited",
                "rationale": "Changed dose wording.",
                "edited_text_sha256": HASH_A,
            },
        )
        assert ok.status_code == 201
        assert ok.json()["edited_text_sha256"] == HASH_A
    finally:
        _clear()


def test_abstained_runs_cannot_be_reviewed_and_unknown_runs_return_404(client, tenant_id):
    settings = Settings(
        _env_file=None, app_env="test", ai_gateway_enabled=True, ollama_model="synthetic-test:1b"
    )
    original = app.dependency_overrides.get(get_settings)
    app.dependency_overrides[get_settings] = lambda: settings
    _as(tenant_id)
    try:
        draft = client.post(
            "/api/v1/ai/drafts",
            headers={"X-Tenant-ID": tenant_id},
            json={"case_id": "SYNTH-CASE-001"},
        )
        assert draft.status_code == 200 and draft.json()["status"] == "abstained"
        db = tenant_scoped_session(tenant_id)
        try:
            abstained_id = db.scalars(
                select(DecisionRun.id)
                .where(DecisionRun.tenant_id == tenant_id, DecisionRun.outcome == "abstained")
                .order_by(DecisionRun.created_at.desc())
            ).first()
        finally:
            db.close()
        blocked = _post_review(
            client, tenant_id, abstained_id, {"decision": "accepted", "rationale": "Looks fine."}
        )
        assert blocked.status_code == 409
        unknown = _post_review(
            client, tenant_id, str(uuid4()), {"decision": "accepted", "rationale": "Looks fine."}
        )
        assert unknown.status_code == 404
    finally:
        _clear()
        if original is None:
            app.dependency_overrides.pop(get_settings, None)
        else:
            app.dependency_overrides[get_settings] = original


def test_only_a_clinician_can_record_a_review(client, tenant_id):
    run_id = _insert_draft_run(tenant_id)
    _as(tenant_id, roles={"security_auditor"})
    try:
        response = _post_review(
            client, tenant_id, run_id, {"decision": "accepted", "rationale": "Trying as auditor."}
        )
        assert response.status_code == 403
    finally:
        _clear()


def test_reviews_cannot_be_changed_or_deleted(client, tenant_id):
    run_id = _insert_draft_run(tenant_id)
    _as(tenant_id)
    try:
        assert (
            _post_review(
                client, tenant_id, run_id, {"decision": "accepted", "rationale": "Reviewed."}
            ).status_code
            == 201
        )
    finally:
        _clear()
    db = admin_session()
    try:
        review_id = db.scalars(select(DraftReview.id).where(DraftReview.run_id == run_id)).one()
        db.rollback()
        with pytest.raises(Exception, match="immutable|northstar_prevent"):
            db.execute(
                text("UPDATE ai_draft_reviews SET decision = 'rejected' WHERE id = :id"),
                {"id": review_id},
            )
            db.commit()
        db.rollback()
        with pytest.raises(Exception, match="immutable|northstar_prevent"):
            db.execute(text("DELETE FROM ai_draft_reviews WHERE id = :id"), {"id": review_id})
            db.commit()
    finally:
        db.rollback()
        db.close()


def test_finalisation_gate_blocks_until_a_clinician_accepts(client, tenant_id):
    run_id = _insert_draft_run(tenant_id)
    db = tenant_scoped_session(tenant_id)
    try:
        assert (
            finalisation_blocker(db, tenant_id=tenant_id, run_id=run_id)
            == "clinician_review_required"
        )
    finally:
        db.close()
    _as(tenant_id)
    try:
        assert (
            _post_review(
                client, tenant_id, run_id, {"decision": "rejected", "rationale": "Not supported."}
            ).status_code
            == 201
        )
    finally:
        _clear()
    db = tenant_scoped_session(tenant_id)
    try:
        assert (
            finalisation_blocker(db, tenant_id=tenant_id, run_id=run_id)
            == "draft_rejected_by_clinician"
        )
    finally:
        db.close()
