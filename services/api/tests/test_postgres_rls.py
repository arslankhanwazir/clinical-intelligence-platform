import hashlib
import json
import pytest
from datetime import date
from uuid import uuid4

from sqlalchemy.exc import DBAPIError
from sqlalchemy import delete, select, text, update

from app.core.restore_verifier import verify_restored_database
from app.db.audit import append_audit_event
from app.db.models import Tenant
from app.clinical_rules.models import RulePackVersion, RulePackWorkflowEvent
from app.evidence.models import EvidenceSourceVersion, EvidenceSourceWorkflowEvent
from app.evidence.repository import append_source_workflow_event
from app.patient_context.models import (
    AllergyIntolerance,
    Condition,
    DataQualityFlag,
    Encounter,
    ImportBatch,
    Medication,
    MedicationStatement,
    Observation,
    Patient,
    PatientAccessGrant,
    PatientContextReplay,
    SourceFreshnessPolicy,
    SourceRecord,
)
from app.db.session import SessionLocal, engine
from conftest import admin_session, tenant_scoped_session


@pytest.mark.skipif(engine.dialect.name != "postgresql", reason="PostgreSQL RLS integration test")
def test_application_database_role_is_not_superuser_or_bypassrls():
    db = SessionLocal()
    try:
        is_superuser, bypass_rls = db.execute(
            text("SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user")
        ).one()
        assert is_superuser is False
        assert bypass_rls is False
    finally:
        db.close()


@pytest.mark.skipif(
    engine.dialect.name != "postgresql", reason="PostgreSQL privilege integration test"
)
def test_application_role_has_no_audit_update_or_delete_privilege():
    db = SessionLocal()
    try:
        can_update, can_delete = db.execute(
            text(
                "SELECT has_table_privilege(current_user, 'audit_events', 'UPDATE'), "
                "has_table_privilege(current_user, 'audit_events', 'DELETE')"
            )
        ).one()
        assert can_update is False
        assert can_delete is False
    finally:
        db.close()


@pytest.mark.skipif(engine.dialect.name != "postgresql", reason="PostgreSQL RLS integration test")
def test_postgres_rls_hides_rows_from_other_tenants(tenant_id, other_tenant_id):
    db = tenant_scoped_session(tenant_id)
    try:
        visible_ids = set(db.scalars(select(Tenant.id)).all())
        assert visible_ids == {tenant_id}
        hidden = db.scalar(select(Tenant.id).where(Tenant.id == other_tenant_id))
        assert hidden is None
    finally:
        db.close()


@pytest.mark.skipif(
    engine.dialect.name != "postgresql", reason="PostgreSQL M5 RLS integration test"
)
def test_all_m5_tables_have_forced_row_level_security():
    tables = [
        "import_batches",
        "source_records",
        "patients",
        "encounters",
        "observations",
        "medications",
        "medication_statements",
        "allergy_intolerances",
        "conditions",
        "patient_access_grants",
        "data_quality_flags",
        "source_freshness_policies",
    ]
    db = SessionLocal()
    try:
        for table in tables:
            enabled, forced = db.execute(
                text(
                    "SELECT relrowsecurity, relforcerowsecurity "
                    "FROM pg_class WHERE relname = :table_name"
                ),
                {"table_name": table},
            ).one()
            assert enabled is True, table
            assert forced is True, table
    finally:
        db.close()


@pytest.mark.skipif(
    engine.dialect.name != "postgresql", reason="PostgreSQL M5 RLS integration test"
)
def test_m5_import_batch_rows_are_isolated_by_tenant(tenant_id, other_tenant_id):
    db = admin_session()
    try:
        for current_tenant in (tenant_id, other_tenant_id):
            db.add(
                ImportBatch(
                    id=str(uuid4()),
                    tenant_id=current_tenant,
                    site_id=None,
                    actor_sub="synthetic-test",
                    source_system="synthetic-rls-test",
                    import_format="json",
                    schema_version="1.0",
                    transform_version="m5-test",
                    idempotency_key=f"rls-{current_tenant}",
                    payload_sha256="a" * 64,
                    status="completed",
                    accepted_count=0,
                    duplicate_count=0,
                    rejected_count=0,
                    correlation_id="rls-test",
                )
            )
        db.commit()
    finally:
        db.close()

    scoped = tenant_scoped_session(tenant_id)
    try:
        visible = scoped.scalars(
            select(ImportBatch.tenant_id).where(ImportBatch.source_system == "synthetic-rls-test")
        ).all()
        assert visible == [tenant_id]
    finally:
        scoped.close()


