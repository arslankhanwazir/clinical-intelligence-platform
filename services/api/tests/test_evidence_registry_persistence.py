from datetime import date
from uuid import uuid4

import pytest
from sqlalchemy import delete, select, update
from sqlalchemy.exc import DBAPIError, IntegrityError

from app.db.models import AuditEvent
from app.evidence.models import EvidenceSourceVersion
from app.evidence.repository import create_draft_source_version
from app.evidence.schemas import EvidenceSourceDraftCreate
from conftest import admin_session, set_tenant_context, tenant_scoped_session


def _request(version: str = "1.0") -> EvidenceSourceDraftCreate:
    return EvidenceSourceDraftCreate(
        source_id="synthetic.persistence-source",
        version=version,
        publisher="Project-authored synthetic fixture",
        title="Synthetic persistence test source",
        jurisdiction="ZZ",
        language="en",
        publication_date=date(2026, 11, 29),
        effective_from=None,
        effective_to=None,
        review_due_date=date(2027, 1, 31),
        licence="Synthetic fixture only",
        source_locator="fixture://persistence",
    )


def test_source_draft_is_persisted_with_unreviewed_rights_and_audit(tenant_id):
    db = tenant_scoped_session(tenant_id)
    try:
        row = create_draft_source_version(
            db,
            tenant_id=tenant_id,
            actor_sub="synthetic-test-actor",
            correlation_id="m7-persistence-test",
            request=_request(),
        )
        db.commit()
        set_tenant_context(db, tenant_id)

        stored = db.scalar(
            select(EvidenceSourceVersion).where(
                EvidenceSourceVersion.tenant_id == tenant_id,
                EvidenceSourceVersion.id == row.id,
            )
        )
        event = db.scalar(
            select(AuditEvent).where(
                AuditEvent.tenant_id == tenant_id,
                AuditEvent.resource_type == "evidence_source_version",
                AuditEvent.resource_id == row.id,
            )
        )

        assert stored is not None
        assert stored.review_state == "draft"
        assert stored.rights_state == "unreviewed"
        assert stored.reviewed_by is None
        assert stored.rights_evidence_reference is None
        assert stored.document_sha256 is None
        assert len(stored.manifest_sha256) == 64
        assert stored.manifest_json["rights_state"] == "unreviewed"
        assert stored.manifest_json["review_state"] == "draft"
        assert event is not None
        assert event.action == "evidence.source_version.created"
        assert event.outcome == "success"
    finally:
        db.close()


def test_source_version_is_immutable_to_database_owner(tenant_id):
    db = admin_session()
    row_id = str(uuid4())
    try:
        db.add(
            EvidenceSourceVersion(
                id=row_id,
                tenant_id=tenant_id,
                source_id="synthetic.immutable-source",
                version="1.0",
                publisher="Synthetic",
                title="Synthetic immutable fixture",
                jurisdiction="ZZ",
                language="en",
                publication_date=date(2026, 11, 29),
                effective_from=None,
                effective_to=None,
                review_due_date=date(2027, 1, 31),
                licence="Fixture only",
                source_locator="fixture://immutable",
                rights_state="unreviewed",
                review_state="draft",
                document_sha256=None,
                manifest_sha256="a" * 64,
                manifest_json={"synthetic": True},
                created_by="synthetic-test-actor",
            )
        )
        db.commit()

        with pytest.raises(DBAPIError):
            db.execute(
                update(EvidenceSourceVersion)
                .where(EvidenceSourceVersion.id == row_id)
                .values(review_state="approved")
            )
            db.commit()
        db.rollback()

        with pytest.raises(DBAPIError):
            db.execute(delete(EvidenceSourceVersion).where(EvidenceSourceVersion.id == row_id))
            db.commit()
        db.rollback()
    finally:
        db.close()


def test_duplicate_source_version_is_rejected_in_repository(tenant_id):
    db = tenant_scoped_session(tenant_id)
    try:
        create_draft_source_version(
            db,
            tenant_id=tenant_id,
            actor_sub="synthetic-test-actor",
            correlation_id="m7-duplicate-test-first",
            request=_request(),
        )
        db.commit()
        set_tenant_context(db, tenant_id)

        with pytest.raises(IntegrityError):
            create_draft_source_version(
                db,
                tenant_id=tenant_id,
                actor_sub="synthetic-test-actor",
                correlation_id="m7-duplicate-test-second",
                request=_request(),
            )
        db.rollback()
    finally:
        db.close()
