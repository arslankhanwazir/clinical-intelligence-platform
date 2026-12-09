"""M12 item 20: a draft can be finalised only after a clinician accepted or edited it."""

from uuid import uuid4

import pytest
from sqlalchemy import select, text

from app.ai_gateway.finalisation import DraftFinalisation
from app.ai_gateway.review import DraftReview
from app.core.config import get_settings
from app.core.security import get_current_principal
from app.db.models import AuditEvent
from app.main import app
from conftest import admin_session, principal_for, tenant_scoped_session
from test_draft_review import HASH_A, HASH_B, _as, _clear, _insert_draft_run, _post_review


def _finalise(client, tenant_id, run_id):
    return client.post(
        f"/api/v1/ai/drafts/{run_id}/finalise",
        headers={"X-Tenant-ID": tenant_id},
    )


def test_cannot_finalise_a_draft_without_a_clinician_review(client, tenant_id):
    run_id = _insert_draft_run(tenant_id)
    _as(tenant_id)
    try:
        response = _finalise(client, tenant_id, run_id)
        assert response.status_code == 409
        assert response.json()["detail"] == "clinician_review_required"
    finally:
        _clear()
    db = tenant_scoped_session(tenant_id)
    try:
        rows = db.scalars(select(DraftFinalisation).where(DraftFinalisation.run_id == run_id)).all()
        assert rows == []
    finally:
        db.close()


def test_cannot_finalise_a_draft_the_clinician_rejected(client, tenant_id):
    run_id = _insert_draft_run(tenant_id)
    _as(tenant_id)
    try:
        assert (
            _post_review(
                client, tenant_id, run_id, {"decision": "rejected", "rationale": "Not supported."}
            ).status_code
            == 201
        )
        response = _finalise(client, tenant_id, run_id)
        assert response.status_code == 409
        assert response.json()["detail"] == "draft_rejected_by_clinician"
    finally:
        _clear()


def test_accepted_draft_is_finalised_once_and_audited(client, tenant_id):
    run_id = _insert_draft_run(tenant_id)
    _as(tenant_id)
    try:
        review = _post_review(
            client, tenant_id, run_id, {"decision": "accepted", "rationale": "Matches the source."}
        )
        assert review.status_code == 201, review.text
        created = _finalise(client, tenant_id, run_id)
        assert created.status_code == 201, created.text
        body = created.json()
        assert body["run_id"] == run_id
        assert body["review_id"] == review.json()["id"]
        assert body["finalised_draft_sha256"] == HASH_B
        assert body["finaliser_sub"] == "test-user-001"

        again = _finalise(client, tenant_id, run_id)
        assert again.status_code == 409
        assert again.json()["detail"] == "draft_already_finalised"

        read = client.get(
            f"/api/v1/ai/drafts/{run_id}/finalisation", headers={"X-Tenant-ID": tenant_id}
        )
        assert read.status_code == 200 and read.json()["id"] == body["id"]
    finally:
        _clear()
    db = tenant_scoped_session(tenant_id)
    try:
        event = db.scalars(
            select(AuditEvent).where(
                AuditEvent.tenant_id == tenant_id,
                AuditEvent.action == "ai.draft.finalised",
                AuditEvent.resource_id == run_id,
            )
        ).one()
        assert event.metadata_json["finalisation_id"] == body["id"]
        assert event.metadata_json["review_id"] == body["review_id"]
        assert event.metadata_json["finalised_draft_sha256"] == HASH_B
    finally:
        db.close()


def test_an_edited_draft_can_be_finalised(client, tenant_id):
    run_id = _insert_draft_run(tenant_id)
    _as(tenant_id)
    try:
        assert (
            _post_review(
                client,
                tenant_id,
                run_id,
                {
                    "decision": "edited",
                    "rationale": "Changed wording.",
                    "edited_text_sha256": HASH_A,
                },
            ).status_code
            == 201
        )
        assert _finalise(client, tenant_id, run_id).status_code == 201
    finally:
        _clear()


def test_only_a_clinician_can_finalise_and_unknown_runs_return_404(client, tenant_id):
    run_id = _insert_draft_run(tenant_id)
    _as(tenant_id, roles={"security_auditor"})
    try:
        assert _finalise(client, tenant_id, run_id).status_code == 403
    finally:
        _clear()
    _as(tenant_id)
    try:
        assert _finalise(client, tenant_id, str(uuid4())).status_code == 404
    finally:
        _clear()


def test_finalisations_cannot_be_changed_or_deleted(client, tenant_id):
    run_id = _insert_draft_run(tenant_id)
    _as(tenant_id)
    try:
        assert (
            _post_review(
                client, tenant_id, run_id, {"decision": "accepted", "rationale": "Reviewed."}
            ).status_code
            == 201
        )
        assert _finalise(client, tenant_id, run_id).status_code == 201
    finally:
        _clear()
    db = admin_session()
    try:
        finalisation_id = db.scalars(
            select(DraftFinalisation.id).where(DraftFinalisation.run_id == run_id)
        ).one()
        db.rollback()
        with pytest.raises(Exception, match="immutable|northstar_prevent"):
            db.execute(
                text("UPDATE ai_draft_finalisations SET finaliser_sub = 'x' WHERE id = :id"),
                {"id": finalisation_id},
            )
            db.commit()
        db.rollback()
        with pytest.raises(Exception, match="immutable|northstar_prevent"):
            db.execute(
                text("DELETE FROM ai_draft_finalisations WHERE id = :id"), {"id": finalisation_id}
            )
            db.commit()
    finally:
        db.rollback()
        db.close()


def test_finalise_requires_step_up_acr_and_preserves_recorded_review(client, tenant_id):
    run_id = _insert_draft_run(tenant_id)
    base_settings = get_settings()
    step_up_settings = base_settings.model_copy(
        update={
            "oidc_privileged_acr_values": ["2", "3"],
            "oidc_finalise_step_up_acr_values": ["3"],
        }
    )
    app.dependency_overrides[get_settings] = lambda: step_up_settings
    try:
        app.dependency_overrides[get_current_principal] = lambda: principal_for(tenant_id, acr="2")
        review = _post_review(
            client, tenant_id, run_id, {"decision": "accepted", "rationale": "Matches the source."}
        )
        assert review.status_code == 201, review.text

        low_acr = _finalise(client, tenant_id, run_id)
        assert low_acr.status_code == 403
        assert low_acr.json()["detail"] == "step_up_required"

        app.dependency_overrides[get_current_principal] = lambda: principal_for(tenant_id, acr=None)
        missing_acr = _finalise(client, tenant_id, run_id)
        assert missing_acr.status_code == 403

        db = tenant_scoped_session(tenant_id)
        try:
            assert (
                db.scalars(select(DraftReview).where(DraftReview.run_id == run_id)).one_or_none()
                is not None
            )
            assert (
                db.scalars(
                    select(DraftFinalisation).where(DraftFinalisation.run_id == run_id)
                ).one_or_none()
                is None
            )
        finally:
            db.close()

        app.dependency_overrides[get_current_principal] = lambda: principal_for(tenant_id, acr="3")
        high_acr = _finalise(client, tenant_id, run_id)
        assert high_acr.status_code == 201, high_acr.text
    finally:
        app.dependency_overrides.pop(get_current_principal, None)
        app.dependency_overrides.pop(get_settings, None)