@pytest.mark.skipif(
    engine.dialect.name != "postgresql", reason="PostgreSQL restore verifier RLS integration test"
)
def test_restore_verifier_uses_explicit_tenant_scopes_with_restricted_role(
    tenant_id, other_tenant_id, tmp_path
):
    # Seed a real synthetic audit row for each tenant using the test-only admin session.
    admin = admin_session()
    try:
        for current_tenant, suffix in ((tenant_id, "one"), (other_tenant_id, "two")):
            append_audit_event(
                admin,
                tenant_id=current_tenant,
                actor_sub="northstar-restore-verifier-test",
                action="restore_verifier_fixture",
                resource_type="synthetic_test",
                resource_id=suffix,
                outcome="success",
                correlation_id=str(uuid4()),
            )
        admin.commit()
    finally:
        admin.close()

    evidence_bytes = b"%PDF-1.4 synthetic restore verifier fixture"
    evidence_file = tmp_path / "synthetic-evidence.pdf"
    evidence_file.write_bytes(evidence_bytes)
    digest = hashlib.sha256(evidence_bytes).hexdigest()
    (tmp_path / "manifest.json").write_text(
        json.dumps({"checksums": {"synthetic-evidence.pdf": digest}}),
        encoding="utf-8",
    )

    result = verify_restored_database(
        engine.url.render_as_string(hide_password=False),
        evidence_dir=tmp_path,
        tenant_ids=[tenant_id, other_tenant_id],
    )

    assert result["status"] == "passed"
    assert result["checks"]["database_connection"] is True
    assert result["checks"]["tenant_records_exist"] is True
    assert result["checks"]["tenant_isolation_enforced"] is True
    assert result["checks"]["audit_hash_chain_valid"] is True
    assert result["checks"]["evidence_manifest_digest_match"] is True


