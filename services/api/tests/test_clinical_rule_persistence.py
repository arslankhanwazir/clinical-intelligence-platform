from datetime import date
from uuid import uuid4

import pytest
from sqlalchemy import delete, select, update
from sqlalchemy.exc import DBAPIError, IntegrityError

from app.clinical_rules.engine import pack_manifest_sha256
from app.clinical_rules.models import RulePackVersion
from app.clinical_rules.repository import create_draft_rule_pack_version
from app.clinical_rules.schemas import RequiredInput, RulePackManifest, RulePackState
from app.db.models import AuditEvent
from conftest import admin_session, set_tenant_context, tenant_scoped_session


def _draft_pack(version: str = "0.1.0") -> RulePackManifest:
    return RulePackManifest(
        pack_id="synthetic.test-pack",
        version=version,
        jurisdiction="XX",
        care_pathway="synthetic-test-only",
        state=RulePackState.DRAFT,
        required_inputs=(
            RequiredInput(
                requirement_id="synthetic-required-field",
                input_path="context.synthetic_field",
                description="Synthetic metadata-only field; no clinical meaning",
            ),
        ),
    )


def test_draft_rule_pack_version_is_persisted_with_audit_event(tenant_id):
    pack = _draft_pack()
    db = tenant_scoped_session(tenant_id)
    try:
        stored = create_draft_rule_pack_version(
            db,
            tenant_id=tenant_id,
            actor_sub="synthetic-test-actor",
            correlation_id="m6-persistence-test",
            pack=pack,
        )
        db.commit()
        set_tenant_context(db, tenant_id)

        persisted = db.scalar(
            select(RulePackVersion).where(
                RulePackVersion.tenant_id == tenant_id,
                RulePackVersion.id == stored.id,
            )
        )
        event = db.scalar(
            select(AuditEvent).where(
                AuditEvent.tenant_id == tenant_id,
                AuditEvent.resource_type == "rule_pack_version",
                AuditEvent.resource_id == stored.id,
            )
        )

        assert persisted is not None
        assert persisted.state == "draft"
        assert persisted.manifest_sha256 == pack_manifest_sha256(pack)
        assert persisted.manifest_json["pack_id"] == pack.pack_id
        assert persisted.created_by == "synthetic-test-actor"
        assert event is not None
        assert event.action == "clinical_rules.rule_pack_version.created"
        assert event.outcome == "success"
    finally:
        db.close()


def test_draft_repository_refuses_in_review_or_approved_pack(tenant_id):
    db = tenant_scoped_session(tenant_id)
    try:
        for state in (RulePackState.IN_REVIEW, RulePackState.APPROVED, RulePackState.RETIRED):
            pack = _draft_pack().model_copy(update={"state": state})
            with pytest.raises(ValueError, match="only draft"):
                create_draft_rule_pack_version(
                    db,
                    tenant_id=tenant_id,
                    actor_sub="synthetic-test-actor",
                    correlation_id="m6-non-draft-test",
                    pack=pack,
                )
    finally:
        db.rollback()
        db.close()


def test_rule_pack_version_is_immutable_to_database_owner(tenant_id):
    db = admin_session()
    row_id = str(uuid4())
    try:
        db.add(
            RulePackVersion(
                id=row_id,
                tenant_id=tenant_id,
                pack_id="synthetic.immutable-pack",
                version="0.1.0",
                jurisdiction="XX",
                care_pathway="synthetic-test-only",
                state="draft",
                effective_from=None,
                effective_to=None,
                manifest_sha256="a" * 64,
                manifest_json={"synthetic": True},
                created_by="synthetic-test-actor",
            )
        )
        db.commit()

        with pytest.raises(DBAPIError):
            db.execute(
                update(RulePackVersion).where(RulePackVersion.id == row_id).values(state="approved")
            )
            db.commit()
        db.rollback()

        with pytest.raises(DBAPIError):
            db.execute(delete(RulePackVersion).where(RulePackVersion.id == row_id))
            db.commit()
        db.rollback()
    finally:
        db.close()


def test_duplicate_tenant_pack_version_is_rejected(tenant_id):
    db = tenant_scoped_session(tenant_id)
    try:
        create_draft_rule_pack_version(
            db,
            tenant_id=tenant_id,
            actor_sub="synthetic-test-actor",
            correlation_id="m6-unique-test-1",
            pack=_draft_pack(),
        )
        db.commit()
        set_tenant_context(db, tenant_id)

        with pytest.raises(IntegrityError):
            create_draft_rule_pack_version(
                db,
                tenant_id=tenant_id,
                actor_sub="synthetic-test-actor",
                correlation_id="m6-unique-test-2",
                pack=_draft_pack(),
            )
        db.rollback()
    finally:
        db.close()
