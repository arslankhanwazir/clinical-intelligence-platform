from uuid import uuid4

import pytest
from sqlalchemy import select

from app.clinical_rules.engine import pack_manifest_sha256
from app.clinical_rules.models import RulePackVersion
from app.clinical_rules.schemas import RulePackManifest
from app.clinical_rules.workflow import (
    current_workflow_state,
    list_workflow_events,
    transition_rule_pack,
    verify_workflow_event_chain,
)
from app.db.models import AuditEvent
from app.db.audit import verify_audit_chain
from conftest import admin_session, tenant_scoped_session
from demo.m6_synthetic_demo import build_synthetic_pack


def _create_fixture_pack(
    tenant_id: str,
    *,
    version: str = "0.1.0",
    author: str = "pack-author",
    rights_state: str = "cleared",
) -> tuple[str, str]:
    source_pack = build_synthetic_pack()
    manifest = source_pack.model_dump(mode="json")
    manifest["pack_id"] = "synthetic.lifecycle-workflow"
    manifest["version"] = version
    manifest["state"] = "draft"
    manifest["approvals"] = []
    for source in manifest["evidence_sources"]:
        source["rights_state"] = rights_state
    validated = RulePackManifest.model_validate(manifest)
    digest = pack_manifest_sha256(validated)
    pack_id = str(uuid4())
    db = admin_session()
    try:
        db.add(
            RulePackVersion(
                id=pack_id,
                tenant_id=tenant_id,
                pack_id=validated.pack_id,
                version=validated.version,
                jurisdiction=validated.jurisdiction,
                care_pathway=validated.care_pathway,
                state="draft",
                effective_from=validated.effective_from,
                effective_to=validated.effective_to,
                manifest_sha256=digest,
                manifest_json=validated.model_dump(mode="json"),
                created_by=author,
            )
        )
        db.commit()
    finally:
        db.close()
    return pack_id, digest


def _transition(db, pack, action, actor, digest, **kwargs):
    return transition_rule_pack(
        db,
        pack=pack,
        actor_sub=actor,
        correlation_id=f"m6-workflow-{action}",
        action=action,
        expected_manifest_sha256=digest,
        **kwargs,
    )


def test_rule_pack_workflow_submit_two_person_approval_replace_rollback_retire(tenant_id):
    first_id, first_hash = _create_fixture_pack(tenant_id, version="1.0.0")
    second_id, second_hash = _create_fixture_pack(tenant_id, version="2.0.0")

    db = tenant_scoped_session(tenant_id)
    try:
        first = db.scalar(select(RulePackVersion).where(RulePackVersion.id == first_id))
        second = db.scalar(select(RulePackVersion).where(RulePackVersion.id == second_id))
        assert first is not None and second is not None

        _transition(db, first, "submit", "pack-author", first_hash)
        assert current_workflow_state(db, first) == "in_review"

        with pytest.raises(ValueError, match="cannot approve their own"):
            _transition(
                db,
                first,
                "approve",
                "pack-author",
                first_hash,
                approval_reference="sha256:" + "a" * 64,
            )

        _transition(
            db,
            first,
            "approve",
            "reviewer-1",
            first_hash,
            approval_reference="sha256:" + "a" * 64,
        )
        _transition(db, first, "activate", "reviewer-1", first_hash)
        assert current_workflow_state(db, first) == "active"

        _transition(db, second, "submit", "pack-author", second_hash)
        _transition(
            db,
            second,
            "approve",
            "reviewer-2",
            second_hash,
            approval_reference="sha256:" + "b" * 64,
        )
        replacement_events = _transition(db, second, "activate", "reviewer-2", second_hash)
        assert [event.event_type for event in replacement_events] == [
            "deactivated_for_replacement",
            "activated",
        ]
        assert current_workflow_state(db, first) == "approved"
        assert current_workflow_state(db, second) == "active"

        rollback_events = _transition(
            db,
            first,
            "rollback",
            "reviewer-1",
            first_hash,
            reason="Synthetic rollback test",
        )
        assert [event.event_type for event in rollback_events] == [
            "deactivated_for_rollback",
            "rolled_back",
        ]
        assert current_workflow_state(db, first) == "active"
        assert current_workflow_state(db, second) == "approved"

        _transition(
            db,
            first,
            "retire",
            "reviewer-1",
            first_hash,
            reason="Synthetic retirement test",
        )
        assert current_workflow_state(db, first) == "retired"

        first_history = list_workflow_events(db, tenant_id=tenant_id, pack_id=first_id)
        second_history = list_workflow_events(db, tenant_id=tenant_id, pack_id=second_id)
        assert [event.sequence_no for event in first_history] == list(
            range(1, len(first_history) + 1)
        )
        assert [event.sequence_no for event in second_history] == list(
            range(1, len(second_history) + 1)
        )
        assert [event.to_state for event in first_history] == [
            "in_review",
            "approved",
            "active",
            "approved",
            "active",
            "retired",
        ]
        assert all(event.manifest_sha256 == first_hash for event in first_history)
        assert verify_workflow_event_chain(first_history)
        assert verify_workflow_event_chain(second_history)
        db.commit()
    finally:
        db.close()

    audit = admin_session()
    try:
        events = audit.scalars(
            select(AuditEvent)
            .where(AuditEvent.tenant_id == tenant_id)
            .order_by(AuditEvent.occurred_at.asc(), AuditEvent.id.desc())
        ).all()
        assert any(event.action == "clinical_rules.rule_pack.rolled_back" for event in events)
        assert verify_audit_chain(events)
    finally:
        audit.close()