def _seed_complete_m5_context(db, tenant_id: str, suffix: str):
    batch_id = str(uuid4())
    db.add(
        ImportBatch(
            id=batch_id,
            tenant_id=tenant_id,
            site_id=None,
            actor_sub=f"synthetic-{suffix}",
            source_system=f"synthetic-rls-{suffix}",
            import_format="json",
            schema_version="1.0",
            transform_version="m5-rls-test",
            idempotency_key=f"m5-rls-{suffix}",
            payload_sha256=("a" if suffix == "a" else "b") * 64,
            status="completed",
            accepted_count=7,
            duplicate_count=0,
            rejected_count=0,
            correlation_id=f"m5-rls-{suffix}",
        )
    )
    db.flush()

    def add_source(kind: str, external_id: str) -> str:
        source_id = str(uuid4())
        db.add(
            SourceRecord(
                id=source_id,
                tenant_id=tenant_id,
                import_batch_id=batch_id,
                source_system=f"synthetic-rls-{suffix}",
                source_resource_type=kind,
                source_record_id=external_id,
                source_version_id="v1",
                payload_sha256=("a" if suffix == "a" else "b") * 64,
                transform_version="m5-rls-test",
                original_payload={"resourceType": kind, "id": external_id},
            )
        )
        db.flush()
        return source_id

    patient_id = str(uuid4())
    patient_source_id = add_source("Patient", f"patient-{suffix}")
    db.add(
        Patient(
            id=patient_id,
            tenant_id=tenant_id,
            site_id=None,
            source_system=f"synthetic-rls-{suffix}",
            source_patient_id=f"patient-{suffix}",
            source_record_id=patient_source_id,
            synthetic=True,
            resource_data={"resourceType": "Patient", "id": f"patient-{suffix}"},
        )
    )
    db.flush()

    encounter_id = str(uuid4())
    encounter_source_id = add_source("Encounter", f"encounter-{suffix}")
    db.add(
        Encounter(
            id=encounter_id,
            tenant_id=tenant_id,
            site_id=None,
            source_system=f"synthetic-rls-{suffix}",
            source_record_id=encounter_source_id,
            patient_id=patient_id,
            status="finished",
            period_start="2026-01-01T00:00:00+00:00",
            period_end=None,
            resource_data={"resourceType": "Encounter", "id": f"encounter-{suffix}"},
        )
    )
    db.flush()

    observation_id = str(uuid4())
    observation_source_id = add_source("Observation", f"observation-{suffix}")
    db.add(
        Observation(
            id=observation_id,
            tenant_id=tenant_id,
            site_id=None,
            source_system=f"synthetic-rls-{suffix}",
            source_record_id=observation_source_id,
            patient_id=patient_id,
            encounter_id=encounter_id,
            code_system="urn:test",
            code="observation-code",
            effective_at="2026-01-01T00:00:00+00:00",
            value_data={"value": 120, "unit": "unit-x"},
            original_unit="unit-x",
            normalized_value=None,
            normalized_unit=None,
            resource_data={"resourceType": "Observation", "id": f"observation-{suffix}"},
        )
    )

    medication_id = str(uuid4())
    medication_source_id = add_source("Medication", f"medication-{suffix}")
    db.add(
        Medication(
            id=medication_id,
            tenant_id=tenant_id,
            site_id=None,
            source_system=f"synthetic-rls-{suffix}",
            source_record_id=medication_source_id,
            resource_data={"resourceType": "Medication", "id": f"medication-{suffix}"},
        )
    )
    db.flush()

    medication_statement_source_id = add_source(
        "MedicationStatement", f"medication-statement-{suffix}"
    )
    db.add(
        MedicationStatement(
            id=str(uuid4()),
            tenant_id=tenant_id,
            site_id=None,
            source_system=f"synthetic-rls-{suffix}",
            source_record_id=medication_statement_source_id,
            patient_id=patient_id,
            encounter_id=encounter_id,
            medication_id=medication_id,
            status="active",
            effective_start="2026-01-01",
            effective_end=None,
            resource_data={
                "resourceType": "MedicationStatement",
                "id": f"medication-statement-{suffix}",
            },
        )
    )

    allergy_source_id = add_source("AllergyIntolerance", f"allergy-{suffix}")
    db.add(
        AllergyIntolerance(
            id=str(uuid4()),
            tenant_id=tenant_id,
            site_id=None,
            source_system=f"synthetic-rls-{suffix}",
            source_record_id=allergy_source_id,
            patient_id=patient_id,
            resource_data={"resourceType": "AllergyIntolerance", "id": f"allergy-{suffix}"},
        )
    )

    condition_source_id = add_source("Condition", f"condition-{suffix}")
    db.add(
        Condition(
            id=str(uuid4()),
            tenant_id=tenant_id,
            site_id=None,
            source_system=f"synthetic-rls-{suffix}",
            source_record_id=condition_source_id,
            patient_id=patient_id,
            encounter_id=encounter_id,
            resource_data={"resourceType": "Condition", "id": f"condition-{suffix}"},
        )
    )

    db.add(
        PatientAccessGrant(
            id=str(uuid4()),
            tenant_id=tenant_id,
            patient_id=patient_id,
            site_id=None,
            subject=f"clinician-{suffix}",
            status="active",
        )
    )
    db.add(
        DataQualityFlag(
            id=str(uuid4()),
            tenant_id=tenant_id,
            patient_id=patient_id,
            source_record_id=observation_source_id,
            resource_type="Observation",
            resource_internal_id=observation_id,
            flag_code="missing",
            field_path="code.coding",
            reason="Synthetic RLS test flag",
            source_refs=[f"observation-{suffix}"],
            policy_version="m5-rls-test",
        )
    )
    db.add(
        SourceFreshnessPolicy(
            id=str(uuid4()),
            tenant_id=tenant_id,
            source_system=f"synthetic-rls-{suffix}",
            resource_type="Observation",
            max_age_seconds=3600,
            policy_version="m5-rls-test",
            active=True,
            updated_by=f"tenant-admin-{suffix}",
        )
    )
    db.flush()
    return patient_id


@pytest.mark.skipif(
    engine.dialect.name != "postgresql", reason="PostgreSQL M5 RLS integration test"
)
def test_every_m5_table_hides_other_tenant_rows_and_rejects_cross_tenant_writes(
    tenant_id, other_tenant_id
):
    db = admin_session()
    try:
        foreign_patient_id = _seed_complete_m5_context(db, other_tenant_id, "b")
        _seed_complete_m5_context(db, tenant_id, "a")
        db.commit()
    finally:
        db.close()

    models = [
        ImportBatch,
        SourceRecord,
        Patient,
        Encounter,
        Observation,
        Medication,
        MedicationStatement,
        AllergyIntolerance,
        Condition,
        PatientAccessGrant,
        DataQualityFlag,
        SourceFreshnessPolicy,
    ]
    scoped = tenant_scoped_session(tenant_id)
    try:
        for model in models:
            visible_tenants = set(scoped.scalars(select(model.tenant_id)).all())
            assert visible_tenants == {tenant_id}, model.__tablename__
        hidden_patient = scoped.scalar(select(Patient.id).where(Patient.id == foreign_patient_id))
        assert hidden_patient is None

        denied_batch = ImportBatch(
            id=str(uuid4()),
            tenant_id=other_tenant_id,
            site_id=None,
            actor_sub="cross-tenant-attempt",
            source_system="synthetic-cross-tenant-attempt",
            import_format="json",
            schema_version="1.0",
            transform_version="m5-test",
            idempotency_key="cross-tenant-write",
            payload_sha256="c" * 64,
            status="completed",
            accepted_count=0,
            duplicate_count=0,
            rejected_count=0,
            correlation_id="cross-tenant-write",
        )
        scoped.add(denied_batch)
        with pytest.raises(DBAPIError):
            scoped.commit()
        scoped.rollback()
    finally:
        scoped.close()


