"""M12 item 15: one linked, append-only decision-run record per AI draft attempt."""

import pytest
from sqlalchemy import select, text

from app.ai_gateway.decision_run import canonical_draft_sha256
from app.ai_gateway.models import DecisionRun
from app.ai_gateway.schemas import SyntheticDraftResponse
from app.ai_gateway.verifier import VERIFIER_VERSION
from app.core.config import Settings, get_settings
from app.core.security import get_current_principal
from app.db.models import AuditEvent
from app.main import app
from conftest import admin_session, principal_for, tenant_scoped_session


def _settings_override(settings):
    original = app.dependency_overrides.get(get_settings)
    app.dependency_overrides[get_settings] = lambda: settings
    return original


def _restore(original):
    if original is None:
        app.dependency_overrides.pop(get_settings, None)
    else:
        app.dependency_overrides[get_settings] = original


def assert_decision_run_matches_response(tenant_id: str, payload: dict) -> DecisionRun:
    """Check the stored run reproduces every version the response reports, and the audit links it."""
    response = SyntheticDraftResponse.model_validate(payload)
    db = tenant_scoped_session(tenant_id)
    try:
        runs = list(
            db.scalars(
                select(DecisionRun)
                .where(DecisionRun.tenant_id == tenant_id, DecisionRun.case_id == response.case_id)
                .order_by(DecisionRun.created_at.desc())
            )
        )
        assert runs, "a draft attempt must write exactly one decision run"
        run = runs[0]
        assert run.outcome == response.status
        assert run.patient_context_snapshot_sha256 == response.patient_context_snapshot_sha256
        assert run.rule_pack_sha256 == response.m6_rule_evaluation.pack_sha256
        assert run.rule_input_snapshot_sha256 == response.m6_rule_evaluation.input_snapshot_sha256
        assert run.rule_results_status == response.rule_results_status
        assert run.prompt_version == response.prompt_version
        assert run.verifier_version == VERIFIER_VERSION
        assert run.verification_status == response.verification.status
        assert list(run.reason_codes) == list(response.reason_codes)
        assert run.draft_sha256 == canonical_draft_sha256(response)
        assert [ref["citation_id"] for ref in run.evidence_refs] == [
            item.citation_id for item in response.evidence
        ]
        for ref, item in zip(run.evidence_refs, response.evidence, strict=True):
            assert ref["chunk_sha256"] == item.citation.chunk_sha256
            assert ref["document_sha256"] == item.citation.document_sha256
        audit = db.scalars(
            select(AuditEvent).where(
                AuditEvent.tenant_id == tenant_id,
                AuditEvent.resource_type == "ai_synthesis_draft",
                AuditEvent.correlation_id == run.request_id,
            )
        ).one()
        assert audit.metadata_json["decision_run_id"] == run.id
        assert audit.metadata_json["draft_sha256"] == run.draft_sha256
        assert audit.metadata_json["verifier_version"] == VERIFIER_VERSION
        return run
    finally:
        db.close()


def test_abstained_draft_writes_one_linked_decision_run(client, tenant_id):
    settings = Settings(
        _env_file=None, app_env="test", ai_gateway_enabled=True, ollama_model="synthetic-test:1b"
    )
    original = _settings_override(settings)
    app.dependency_overrides[get_current_principal] = lambda: principal_for(tenant_id)
    try:
        response = client.post(
            "/api/v1/ai/drafts",
            headers={"X-Tenant-ID": tenant_id},
            json={"case_id": "SYNTH-CASE-001"},
        )
    finally:
        _restore(original)
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["status"] == "abstained"
    run = assert_decision_run_matches_response(tenant_id, payload)
    assert payload["decision_run_id"] == run.id
    assert run.reason_codes == ["active_synthetic_rule_pack_not_found"]
    assert run.model is None
    assert run.evidence_refs == []


def test_decision_run_rows_cannot_be_updated_or_deleted(client, tenant_id):
    settings = Settings(
        _env_file=None, app_env="test", ai_gateway_enabled=True, ollama_model="synthetic-test:1b"
    )
    original = _settings_override(settings)
    app.dependency_overrides[get_current_principal] = lambda: principal_for(tenant_id)
    try:
        client.post(
            "/api/v1/ai/drafts",
            headers={"X-Tenant-ID": tenant_id},
            json={"case_id": "SYNTH-CASE-001"},
        )
    finally:
        _restore(original)
    db = admin_session()
    try:
        run_id = db.scalars(
            select(DecisionRun.id).where(DecisionRun.tenant_id == tenant_id).limit(1)
        ).one()
        db.rollback()
        with pytest.raises(Exception, match="immutable|northstar_prevent"):
            db.execute(
                text("UPDATE decision_runs SET reason_codes = '[]' WHERE id = :id"), {"id": run_id}
            )
            db.commit()
        db.rollback()
        with pytest.raises(Exception, match="immutable|northstar_prevent"):
            db.execute(text("DELETE FROM decision_runs WHERE id = :id"), {"id": run_id})
            db.commit()
    finally:
        db.rollback()
        db.close()


def test_draft_hash_is_canonical_and_detects_any_change():
    base = {
        "status": "abstained",
        "case_id": "SYNTH-CASE-001",
        "jurisdiction": "ZZ",
        "patient_context_snapshot_sha256": "a" * 64,
        "m6_rule_evaluation": {"status": "blocked", "reason_codes": ["x"]},
        "rule_results_status": "blocked",
        "verification": {"status": "not_run", "checks": [], "reason_codes": []},
        "prompt_version": "northstar-synthetic-draft-v1.1.0",
        "reason_codes": ["x"],
    }
    first = SyntheticDraftResponse.model_validate(base)
    reordered = SyntheticDraftResponse.model_validate(dict(reversed(list(base.items()))))
    assert canonical_draft_sha256(first) == canonical_draft_sha256(reordered)
    changed = first.model_copy(update={"reason_codes": ("y",)})
    assert canonical_draft_sha256(changed) != canonical_draft_sha256(first)