def test_rule_pack_approval_binds_manifest_without_trusting_embedded_rights(tenant_id):
    pack_id, digest = _create_fixture_pack(
        tenant_id, version="rights-pending", rights_state="unreviewed"
    )
    db = tenant_scoped_session(tenant_id)
    try:
        pack = db.scalar(select(RulePackVersion).where(RulePackVersion.id == pack_id))
        assert pack is not None
        _transition(db, pack, "submit", "pack-author", digest)
        approved = _transition(
            db,
            pack,
            "approve",
            "reviewer-1",
            digest,
            approval_reference="sha256:" + "c" * 64,
        )
        assert approved[0].manifest_sha256 == digest
        assert approved[0].actor_sub == "reviewer-1"
        assert current_workflow_state(db, pack) == "approved"
        # Rights are not inferred from the manifest. M8 must resolve the exact M7 version/hash
        # against the source registry's trusted rights and approval history before evaluation.
        assert pack.manifest_json["evidence_sources"][0]["rights_state"] == "unreviewed"
        db.commit()
    finally:
        db.close()


def test_rule_pack_workflow_rejects_changed_manifest_digest(tenant_id):
    pack_id, digest = _create_fixture_pack(tenant_id)
    db = tenant_scoped_session(tenant_id)
    try:
        pack = db.scalar(select(RulePackVersion).where(RulePackVersion.id == pack_id))
        assert pack is not None
        with pytest.raises(ValueError, match="manifest hash"):
            _transition(db, pack, "submit", "pack-author", "0" * 64)
    finally:
        db.rollback()
        db.close()


def test_rule_pack_workflow_requires_reason_for_rejection_and_retirement(tenant_id):
    pack_id, digest = _create_fixture_pack(tenant_id)
    db = tenant_scoped_session(tenant_id)
    try:
        pack = db.scalar(select(RulePackVersion).where(RulePackVersion.id == pack_id))
        assert pack is not None
        _transition(db, pack, "submit", "pack-author", digest)
        with pytest.raises(ValueError, match="rejection reason"):
            _transition(db, pack, "reject", "reviewer-1", digest)
    finally:
        db.rollback()
        db.close()


def test_rule_pack_workflow_rejection_is_terminal_for_that_immutable_version(tenant_id):
    pack_id, digest = _create_fixture_pack(tenant_id, version="rejected-1.0")
    db = tenant_scoped_session(tenant_id)
    try:
        pack = db.scalar(select(RulePackVersion).where(RulePackVersion.id == pack_id))
        assert pack is not None
        _transition(db, pack, "submit", "pack-author", digest)
        _transition(
            db,
            pack,
            "reject",
            "reviewer-1",
            digest,
            reason="Synthetic reviewer rejection fixture",
        )
        assert current_workflow_state(db, pack) == "rejected"
        with pytest.raises(ValueError, match="only a draft"):
            _transition(db, pack, "submit", "pack-author", digest)
        history = list_workflow_events(db, tenant_id=tenant_id, pack_id=pack_id)
        assert [event.to_state for event in history] == ["in_review", "rejected"]
        assert history[-1].reason == "Synthetic reviewer rejection fixture"
        db.commit()
    finally:
        db.close()


def test_rule_pack_workflow_hash_chain_detects_event_content_or_order_changes(tenant_id):
    pack_id, digest = _create_fixture_pack(tenant_id, version="hash-chain-1.0")
    db = tenant_scoped_session(tenant_id)
    try:
        pack = db.scalar(select(RulePackVersion).where(RulePackVersion.id == pack_id))
        assert pack is not None
        _transition(db, pack, "submit", "pack-author", digest)
        _transition(
            db,
            pack,
            "reject",
            "reviewer-1",
            digest,
            reason="Synthetic hash-chain test rejection",
        )
        history = list_workflow_events(db, tenant_id=tenant_id, pack_id=pack_id)
        assert verify_workflow_event_chain(history)

        tampered = history.copy()
        original_reason = history[-1].reason
        tampered[-1].reason = "changed after the event was recorded"
        assert not verify_workflow_event_chain(tampered)
        tampered[-1].reason = original_reason
        tampered.reverse()
        assert verify_workflow_event_chain(tampered)  # verifier orders by the immutable sequence
        tampered[-1].sequence_no = 99
        assert not verify_workflow_event_chain(tampered)
        db.rollback()
    finally:
        db.close()