@pytest.mark.skipif(
    engine.dialect.name != "postgresql", reason="PostgreSQL M6 RLS integration test"
)
def test_rule_pack_versions_have_forced_row_level_security():
    db = SessionLocal()
    try:
        enabled, forced = db.execute(
            text(
                "SELECT relrowsecurity, relforcerowsecurity "
                "FROM pg_class WHERE relname = 'rule_pack_versions'"
            )
        ).one()
        assert enabled is True
        assert forced is True
    finally:
        db.close()


@pytest.mark.skipif(
    engine.dialect.name != "postgresql", reason="PostgreSQL M6 RLS integration test"
)
def test_rule_pack_versions_are_tenant_isolated_and_reject_cross_tenant_writes(
    tenant_id, other_tenant_id
):
    admin = admin_session()
    try:
        admin.add_all(
            [
                RulePackVersion(
                    id=str(uuid4()),
                    tenant_id=tenant_id,
                    pack_id="synthetic.rls-pack",
                    version="0.1.0",
                    jurisdiction="XX",
                    care_pathway="synthetic-test-only",
                    state="draft",
                    manifest_sha256="a" * 64,
                    manifest_json={"synthetic": True},
                    created_by="synthetic-rls-test",
                ),
                RulePackVersion(
                    id=str(uuid4()),
                    tenant_id=other_tenant_id,
                    pack_id="synthetic.rls-pack",
                    version="0.1.0",
                    jurisdiction="XX",
                    care_pathway="synthetic-test-only",
                    state="draft",
                    manifest_sha256="b" * 64,
                    manifest_json={"synthetic": True},
                    created_by="synthetic-rls-test",
                ),
            ]
        )
        admin.commit()
    finally:
        admin.close()

    scoped = tenant_scoped_session(tenant_id)
    try:
        visible_tenants = set(scoped.scalars(select(RulePackVersion.tenant_id)).all())
        assert visible_tenants == {tenant_id}
        hidden = scoped.scalar(
            select(RulePackVersion.id).where(RulePackVersion.tenant_id == other_tenant_id)
        )
        assert hidden is None

        scoped.add(
            RulePackVersion(
                id=str(uuid4()),
                tenant_id=other_tenant_id,
                pack_id="synthetic.cross-tenant-attempt",
                version="0.1.0",
                jurisdiction="XX",
                care_pathway="synthetic-test-only",
                state="draft",
                manifest_sha256="c" * 64,
                manifest_json={"synthetic": True},
                created_by="cross-tenant-attempt",
            )
        )
        with pytest.raises(DBAPIError):
            scoped.commit()
        scoped.rollback()
    finally:
        scoped.close()


@pytest.mark.skipif(
    engine.dialect.name != "postgresql", reason="PostgreSQL privilege integration test"
)
def test_application_role_cannot_update_or_delete_rule_pack_versions():
    db = SessionLocal()
    try:
        can_update, can_delete = db.execute(
            text(
                "SELECT has_table_privilege(current_user, 'rule_pack_versions', 'UPDATE'), "
                "has_table_privilege(current_user, 'rule_pack_versions', 'DELETE')"
            )
        ).one()
        assert can_update is False
        assert can_delete is False
    finally:
        db.close()


@pytest.mark.skipif(
    engine.dialect.name != "postgresql", reason="PostgreSQL M6 workflow RLS integration test"
)
def test_rule_pack_workflow_events_have_forced_row_level_security():
    db = SessionLocal()
    try:
        enabled, forced = db.execute(
            text(
                "SELECT relrowsecurity, relforcerowsecurity "
                "FROM pg_class WHERE relname = 'rule_pack_workflow_events'"
            )
        ).one()
        assert enabled is True
        assert forced is True
    finally:
        db.close()


@pytest.mark.skipif(
    engine.dialect.name != "postgresql", reason="PostgreSQL M6 workflow RLS integration test"
)
def test_rule_pack_workflow_events_are_tenant_isolated_and_reject_cross_tenant_writes(
    tenant_id, other_tenant_id
):
    admin = admin_session()
    pack_ids = {tenant_id: str(uuid4()), other_tenant_id: str(uuid4())}
    try:
        for current_tenant, pack_id in pack_ids.items():
            admin.add(
                RulePackVersion(
                    id=pack_id,
                    tenant_id=current_tenant,
                    pack_id=f"synthetic.workflow-rls-{current_tenant[:8]}",
                    version="0.1.0",
                    jurisdiction="ZZ",
                    care_pathway="synthetic-only",
                    state="draft",
                    manifest_sha256="e" * 64,
                    manifest_json={"synthetic": True},
                    created_by="synthetic-test-author",
                )
            )
            admin.flush()
            admin.add(
                RulePackWorkflowEvent(
                    id=str(uuid4()),
                    tenant_id=current_tenant,
                    rule_pack_version_id=pack_id,
                    sequence_no=1,
                    event_type="submitted_for_review",
                    from_state="draft",
                    to_state="in_review",
                    manifest_sha256="e" * 64,
                    previous_event_sha256="0" * 64,
                    event_sha256="0" * 64,
                    actor_sub="synthetic-test-reviewer",
                )
            )
        admin.commit()
    finally:
        admin.close()

    scoped = tenant_scoped_session(tenant_id)
    try:
        visible_tenants = set(scoped.scalars(select(RulePackWorkflowEvent.tenant_id)).all())
        assert visible_tenants == {tenant_id}
        hidden = scoped.scalar(
            select(RulePackWorkflowEvent.id).where(
                RulePackWorkflowEvent.tenant_id == other_tenant_id
            )
        )
        assert hidden is None

        scoped.add(
            RulePackWorkflowEvent(
                id=str(uuid4()),
                tenant_id=other_tenant_id,
                rule_pack_version_id=pack_ids[other_tenant_id],
                sequence_no=2,
                event_type="approved",
                from_state="in_review",
                to_state="approved",
                manifest_sha256="e" * 64,
                previous_event_sha256="0" * 64,
                event_sha256="0" * 64,
                actor_sub="cross-tenant-attempt",
            )
        )
        with pytest.raises(DBAPIError):
            scoped.commit()
        scoped.rollback()
    finally:
        scoped.close()


@pytest.mark.skipif(
    engine.dialect.name != "postgresql", reason="PostgreSQL privilege integration test"
)
def test_application_role_cannot_update_or_delete_rule_pack_workflow_events():
    db = SessionLocal()
    try:
        can_select, can_insert, can_update, can_delete = db.execute(
            text(
                "SELECT "
                "has_table_privilege(current_user, 'rule_pack_workflow_events', 'SELECT'), "
                "has_table_privilege(current_user, 'rule_pack_workflow_events', 'INSERT'), "
                "has_table_privilege(current_user, 'rule_pack_workflow_events', 'UPDATE'), "
                "has_table_privilege(current_user, 'rule_pack_workflow_events', 'DELETE')"
            )
        ).one()
        assert can_select is True
        assert can_insert is True
        assert can_update is False
        assert can_delete is False
    finally:
        db.close()


@pytest.mark.skipif(
    engine.dialect.name != "postgresql", reason="PostgreSQL M7 RLS integration test"
)
def test_evidence_tables_have_forced_row_level_security():
    db = SessionLocal()
    try:
        for table in (
            "evidence_source_versions",
            "evidence_sections",
            "evidence_document_blobs",
            "evidence_source_workflow_events",
            "decision_runs",
            "ai_draft_reviews",
        ):
            enabled, forced = db.execute(
                text(
                    "SELECT relrowsecurity, relforcerowsecurity "
                    "FROM pg_class WHERE relname = :table_name"
                ),
                {"table_name": table},
            ).one()
            assert enabled is True, table
            assert forced is True, table
    finally:
        db.close()


@pytest.mark.skipif(
    engine.dialect.name != "postgresql", reason="PostgreSQL M7 privilege integration test"
)
def test_application_role_cannot_update_or_delete_evidence_tables():
    db = SessionLocal()
    try:
        for table in (
            "evidence_source_versions",
            "evidence_sections",
            "evidence_document_blobs",
            "evidence_source_workflow_events",
        ):
            can_update, can_delete = db.execute(
                text(
                    f"SELECT has_table_privilege(current_user, '{table}', 'UPDATE'), "
                    f"has_table_privilege(current_user, '{table}', 'DELETE')"
                )
            ).one()
            assert can_update is False, table
            assert can_delete is False, table
    finally:
        db.close()


@pytest.mark.skipif(
    engine.dialect.name != "postgresql", reason="PostgreSQL M7 RLS integration test"
)
def test_evidence_source_versions_are_tenant_isolated_and_reject_cross_tenant_writes(
    tenant_id, other_tenant_id
):
    db = admin_session()
    try:
        for current_tenant, suffix in ((tenant_id, "a"), (other_tenant_id, "b")):
            db.add(
                EvidenceSourceVersion(
                    id=str(uuid4()),
                    tenant_id=current_tenant,
                    source_id=f"synthetic.source-{suffix}",
                    version="1.0",
                    publisher="Synthetic",
                    title="Synthetic RLS fixture",
                    jurisdiction="ZZ",
                    language="en",
                    publication_date=date(2026, 11, 29),
                    effective_from=None,
                    effective_to=None,
                    review_due_date=date(2027, 1, 31),
                    licence="Fixture only",
                    source_locator="fixture://rls",
                    rights_state="unreviewed",
                    review_state="draft",
                    document_sha256=None,
                    manifest_sha256=suffix * 64,
                    manifest_json={"synthetic": True},
                    created_by="synthetic-test",
                )
            )
        db.commit()
    finally:
        db.close()

    scoped = tenant_scoped_session(tenant_id)
    try:
        visible = scoped.scalars(select(EvidenceSourceVersion.tenant_id)).all()
        assert set(visible) == {tenant_id}
        hidden = scoped.scalar(
            select(EvidenceSourceVersion.id).where(
                EvidenceSourceVersion.tenant_id == other_tenant_id
            )
        )
        assert hidden is None

        scoped.add(
            EvidenceSourceVersion(
                id=str(uuid4()),
                tenant_id=other_tenant_id,
                source_id="synthetic.cross-tenant-attempt",
                version="1.0",
                publisher="Synthetic",
                title="Cross-tenant attempt",
                jurisdiction="ZZ",
                language="en",
                publication_date=date(2026, 11, 29),
                effective_from=None,
                effective_to=None,
                review_due_date=date(2027, 1, 31),
                licence="Fixture only",
                source_locator="fixture://cross-tenant",
                rights_state="unreviewed",
                review_state="draft",
                document_sha256=None,
                manifest_sha256="c" * 64,
                manifest_json={"synthetic": True},
                created_by="cross-tenant-attempt",
            )
        )
        with pytest.raises(DBAPIError):
            scoped.commit()
        scoped.rollback()
    finally:
        scoped.close()


@pytest.mark.skipif(
    engine.dialect.name != "postgresql", reason="PostgreSQL M7 immutability integration test"
)
def test_evidence_source_versions_reject_update_and_delete(tenant_id):
    admin = admin_session()
    row_id = str(uuid4())
    try:
        admin.add(
            EvidenceSourceVersion(
                id=row_id,
                tenant_id=tenant_id,
                source_id="synthetic.immutable-evidence",
                version="1.0",
                publisher="Synthetic",
                title="Immutable fixture",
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
                manifest_sha256="d" * 64,
                manifest_json={"synthetic": True},
                created_by="synthetic-test",
            )
        )
        admin.commit()
        with pytest.raises(DBAPIError):
            admin.execute(
                update(EvidenceSourceVersion)
                .where(EvidenceSourceVersion.id == row_id)
                .values(review_state="approved")
            )
            admin.commit()
        admin.rollback()
        with pytest.raises(DBAPIError):
            admin.execute(delete(EvidenceSourceVersion).where(EvidenceSourceVersion.id == row_id))
            admin.commit()
        admin.rollback()
    finally:
        admin.close()


@pytest.mark.skipif(
    engine.dialect.name != "postgresql",
    reason="PostgreSQL M7 workflow event immutability integration test",
)
def test_evidence_source_workflow_events_reject_update_and_delete(tenant_id):
    admin = admin_session()
    source_id = str(uuid4())
    try:
        admin.add(
            EvidenceSourceVersion(
                id=source_id,
                tenant_id=tenant_id,
                source_id="synthetic.workflow-immutability",
                version="1.0",
                publisher="Synthetic",
                title="Workflow immutability fixture",
                jurisdiction="ZZ",
                language="en",
                publication_date=date(2026, 11, 29),
                effective_from=None,
                effective_to=None,
                review_due_date=date(2027, 1, 31),
                licence="Fixture only",
                source_locator="fixture://workflow-immutability",
                rights_state="unreviewed",
                review_state="draft",
                document_sha256=None,
                manifest_sha256="e" * 64,
                manifest_json={"synthetic": True},
                created_by="synthetic-test",
            )
        )
        admin.commit()
        event = append_source_workflow_event(
            admin,
            tenant_id=tenant_id,
            source_version_id=source_id,
            event_type="rights_cleared",
            state="rights_cleared",
            rights_state="cleared",
            actor_sub="synthetic-rights-reviewer",
            correlation_id="m7-workflow-immutability-test",
            evidence_reference="SYNTHETIC-ONLY",
            approval_sha256="f" * 64,
        )
        event_id = event.id
        admin.commit()
        with pytest.raises(DBAPIError):
            admin.execute(
                update(EvidenceSourceWorkflowEvent)
                .where(EvidenceSourceWorkflowEvent.id == event_id)
                .values(state="rights_rejected")
            )
            admin.commit()
        admin.rollback()
        with pytest.raises(DBAPIError):
            admin.execute(
                delete(EvidenceSourceWorkflowEvent).where(
                    EvidenceSourceWorkflowEvent.id == event_id
                )
            )
            admin.commit()
        admin.rollback()
    finally:
        admin.close()


def test_decision_runs_are_invisible_across_tenants_for_application_role(
    tenant_id, other_tenant_id
):
    """M12 item 15: the application role sees only its own tenant's decision runs."""
    from uuid import uuid4

    probe = tenant_scoped_session(tenant_id)
    dialect = probe.get_bind().dialect.name
    probe.close()
    if dialect != "postgresql":
        pytest.skip("PostgreSQL row-level security integration test")

    from sqlalchemy import select

    from app.ai_gateway.models import DecisionRun
    from app.evidence.models import utc_now

    run_id = str(uuid4())
    admin = admin_session()
    try:
        admin.add(
            DecisionRun(
                id=run_id,
                tenant_id=tenant_id,
                case_id="SYNTH-CASE-RLS",
                actor_sub="rls-test",
                request_id="rls-test-request",
                outcome="abstained",
                patient_context_snapshot_sha256="b" * 64,
                rule_results_status="blocked",
                evidence_refs=[],
                prompt_version="northstar-synthetic-draft-v1.1.0",
                verifier_version="northstar-verifier-v1.1.0",
                verification_status="not_run",
                verification_reasons=[],
                reason_codes=["rls_fixture"],
                draft_sha256="c" * 64,
                created_at=utc_now(),
            )
        )
        admin.commit()
    finally:
        admin.close()

    own = tenant_scoped_session(tenant_id)
    other = tenant_scoped_session(other_tenant_id)
    try:
        assert own.scalars(select(DecisionRun.id).where(DecisionRun.id == run_id)).all() == [run_id]
        assert other.scalars(select(DecisionRun.id).where(DecisionRun.id == run_id)).all() == []
    finally:
        own.close()
        other.close()


def test_ai_draft_reviews_are_invisible_across_tenants_for_application_role(
    tenant_id, other_tenant_id
):
    """M12 item 20: a clinician review is visible only to the tenant that recorded it."""
    from uuid import uuid4

    from sqlalchemy import select

    from app.ai_gateway.models import DecisionRun
    from app.ai_gateway.review import DraftReview
    from app.evidence.models import utc_now

    probe = tenant_scoped_session(tenant_id)
    dialect = probe.get_bind().dialect.name
    probe.close()
    if dialect != "postgresql":
        pytest.skip("PostgreSQL row-level security integration test")

    run_id = str(uuid4())
    review_id = str(uuid4())
    admin = admin_session()
    try:
        admin.add(
            DecisionRun(
                id=run_id,
                tenant_id=tenant_id,
                case_id="SYNTH-CASE-RLS-REVIEW",
                actor_sub="rls-test",
                request_id="rls-review-request",
                outcome="draft",
                patient_context_snapshot_sha256="d" * 64,
                rule_results_status="pass",
                evidence_refs=[],
                prompt_version="northstar-synthetic-draft-v1.1.0",
                verifier_version="northstar-verifier-v1.1.0",
                verification_status="passed",
                verification_reasons=[],
                reason_codes=[],
                draft_sha256="e" * 64,
                created_at=utc_now(),
            )
        )
        admin.flush()
        admin.add(
            DraftReview(
                id=review_id,
                tenant_id=tenant_id,
                run_id=run_id,
                reviewer_sub="rls-test",
                request_id="rls-review-request",
                decision="accepted",
                rationale="RLS fixture",
                reviewed_draft_sha256="e" * 64,
                edited_text_sha256=None,
                created_at=utc_now(),
            )
        )
        admin.commit()
    finally:
        admin.close()

    own = tenant_scoped_session(tenant_id)
    other = tenant_scoped_session(other_tenant_id)
    try:
        assert own.scalars(select(DraftReview.id).where(DraftReview.id == review_id)).all() == [
            review_id
        ]
        assert other.scalars(select(DraftReview.id).where(DraftReview.id == review_id)).all() == []
    finally:
        own.close()
        other.close()


@pytest.mark.skipif(
    engine.dialect.name != "postgresql", reason="PostgreSQL patient-context replay RLS test"
)
def test_patient_context_replays_have_forced_row_level_security():
    db = SessionLocal()
    try:
        enabled, forced = db.execute(
            text(
                "SELECT relrowsecurity, relforcerowsecurity "
                "FROM pg_class WHERE relname = 'patient_context_replays'"
            )
        ).one()
        assert enabled is True
        assert forced is True
    finally:
        db.close()


@pytest.mark.skipif(
    engine.dialect.name != "postgresql", reason="PostgreSQL patient-context replay RLS test"
)
def test_patient_context_replays_are_tenant_isolated(tenant_id, other_tenant_id):
    db = admin_session()
    try:
        first_patient_id = _seed_complete_m5_context(db, tenant_id, "replay-a")
        second_patient_id = _seed_complete_m5_context(db, other_tenant_id, "replay-b")
        first_encounter_id = db.scalar(
            select(Encounter.id).where(
                Encounter.tenant_id == tenant_id,
                Encounter.patient_id == first_patient_id,
            )
        )
        second_encounter_id = db.scalar(
            select(Encounter.id).where(
                Encounter.tenant_id == other_tenant_id,
                Encounter.patient_id == second_patient_id,
            )
        )
        for current_tenant, patient_id, encounter_id, suffix in (
            (tenant_id, first_patient_id, first_encounter_id, "a"),
            (other_tenant_id, second_patient_id, second_encounter_id, "b"),
        ):
            snapshot = {
                "schema_version": "northstar.synthetic-patient-context-replay.v1",
                "synthetic_only": True,
                "patient_id": patient_id,
                "encounter_id": encounter_id,
                "timeline": [],
            }
            snapshot_sha256 = hashlib.sha256(
                json.dumps(
                    snapshot, sort_keys=True, separators=(",", ":"), ensure_ascii=False
                ).encode("utf-8")
            ).hexdigest()
            db.add(
                PatientContextReplay(
                    id=str(uuid4()),
                    tenant_id=current_tenant,
                    patient_id=patient_id,
                    encounter_id=encounter_id,
                    actor_sub=f"replay-{suffix}",
                    request_id=f"replay-request-{suffix}",
                    scope="synthetic_nonclinical_encounter_context_replay",
                    snapshot_version="northstar.synthetic-patient-context-replay.v1",
                    snapshot_sha256=snapshot_sha256,
                    snapshot_json=snapshot,
                    resource_count=0,
                )
            )
        db.commit()
    finally:
        db.close()

    scoped = tenant_scoped_session(tenant_id)
    try:
        visible = scoped.scalars(select(PatientContextReplay)).all()
        assert len(visible) == 1
        assert visible[0].tenant_id == tenant_id
        assert visible[0].patient_id == first_patient_id
        denied_insert = PatientContextReplay(
            id=str(uuid4()),
            tenant_id=other_tenant_id,
            patient_id=second_patient_id,
            encounter_id=second_encounter_id,
            actor_sub="cross-tenant",
            request_id="cross-tenant-replay",
            scope="synthetic_nonclinical_encounter_context_replay",
            snapshot_version="northstar.synthetic-patient-context-replay.v1",
            snapshot_sha256="e" * 64,
            snapshot_json={"synthetic_only": True},
            resource_count=0,
        )
        scoped.add(denied_insert)
        with pytest.raises(DBAPIError):
            scoped.commit()
        scoped.rollback()
    finally:
        scoped.close()
