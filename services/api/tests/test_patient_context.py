from uuid import uuid4

import pytest
from sqlalchemy.exc import DBAPIError

from app.core.security import get_current_principal
from app.db.models import AuditEvent, UserMembership
from app.main import app
from app.patient_context.service import canonical_json, digest
from app.patient_context.models import (
    DataQualityFlag,
    ImportBatch,
    Patient,
    PatientAccessGrant,
    SourceFreshnessPolicy,
    SourceRecord,
)
from conftest import admin_session, principal_for


def _integration(tenant_id):
    return principal_for(tenant_id, {"integration_service"}, acr=None).model_copy(
        update={"purpose_of_use": "synthetic_development"}
    )


def _clinician(tenant_id, purpose="synthetic_development"):
    principal = principal_for(tenant_id, {"clinician"})
    return principal.model_copy(update={"purpose_of_use": purpose})


def _grant(tenant_id, patient_id):
    db = admin_session()
    try:
        db.add(
            PatientAccessGrant(
                id=str(uuid4()),
                tenant_id=tenant_id,
                patient_id=patient_id,
                site_id=None,
                subject="test-user-001",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()


def _envelope():
    return {
        "schema_version": "1.0",
        "source_system": "synthetic-fixture",
        "data_classification": "synthetic",
        "transform_version": "m5.1",
        "resources": [
            {
                "resource_type": "Observation",
                "source_record_id": "obs-1",
                "payload": {
                    "resourceType": "Observation",
                    "id": "obs-1",
                    "subject": {"reference": "Patient/p-1"},
                    "code": {"coding": [{"system": "urn:test", "code": "bp"}]},
                    "valueQuantity": {"value": 120, "unit": "mmHg"},
                    "effectiveDateTime": "2026-01-01",
                },
            },
            {
                "resource_type": "Patient",
                "source_record_id": "p-1",
                "payload": {
                    "resourceType": "Patient",
                    "id": "p-1",
                    "active": True,
                },
            },
        ],
    }


def test_import_json_patient_and_observation(client, tenant_id):
    db = admin_session()
    try:
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                subject="test-user-001",
                role="integration_service",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()
    app.dependency_overrides[get_current_principal] = lambda: _integration(tenant_id)
    response = client.post(
        "/api/v1/patient-context/imports/json",
        headers={"X-Tenant-ID": tenant_id, "Idempotency-Key": "batch-001"},
        json=_envelope(),
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["accepted_count"] == 2
    assert result["duplicate_count"] == 0


def test_import_requires_synthetic_purpose(client, tenant_id):
    db = admin_session()
    try:
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                subject="test-user-001",
                role="integration_service",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()
    app.dependency_overrides[get_current_principal] = lambda: principal_for(
        tenant_id, {"integration_service"}
    )
    response = client.post(
        "/api/v1/patient-context/imports/json",
        headers={"X-Tenant-ID": tenant_id, "Idempotency-Key": "batch-002"},
        json=_envelope(),
    )
    assert response.status_code == 403
    db = admin_session()
    try:
        denial = (
            db.query(AuditEvent)
            .filter(
                AuditEvent.tenant_id == tenant_id,
                AuditEvent.action == "patient_context.import.purpose_denied",
                AuditEvent.outcome == "denied",
            )
            .one()
        )
        assert denial.metadata_json == {}
    finally:
        db.close()


def test_import_idempotency_replay(client, tenant_id):
    db = admin_session()
    try:
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                subject="test-user-001",
                role="integration_service",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()
    app.dependency_overrides[get_current_principal] = lambda: _integration(tenant_id)
    headers = {"X-Tenant-ID": tenant_id, "Idempotency-Key": "batch-003"}
    first = client.post("/api/v1/patient-context/imports/json", headers=headers, json=_envelope())
    second = client.post("/api/v1/patient-context/imports/json", headers=headers, json=_envelope())
    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["replayed"] is True
    assert first.json()["batch_id"] == second.json()["batch_id"]


def test_patient_read_requires_explicit_grant(client, tenant_id):
    db = admin_session()
    try:
        from app.patient_context.models import ImportBatch, SourceRecord
        import uuid

        batch_id = str(uuid.uuid4())
        batch = ImportBatch(
            id=batch_id,
            tenant_id=tenant_id,
            site_id=None,
            actor_sub="integration",
            source_system="synthetic-fixture",
            import_format="json",
            schema_version="1.0",
            transform_version="m5.1",
            idempotency_key="fixture-read",
            payload_sha256="a" * 64,
            status="completed",
            accepted_count=0,
            duplicate_count=0,
            rejected_count=0,
            correlation_id="test",
        )
        db.add(batch)
        db.flush()
        source = SourceRecord(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            import_batch_id=batch_id,
            source_system="synthetic-fixture",
            source_resource_type="Patient",
            source_record_id="patient-read",
            source_version_id="v1",
            source_last_updated_at="2026-11-20T10:00:00+00:00",
            source_recorded_at="2026-11-20T10:05:00+00:00",
            effective_time="2026-11-20",
            payload_sha256="b" * 64,
            transform_version="m5.1",
            original_payload={"resourceType": "Patient", "id": "patient-read"},
        )
        db.add(source)
        db.flush()
        patient_id = str(uuid.uuid4())
        db.add(
            Patient(
                id=patient_id,
                tenant_id=tenant_id,
                site_id=None,
                source_system="synthetic-fixture",
                source_patient_id="patient-read",
                source_record_id=source.id,
                synthetic=True,
                resource_data={"resourceType": "Patient", "id": "patient-read"},
            )
        )
        db.commit()
    finally:
        db.close()
    app.dependency_overrides[get_current_principal] = lambda: _clinician(tenant_id)
    denied = client.get(
        f"/api/v1/patient-context/patients/{patient_id}",
        headers={"X-Tenant-ID": tenant_id},
    )
    assert denied.status_code == 404
    _grant(tenant_id, patient_id)
    allowed = client.get(
        f"/api/v1/patient-context/patients/{patient_id}",
        headers={"X-Tenant-ID": tenant_id},
    )
    assert allowed.status_code == 200
    assert allowed.json()["synthetic"] is True
    provenance = allowed.json()["provenance"]
    assert provenance["source_system"] == "synthetic-fixture"
    assert provenance["source_record_id_external"] == "patient-read"
    assert provenance["source_version_id"] == "v1"
    assert provenance["source_last_updated_at"] == "2026-11-20T10:00:00+00:00"
    assert provenance["source_recorded_at"] == "2026-11-20T10:05:00+00:00"
    assert provenance["effective_time"] == "2026-11-20"
    assert provenance["payload_sha256"] == "b" * 64
    assert provenance["transform_version"] == "m5.1"
    assert provenance["received_at"]
    assert provenance["import_batch_id"]


def test_fhir_bundle_rejects_transaction_and_external_reference():
    from app.patient_context.service import fhir_envelope
    from fastapi import HTTPException
    import pytest

    with pytest.raises(HTTPException):
        fhir_envelope({"resourceType": "Bundle", "type": "transaction", "entry": []}, "test")
    with pytest.raises(HTTPException):
        fhir_envelope(
            {
                "resourceType": "Bundle",
                "type": "collection",
                "entry": [
                    {
                        "resource": {
                            "resourceType": "Observation",
                            "id": "o-1",
                            "subject": {"reference": "https://outside.example/Patient/p-1"},
                        }
                    }
                ],
            },
            "test",
        )


def test_source_record_snapshots_reject_update_and_delete(tenant_id):
    db = admin_session()
    try:
        batch_id = str(uuid4())
        source_id = str(uuid4())
        db.add(
            ImportBatch(
                id=batch_id,
                tenant_id=tenant_id,
                site_id=None,
                actor_sub="synthetic-test",
                source_system="synthetic-immutability",
                import_format="json",
                schema_version="1.0",
                transform_version="m5-test",
                idempotency_key="immutable-source-test",
                payload_sha256="c" * 64,
                status="completed",
                accepted_count=1,
                duplicate_count=0,
                rejected_count=0,
                correlation_id="immutability-test",
            )
        )
        source = SourceRecord(
            id=source_id,
            tenant_id=tenant_id,
            import_batch_id=batch_id,
            source_system="synthetic-immutability",
            source_resource_type="Patient",
            source_record_id="immutable-patient",
            source_version_id="v1",
            payload_sha256="d" * 64,
            transform_version="m5-test",
            original_payload={"resourceType": "Patient", "id": "immutable-patient"},
        )
        db.add(source)
        db.commit()

        source.original_payload = {"resourceType": "Patient", "id": "tampered"}
        with pytest.raises(DBAPIError):
            db.commit()
        db.rollback()

        source = db.get(SourceRecord, source_id)
        assert source is not None
        db.delete(source)
        with pytest.raises(DBAPIError):
            db.commit()
        db.rollback()
    finally:
        db.close()


def test_idempotency_key_cannot_be_reused_for_different_payload(client, tenant_id):
    db = admin_session()
    try:
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                subject="test-user-001",
                role="integration_service",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()

    app.dependency_overrides[get_current_principal] = lambda: _integration(tenant_id)
    headers = {"X-Tenant-ID": tenant_id, "Idempotency-Key": "batch-conflict"}
    first = client.post("/api/v1/patient-context/imports/json", headers=headers, json=_envelope())
    changed = _envelope()
    changed["resources"][1]["payload"]["active"] = False
    second = client.post("/api/v1/patient-context/imports/json", headers=headers, json=changed)
    assert first.status_code == 200
    assert second.status_code == 409


def test_conflicting_observations_are_flagged_without_selecting_a_winner(client, tenant_id):
    db = admin_session()
    try:
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                subject="test-user-001",
                role="integration_service",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()

    app.dependency_overrides[get_current_principal] = lambda: _integration(tenant_id)
    headers = {"X-Tenant-ID": tenant_id, "Idempotency-Key": "conflict-first"}
    first = _envelope()
    first["resources"][0]["payload"]["effectiveDateTime"] = "2026-11-28T10:00:00+00:00"
    first_response = client.post(
        "/api/v1/patient-context/imports/json", headers=headers, json=first
    )
    assert first_response.status_code == 200

    second = {
        **first,
        "resources": [
            {
                **first["resources"][0],
                "source_record_id": "obs-2",
                "payload": {
                    **first["resources"][0]["payload"],
                    "id": "obs-2",
                    "valueQuantity": {"value": 135, "unit": "mmHg"},
                },
            },
            first["resources"][1],
        ],
    }
    second_response = client.post(
        "/api/v1/patient-context/imports/json",
        headers={"X-Tenant-ID": tenant_id, "Idempotency-Key": "conflict-second"},
        json=second,
    )
    assert second_response.status_code == 200
    db = admin_session()
    try:
        flags = (
            db.query(DataQualityFlag)
            .filter(
                DataQualityFlag.tenant_id == tenant_id,
                DataQualityFlag.flag_code == "conflict",
            )
            .all()
        )
        assert len(flags) >= 2
    finally:
        db.close()


def test_source_specific_freshness_policy_flags_stale_observation(client, tenant_id):
    db = admin_session()
    try:
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                subject="test-user-001",
                role="integration_service",
                status="active",
            )
        )
        db.add(
            SourceFreshnessPolicy(
                id=str(uuid4()),
                tenant_id=tenant_id,
                source_system="synthetic-fixture",
                resource_type="Observation",
                max_age_seconds=60,
                policy_version="test-freshness-v1",
                active=True,
                updated_by="test-admin",
            )
        )
        db.commit()
    finally:
        db.close()

    app.dependency_overrides[get_current_principal] = lambda: _integration(tenant_id)
    envelope = _envelope()
    envelope["resources"][0]["payload"]["effectiveDateTime"] = "2020-01-01T10:00:00+00:00"
    response = client.post(
        "/api/v1/patient-context/imports/json",
        headers={"X-Tenant-ID": tenant_id, "Idempotency-Key": "stale-observation"},
        json=envelope,
    )
    assert response.status_code == 200
    db = admin_session()
    try:
        stale = (
            db.query(DataQualityFlag)
            .filter(
                DataQualityFlag.tenant_id == tenant_id,
                DataQualityFlag.flag_code == "stale",
            )
            .all()
        )
        assert len(stale) == 1
        assert stale[0].policy_version == "test-freshness-v1"
    finally:
        db.close()


def test_tenant_admin_can_create_and_revoke_patient_grant(client, tenant_id):
    db = admin_session()
    try:
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                subject="test-user-001",
                role="tenant_admin",
                status="active",
            )
        )
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                subject="clinician-target",
                role="clinician",
                status="active",
            )
        )
        batch_id = str(uuid4())
        db.add(
            ImportBatch(
                id=batch_id,
                tenant_id=tenant_id,
                site_id=None,
                actor_sub="integration",
                source_system="synthetic-grant-test",
                import_format="json",
                schema_version="1.0",
                transform_version="m5-test",
                idempotency_key="grant-fixture",
                payload_sha256="e" * 64,
                status="completed",
                accepted_count=1,
                duplicate_count=0,
                rejected_count=0,
                correlation_id="grant-test",
            )
        )
        db.flush()
        source = SourceRecord(
            id=str(uuid4()),
            tenant_id=tenant_id,
            import_batch_id=batch_id,
            source_system="synthetic-grant-test",
            source_resource_type="Patient",
            source_record_id="grant-patient",
            source_version_id="v1",
            payload_sha256="f" * 64,
            transform_version="m5-test",
            original_payload={"resourceType": "Patient", "id": "grant-patient"},
        )
        db.add(source)
        db.flush()
        patient_id = str(uuid4())
        db.add(
            Patient(
                id=patient_id,
                tenant_id=tenant_id,
                site_id=None,
                source_system="synthetic-grant-test",
                source_patient_id="grant-patient",
                source_record_id=source.id,
                synthetic=True,
                resource_data={"resourceType": "Patient", "id": "grant-patient"},
            )
        )
        db.commit()
    finally:
        db.close()

    app.dependency_overrides[get_current_principal] = lambda: principal_for(
        tenant_id, {"tenant_admin"}
    ).model_copy(update={"purpose_of_use": "synthetic_development"})
    headers = {"X-Tenant-ID": tenant_id}
    created = client.post(
        f"/api/v1/patient-context/patients/{patient_id}/access-grants",
        headers=headers,
        json={"subject": "clinician-target"},
    )
    assert created.status_code == 200, created.text
    grant_id = created.json()["grant_id"]

    revoked = client.delete(
        f"/api/v1/patient-context/access-grants/{grant_id}",
        headers=headers,
    )
    assert revoked.status_code == 200, revoked.text
    assert revoked.json()["status"] == "revoked"


def test_tenant_admin_can_configure_source_freshness_policy(client, tenant_id):
    db = admin_session()
    try:
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                subject="test-user-001",
                role="tenant_admin",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()

    app.dependency_overrides[get_current_principal] = lambda: principal_for(
        tenant_id, {"tenant_admin"}
    ).model_copy(update={"purpose_of_use": "synthetic_development"})
    response = client.put(
        "/api/v1/patient-context/policies/freshness",
        headers={"X-Tenant-ID": tenant_id},
        json={
            "source_system": "synthetic-fixture",
            "resource_type": "Observation",
            "max_age_seconds": 3600,
            "policy_version": "test-policy-v1",
            "active": True,
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["max_age_seconds"] == 3600


def test_fhir_r4_bundle_round_trips_all_supported_resource_types(client, tenant_id):
    from app.patient_context.models import (
        AllergyIntolerance,
        Condition,
        Encounter,
        Medication,
        MedicationStatement,
        Observation,
    )

    db = admin_session()
    try:
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                subject="test-user-001",
                role="integration_service",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()

    app.dependency_overrides[get_current_principal] = lambda: _integration(tenant_id)
    last_updated = "2026-11-01T10:00:00+00:00"
    bundle = {
        "resourceType": "Bundle",
        "type": "collection",
        "entry": [
            {
                "resource": {
                    "resourceType": "Patient",
                    "id": "fhir-p1",
                    "meta": {"versionId": "p1-v1", "lastUpdated": last_updated},
                }
            },
            {
                "resource": {
                    "resourceType": "Encounter",
                    "id": "fhir-e1",
                    "meta": {"versionId": "e1-v1", "lastUpdated": last_updated},
                    "status": "finished",
                    "subject": {"reference": "Patient/fhir-p1"},
                    "period": {"start": last_updated},
                }
            },
            {
                "resource": {
                    "resourceType": "Observation",
                    "id": "fhir-o1",
                    "meta": {"versionId": "o1-v1", "lastUpdated": last_updated},
                    "status": "final",
                    "subject": {"reference": "Patient/fhir-p1"},
                    "encounter": {"reference": "Encounter/fhir-e1"},
                    "code": {"coding": [{"system": "urn:test", "code": "bp"}]},
                    "valueQuantity": {"value": 120, "unit": "mmHg"},
                    "effectivePeriod": {
                        "start": last_updated,
                        "end": "2026-11-01T10:15:00+00:00",
                    },
                    "issued": last_updated,
                }
            },
            {
                "resource": {
                    "resourceType": "Medication",
                    "id": "fhir-med-product",
                    "meta": {"versionId": "med-v1", "lastUpdated": last_updated},
                    "code": {"coding": [{"system": "urn:test", "code": "product-1"}]},
                }
            },
            {
                "resource": {
                    "resourceType": "MedicationStatement",
                    "id": "fhir-m1",
                    "meta": {"versionId": "ms-v1", "lastUpdated": last_updated},
                    "status": "active",
                    "dateAsserted": last_updated,
                    "subject": {"reference": "Patient/fhir-p1"},
                    "context": {"reference": "Encounter/fhir-e1"},
                    "medicationReference": {"reference": "Medication/fhir-med-product"},
                }
            },
            {
                "resource": {
                    "resourceType": "AllergyIntolerance",
                    "id": "fhir-a1",
                    "meta": {"versionId": "a1-v1", "lastUpdated": last_updated},
                    "recordedDate": last_updated,
                    "patient": {"reference": "Patient/fhir-p1"},
                    "code": {"coding": [{"system": "urn:test", "code": "allergy-1"}]},
                }
            },
            {
                "resource": {
                    "resourceType": "Condition",
                    "id": "fhir-c1",
                    "meta": {"versionId": "c1-v1", "lastUpdated": last_updated},
                    "recordedDate": last_updated,
                    "subject": {"reference": "Patient/fhir-p1"},
                    "encounter": {"reference": "Encounter/fhir-e1"},
                    "code": {"coding": [{"system": "urn:test", "code": "condition-1"}]},
                }
            },
        ],
    }
    response = client.post(
        "/api/v1/patient-context/imports/fhir-r4?source_system=synthetic-fhir",
        headers={"X-Tenant-ID": tenant_id, "Idempotency-Key": "fhir-seven-resource-bundle"},
        json=bundle,
    )
    assert response.status_code == 200, response.text
    assert response.json()["accepted_count"] == 7

    db = admin_session()
    try:
        assert db.query(Patient).filter(Patient.tenant_id == tenant_id).count() == 1
        assert db.query(Encounter).filter(Encounter.tenant_id == tenant_id).count() == 1
        assert db.query(Medication).filter(Medication.tenant_id == tenant_id).count() == 1
        assert db.query(Observation).filter(Observation.tenant_id == tenant_id).count() == 1
        assert (
            db.query(MedicationStatement).filter(MedicationStatement.tenant_id == tenant_id).count()
            == 1
        )
        assert (
            db.query(AllergyIntolerance).filter(AllergyIntolerance.tenant_id == tenant_id).count()
            == 1
        )
        assert db.query(Condition).filter(Condition.tenant_id == tenant_id).count() == 1

        observation = db.query(Observation).filter(Observation.tenant_id == tenant_id).one()
        condition = db.query(Condition).filter(Condition.tenant_id == tenant_id).one()
        assert observation.encounter_id is not None
        assert condition.encounter_id == observation.encounter_id
        medication_statement = (
            db.query(MedicationStatement).filter(MedicationStatement.tenant_id == tenant_id).one()
        )
        assert medication_statement.medication_id is not None

        source_records = (
            db.query(SourceRecord)
            .filter(
                SourceRecord.tenant_id == tenant_id,
                SourceRecord.source_system == "synthetic-fhir",
            )
            .all()
        )
        assert len(source_records) == 7
        by_source = {
            (row.source_resource_type, row.source_record_id): row for row in source_records
        }
        for entry in bundle["entry"]:
            resource = entry["resource"]
            record = by_source[(resource["resourceType"], resource["id"])]
            assert record.source_version_id == resource["meta"]["versionId"]
            assert record.source_last_updated_at == last_updated
            assert record.payload_sha256 == digest(resource)
            assert record.original_payload == resource
            assert record.transform_version == "m5.1"
            assert record.received_at is not None

        observation_source = by_source[("Observation", "fhir-o1")]
        assert observation_source.effective_time == canonical_json(
            {"start": last_updated, "end": "2026-11-01T10:15:00+00:00"}
        ).decode("utf-8")
        assert observation.effective_at == observation_source.effective_time
        assert by_source[("MedicationStatement", "fhir-m1")].source_recorded_at == last_updated
        assert by_source[("AllergyIntolerance", "fhir-a1")].source_recorded_at == last_updated
        assert by_source[("Condition", "fhir-c1")].source_recorded_at == last_updated

        patient = db.query(Patient).filter(Patient.tenant_id == tenant_id).one()
        patient_id = patient.id
        db.add(
            PatientAccessGrant(
                id=str(uuid4()),
                tenant_id=tenant_id,
                patient_id=patient_id,
                site_id=None,
                subject="test-user-001",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()

    app.dependency_overrides[get_current_principal] = lambda: _clinician(tenant_id)
    timeline = client.get(
        f"/api/v1/patient-context/patients/{patient_id}/timeline",
        headers={"X-Tenant-ID": tenant_id},
    )
    assert timeline.status_code == 200, timeline.text
    items = timeline.json()["items"]
    assert {item["resource_type"] for item in items} == {
        "Encounter",
        "Observation",
        "MedicationStatement",
        "AllergyIntolerance",
        "Condition",
    }
    assert len(items) == 5
    for item in items:
        provenance = item["provenance"]
        assert provenance["source_record_id"]
        assert provenance["source_record_id_external"]
        assert provenance["source_version_id"]
        assert provenance["source_last_updated_at"] == last_updated
        assert provenance["payload_sha256"]
        assert provenance["transform_version"] == "m5.1"
        assert provenance["received_at"]
        assert provenance["import_batch_id"]
    observation_timeline_item = next(
        item for item in items if item["resource_type"] == "Observation"
    )
    assert observation_timeline_item["provenance"]["effective_time"] == canonical_json(
        {"start": last_updated, "end": "2026-11-01T10:15:00+00:00"}
    ).decode("utf-8")


def test_csv_import_surfaces_unmapped_columns(client, tenant_id):
    db = admin_session()
    try:
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                subject="test-user-001",
                role="integration_service",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()

    app.dependency_overrides[get_current_principal] = lambda: _integration(tenant_id)
    csv_row = {
        "source_record_id": "p-csv",
        "active": "true",
        "unexpected_column": "extra",
    }
    response = client.post(
        "/api/v1/patient-context/imports/csv/Patient?source_system=synthetic-csv",
        headers={
            "X-Tenant-ID": tenant_id,
            "Idempotency-Key": "csv-unmapped-test",
            "Content-Type": "text/csv",
        },
        content="source_record_id,active,unexpected_column\np-csv,true,extra\n",
    )
    assert response.status_code == 200, response.text
    db = admin_session()
    try:
        flags = (
            db.query(DataQualityFlag)
            .filter(
                DataQualityFlag.tenant_id == tenant_id,
                DataQualityFlag.flag_code == "unmapped",
            )
            .all()
        )
        assert len(flags) == 1
        assert "unexpected_column" in flags[0].reason
        source = (
            db.query(SourceRecord)
            .filter(
                SourceRecord.tenant_id == tenant_id,
                SourceRecord.source_system == "synthetic-csv",
                SourceRecord.source_resource_type == "Patient",
                SourceRecord.source_record_id == "p-csv",
            )
            .one()
        )
        assert source.original_payload == csv_row
        assert source.payload_sha256 == digest(csv_row)
        assert source.transform_version == "m5.1"
        assert source.received_at is not None
        assert source.import_batch_id
    finally:
        db.close()


def test_changed_source_version_is_preserved_without_overwriting_projection(client, tenant_id):
    db = admin_session()
    try:
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                subject="test-user-001",
                role="integration_service",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()

    app.dependency_overrides[get_current_principal] = lambda: _integration(tenant_id)
    headers = {"X-Tenant-ID": tenant_id, "Idempotency-Key": "version-first"}
    first = client.post("/api/v1/patient-context/imports/json", headers=headers, json=_envelope())
    assert first.status_code == 200

    changed = _envelope()
    changed["resources"][1]["payload"]["active"] = False
    second = client.post(
        "/api/v1/patient-context/imports/json",
        headers={"X-Tenant-ID": tenant_id, "Idempotency-Key": "version-second"},
        json=changed,
    )
    assert second.status_code == 200

    db = admin_session()
    try:
        patient = (
            db.query(Patient)
            .filter(
                Patient.tenant_id == tenant_id,
                Patient.source_patient_id == "p-1",
            )
            .one()
        )
        assert patient.resource_data["active"] is True
        snapshots = (
            db.query(SourceRecord)
            .filter(
                SourceRecord.tenant_id == tenant_id,
                SourceRecord.source_resource_type == "Patient",
                SourceRecord.source_record_id == "p-1",
            )
            .count()
        )
        assert snapshots == 2
        flags = (
            db.query(DataQualityFlag)
            .filter(
                DataQualityFlag.tenant_id == tenant_id,
                DataQualityFlag.flag_code == "conflict",
                DataQualityFlag.source_record_id != patient.source_record_id,
            )
            .count()
        )
        assert flags == 1
    finally:
        db.close()


def test_failed_import_is_audited_without_payload_content(client, tenant_id):
    db = admin_session()
    try:
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                subject="test-user-001",
                role="integration_service",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()

    app.dependency_overrides[get_current_principal] = lambda: _integration(tenant_id)
    invalid = _envelope()
    invalid["schema_version"] = "9.9"  # unsupported schema makes the whole import fail
    response = client.post(
        "/api/v1/patient-context/imports/json",
        headers={"X-Tenant-ID": tenant_id, "Idempotency-Key": "failed-import-audit"},
        json=invalid,
    )
    assert response.status_code == 422
    db = admin_session()
    try:
        assert (
            db.query(ImportBatch)
            .filter(
                ImportBatch.tenant_id == tenant_id,
                ImportBatch.idempotency_key == "failed-import-audit",
            )
            .count()
            == 0
        )
        assert (
            db.query(SourceRecord)
            .filter(
                SourceRecord.tenant_id == tenant_id,
                SourceRecord.source_system == "synthetic-fixture",
            )
            .count()
            == 0
        )
        event = (
            db.query(AuditEvent)
            .filter(
                AuditEvent.tenant_id == tenant_id,
                AuditEvent.action == "patient_context.import",
                AuditEvent.outcome == "denied",
            )
            .one()
        )
        assert event.resource_id is None
        assert event.metadata_json == {}
    finally:
        db.close()


def test_wrong_m5_role_is_audited_without_importing_payload(client, tenant_id):
    app.dependency_overrides[get_current_principal] = lambda: _clinician(tenant_id)
    response = client.post(
        "/api/v1/patient-context/imports/json",
        headers={"X-Tenant-ID": tenant_id, "Idempotency-Key": "wrong-role"},
        json=_envelope(),
    )
    assert response.status_code == 403
    db = admin_session()
    try:
        event = (
            db.query(AuditEvent)
            .filter(
                AuditEvent.tenant_id == tenant_id,
                AuditEvent.action == "patient_context.authorization.denied",
                AuditEvent.outcome == "denied",
            )
            .one()
        )
        assert event.metadata_json == {}
        assert (
            db.query(ImportBatch)
            .filter(
                ImportBatch.tenant_id == tenant_id,
                ImportBatch.idempotency_key == "wrong-role",
            )
            .count()
            == 0
        )
    finally:
        db.close()


def test_malformed_import_formats_are_audited_without_payload_content(client, tenant_id):
    db = admin_session()
    try:
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                subject="test-user-001",
                role="integration_service",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()
    app.dependency_overrides[get_current_principal] = lambda: _integration(tenant_id)

    fhir_response = client.post(
        "/api/v1/patient-context/imports/fhir-r4?source_system=synthetic-fhir",
        headers={"X-Tenant-ID": tenant_id, "Idempotency-Key": "bad-fhir"},
        json={"resourceType": "Bundle", "type": "transaction", "entry": []},
    )
    csv_response = client.post(
        "/api/v1/patient-context/imports/csv/Patient?source_system=synthetic-csv",
        headers={
            "X-Tenant-ID": tenant_id,
            "Idempotency-Key": "bad-csv",
            "Content-Type": "text/csv",
        },
        content="active\ntrue\n",
    )
    json_response = client.post(
        "/api/v1/patient-context/imports/json",
        headers={"X-Tenant-ID": tenant_id, "Idempotency-Key": "bad-json"},
        json={
            "source_system": "synthetic-fixture",
            "data_classification": "synthetic",
            "transform_version": "m5.1",
            "resources": [],
        },
    )
    assert fhir_response.status_code == 422
    assert csv_response.status_code == 422
    assert json_response.status_code == 422
    db = admin_session()
    try:
        events = (
            db.query(AuditEvent)
            .filter(
                AuditEvent.tenant_id == tenant_id,
                AuditEvent.action == "patient_context.import",
                AuditEvent.outcome == "denied",
            )
            .all()
        )
        assert len(events) == 3
        assert all(event.resource_id is None and event.metadata_json == {} for event in events)
    finally:
        db.close()


def test_observation_technical_missing_and_implausible_flags(client, tenant_id):
    db = admin_session()
    try:
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                subject="test-user-001",
                role="integration_service",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()
    app.dependency_overrides[get_current_principal] = lambda: _integration(tenant_id)
    envelope = _envelope()
    observation = envelope["resources"][0]["payload"]
    observation.pop("code")
    observation["valueQuantity"] = {"value": "not-a-number"}
    observation["effectiveDateTime"] = "2035-02-03T10:00:00"
    response = client.post(
        "/api/v1/patient-context/imports/json",
        headers={"X-Tenant-ID": tenant_id, "Idempotency-Key": "technical-quality"},
        json=envelope,
    )
    assert response.status_code == 200, response.text
    db = admin_session()
    try:
        flags = (
            db.query(DataQualityFlag)
            .filter(
                DataQualityFlag.tenant_id == tenant_id,
                DataQualityFlag.resource_type == "Observation",
            )
            .all()
        )
        codes = {(flag.flag_code, flag.field_path) for flag in flags}
        assert ("missing", "code.coding") in codes
        assert ("implausible", "valueQuantity.value") in codes
        assert ("implausible", "effective[x]") in codes
    finally:
        db.close()


def test_patient_identity_and_read_cannot_cross_site_scope(client, tenant_id):
    from app.db.models import Site

    site_a, site_b = str(uuid4()), str(uuid4())
    db = admin_session()
    try:
        db.add_all(
            [
                Site(id=site_a, tenant_id=tenant_id, name="Synthetic Site A", status="active"),
                Site(id=site_b, tenant_id=tenant_id, name="Synthetic Site B", status="active"),
                UserMembership(
                    id=str(uuid4()),
                    tenant_id=tenant_id,
                    site_id=None,
                    subject="test-user-001",
                    role="integration_service",
                    status="active",
                ),
            ]
        )
        db.commit()
    finally:
        db.close()
    principal = _integration(tenant_id).model_copy(update={"site_ids": frozenset({site_a, site_b})})
    app.dependency_overrides[get_current_principal] = lambda: principal
    first = client.post(
        "/api/v1/patient-context/imports/json",
        headers={
            "X-Tenant-ID": tenant_id,
            "X-Site-ID": site_a,
            "Idempotency-Key": "site-a-first",
        },
        json=_envelope(),
    )
    assert first.status_code == 200, first.text
    changed = _envelope()
    changed["resources"][1]["payload"]["active"] = False
    second = client.post(
        "/api/v1/patient-context/imports/json",
        headers={
            "X-Tenant-ID": tenant_id,
            "X-Site-ID": site_b,
            "Idempotency-Key": "site-b-reimport",
        },
        json=changed,
    )
    assert second.status_code == 409
    db = admin_session()
    try:
        patient = (
            db.query(Patient)
            .filter(
                Patient.tenant_id == tenant_id,
                Patient.source_system == "synthetic-fixture",
                Patient.source_patient_id == "p-1",
            )
            .one()
        )
        assert patient.site_id == site_a
        assert (
            db.query(DataQualityFlag)
            .filter(
                DataQualityFlag.tenant_id == tenant_id,
                DataQualityFlag.flag_code == "conflict",
            )
            .count()
            == 0
        )
        patient_id = patient.id
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=site_b,
                subject="test-user-001",
                role="clinician",
                status="active",
            )
        )
        db.add(
            PatientAccessGrant(
                id=str(uuid4()),
                tenant_id=tenant_id,
                patient_id=patient_id,
                site_id=site_a,
                subject="test-user-001",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()

    site_b_clinician = principal_for(tenant_id, {"clinician"}, site_ids={site_b}).model_copy(
        update={"purpose_of_use": "synthetic_development"}
    )
    app.dependency_overrides[get_current_principal] = lambda: site_b_clinician
    cross_site_read = client.get(
        f"/api/v1/patient-context/patients/{patient_id}",
        headers={"X-Tenant-ID": tenant_id, "X-Site-ID": site_b},
    )
    assert cross_site_read.status_code == 404
    assert patient_id not in cross_site_read.text
    db = admin_session()
    try:
        denied = (
            db.query(AuditEvent)
            .filter(
                AuditEvent.tenant_id == tenant_id,
                AuditEvent.action == "patient_context.read",
                AuditEvent.resource_id == patient_id,
                AuditEvent.outcome == "denied",
            )
            .one()
        )
        assert denied.metadata_json == {}
    finally:
        db.close()


def test_tenant_scoped_patient_read_hides_other_tenant_record(client, tenant_id, other_tenant_id):
    db = admin_session()
    try:
        batch_id = str(uuid4())
        source_id = str(uuid4())
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=other_tenant_id,
                site_id=None,
                subject="test-user-001",
                role="clinician",
                status="active",
            )
        )
        db.add(
            ImportBatch(
                id=batch_id,
                tenant_id=other_tenant_id,
                site_id=None,
                actor_sub="integration",
                source_system="other-tenant-source",
                import_format="json",
                schema_version="1.0",
                transform_version="m5-test",
                idempotency_key="other-tenant-patient",
                payload_sha256="1" * 64,
                status="completed",
                accepted_count=1,
                duplicate_count=0,
                rejected_count=0,
                correlation_id="tenant-isolation-test",
            )
        )
        db.flush()
        source = SourceRecord(
            id=source_id,
            tenant_id=other_tenant_id,
            import_batch_id=batch_id,
            source_system="other-tenant-source",
            source_resource_type="Patient",
            source_record_id="foreign-patient",
            source_version_id="v1",
            payload_sha256="2" * 64,
            transform_version="m5-test",
            original_payload={"resourceType": "Patient", "id": "foreign-patient"},
        )
        db.add(source)
        db.flush()
        foreign_patient_id = str(uuid4())
        db.add(
            Patient(
                id=foreign_patient_id,
                tenant_id=other_tenant_id,
                site_id=None,
                source_system="other-tenant-source",
                source_patient_id="foreign-patient",
                source_record_id=source_id,
                synthetic=True,
                resource_data={"resourceType": "Patient", "id": "foreign-patient"},
            )
        )
        db.add(
            PatientAccessGrant(
                id=str(uuid4()),
                tenant_id=other_tenant_id,
                patient_id=foreign_patient_id,
                site_id=None,
                subject="test-user-001",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()

    app.dependency_overrides[get_current_principal] = lambda: _clinician(tenant_id)
    response = client.get(
        f"/api/v1/patient-context/patients/{foreign_patient_id}",
        headers={"X-Tenant-ID": tenant_id},
    )
    assert response.status_code == 404
    assert "foreign-patient" not in response.text


def test_site_admin_cannot_set_tenant_wide_freshness_policy(client, tenant_id):
    from app.db.models import Site

    site_id = str(uuid4())
    db = admin_session()
    try:
        db.add(Site(id=site_id, tenant_id=tenant_id, name="Synthetic Site", status="active"))
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=site_id,
                subject="test-user-001",
                role="tenant_admin",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()

    principal = principal_for(tenant_id, {"tenant_admin"}, site_ids={site_id}).model_copy(
        update={"purpose_of_use": "synthetic_development"}
    )
    app.dependency_overrides[get_current_principal] = lambda: principal
    response = client.put(
        "/api/v1/patient-context/policies/freshness",
        headers={"X-Tenant-ID": tenant_id, "X-Site-ID": site_id},
        json={
            "source_system": "synthetic-fixture",
            "resource_type": "Observation",
            "max_age_seconds": 3600,
            "policy_version": "site-admin-attempt",
            "active": True,
        },
    )
    assert response.status_code == 403
    db = admin_session()
    try:
        assert (
            db.query(SourceFreshnessPolicy)
            .filter(SourceFreshnessPolicy.tenant_id == tenant_id)
            .count()
            == 0
        )
        event = (
            db.query(AuditEvent)
            .filter(
                AuditEvent.tenant_id == tenant_id,
                AuditEvent.action == "patient_context.freshness_policy.authorization_denied",
                AuditEvent.outcome == "denied",
            )
            .one()
        )
        assert event.metadata_json == {}
    finally:
        db.close()


def test_patient_access_grant_rejects_clinician_outside_patient_site(client, tenant_id):
    from app.db.models import Site

    site_id = str(uuid4())
    db = admin_session()
    try:
        db.add(Site(id=site_id, tenant_id=tenant_id, name="Synthetic Site", status="active"))
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=site_id,
                subject="test-user-001",
                role="tenant_admin",
                status="active",
            )
        )
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                subject="clinician-target",
                role="clinician",
                status="active",
            )
        )
        batch_id = str(uuid4())
        db.add(
            ImportBatch(
                id=batch_id,
                tenant_id=tenant_id,
                site_id=site_id,
                actor_sub="synthetic-import",
                source_system="site-grant-fixture",
                import_format="json",
                schema_version="1.0",
                transform_version="m5-test",
                idempotency_key="site-grant-fixture",
                payload_sha256="3" * 64,
                status="completed",
                accepted_count=1,
                duplicate_count=0,
                rejected_count=0,
                correlation_id="site-grant-fixture",
            )
        )
        db.flush()
        source = SourceRecord(
            id=str(uuid4()),
            tenant_id=tenant_id,
            import_batch_id=batch_id,
            source_system="site-grant-fixture",
            source_resource_type="Patient",
            source_record_id="site-patient",
            source_version_id="v1",
            payload_sha256="4" * 64,
            transform_version="m5-test",
            original_payload={"resourceType": "Patient", "id": "site-patient"},
        )
        db.add(source)
        db.flush()
        patient_id = str(uuid4())
        db.add(
            Patient(
                id=patient_id,
                tenant_id=tenant_id,
                site_id=site_id,
                source_system="site-grant-fixture",
                source_patient_id="site-patient",
                source_record_id=source.id,
                synthetic=True,
                resource_data={"resourceType": "Patient", "id": "site-patient"},
            )
        )
        db.commit()
    finally:
        db.close()

    principal = principal_for(tenant_id, {"tenant_admin"}, site_ids={site_id}).model_copy(
        update={"purpose_of_use": "synthetic_development"}
    )
    app.dependency_overrides[get_current_principal] = lambda: principal
    response = client.post(
        f"/api/v1/patient-context/patients/{patient_id}/access-grants",
        headers={"X-Tenant-ID": tenant_id, "X-Site-ID": site_id},
        json={"subject": "clinician-target"},
    )
    assert response.status_code == 422
    db = admin_session()
    try:
        assert (
            db.query(PatientAccessGrant)
            .filter(
                PatientAccessGrant.tenant_id == tenant_id,
                PatientAccessGrant.patient_id == patient_id,
            )
            .count()
            == 0
        )
        event = (
            db.query(AuditEvent)
            .filter(
                AuditEvent.tenant_id == tenant_id,
                AuditEvent.action == "patient_context.access_grant.target_membership_denied",
                AuditEvent.outcome == "denied",
            )
            .one()
        )
        assert event.metadata_json == {}
    finally:
        db.close()


def test_import_rejection_fails_closed_when_audit_store_is_unavailable(
    client, tenant_id, monkeypatch
):
    db = admin_session()
    try:
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                subject="test-user-001",
                role="integration_service",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()

    def fail_audit(*args, **kwargs):
        raise RuntimeError("synthetic audit store failure")

    monkeypatch.setattr("app.api.routes.patient_context.append_audit_event", fail_audit)
    app.dependency_overrides[get_current_principal] = lambda: _integration(tenant_id)
    response = client.post(
        "/api/v1/patient-context/imports/fhir-r4?source_system=synthetic-fhir",
        headers={"X-Tenant-ID": tenant_id, "Idempotency-Key": "audit-store-failure"},
        json={"resourceType": "Bundle", "type": "transaction", "entry": []},
    )
    assert response.status_code == 503
    db = admin_session()
    try:
        assert (
            db.query(ImportBatch)
            .filter(
                ImportBatch.tenant_id == tenant_id,
                ImportBatch.idempotency_key == "audit-store-failure",
            )
            .count()
            == 0
        )
    finally:
        db.close()


def test_resource_specific_csv_templates_produce_expected_fhir_shapes():
    from fastapi import HTTPException

    from app.patient_context.service import csv_envelope

    cases = {
        "Patient": "source_record_id,birthDate,gender,name\ncsv-p1,2000-01-02,unknown,Synthetic Person\n",
        "Encounter": (
            "source_record_id,patient_source_record_id,status,class_code,period_start\n"
            "csv-e1,csv-p1,finished,AMB,2026-11-01T10:00:00+00:00\n"
        ),
        "Observation": (
            "source_record_id,patient_source_record_id,code,code_system,value,unit,effective_time\n"
            "csv-o1,csv-p1,bp,urn:test,120,mmHg,2026-11-01T10:00:00+00:00\n"
        ),
        "Medication": "source_record_id,code,code_system,form\ncsv-med1,product-1,urn:test,tablet\n",
        "MedicationStatement": (
            "source_record_id,patient_source_record_id,status,medication,effective_start,dosage\n"
            "csv-ms1,csv-p1,active,synthetic medicine,2026-11-01,once daily\n"
        ),
        "AllergyIntolerance": (
            "source_record_id,patient_source_record_id,substance,category,clinical_status,verification_status,criticality\n"
            "csv-a1,csv-p1,synthetic substance,medication,active,confirmed,high\n"
        ),
        "Condition": (
            "source_record_id,patient_source_record_id,code,code_system,category,clinical_status,verification_status,onset\n"
            "csv-c1,csv-p1,cond-1,urn:test,problem-list-item,active,confirmed,2026-01-01\n"
        ),
    }

    expected_ids = {
        "Patient": "csv-p1",
        "Encounter": "csv-e1",
        "Observation": "csv-o1",
        "Medication": "csv-med1",
        "MedicationStatement": "csv-ms1",
        "AllergyIntolerance": "csv-a1",
        "Condition": "csv-c1",
    }
    for resource_type, content in cases.items():
        envelope = csv_envelope(content, resource_type, "synthetic-csv-contract")
        assert len(envelope.resources) == 1
        item = envelope.resources[0]
        assert item.resource_type == resource_type
        assert item.source_record_id == expected_ids[resource_type]
        assert item.payload["resourceType"] == resource_type
        assert item.payload["id"] == expected_ids[resource_type]
        assert item.source_payload is not None

    encounter = (
        csv_envelope(cases["Encounter"], "Encounter", "synthetic-csv-contract").resources[0].payload
    )
    assert encounter["class"] == {
        "system": "urn:northstar:csv:encounter-class",
        "code": "AMB",
    }
    observation = (
        csv_envelope(cases["Observation"], "Observation", "synthetic-csv-contract")
        .resources[0]
        .payload
    )
    assert observation["valueQuantity"] == {"value": 120.0, "unit": "mmHg"}
    medication = (
        csv_envelope(cases["Medication"], "Medication", "synthetic-csv-contract")
        .resources[0]
        .payload
    )
    assert medication["form"] == {"text": "tablet"}
    statement = (
        csv_envelope(cases["MedicationStatement"], "MedicationStatement", "synthetic-csv-contract")
        .resources[0]
        .payload
    )
    assert statement["subject"] == {"reference": "Patient/csv-p1"}
    assert statement["medicationCodeableConcept"] == {"text": "synthetic medicine"}
    assert statement["dosage"] == [{"text": "once daily"}]
    allergy = (
        csv_envelope(cases["AllergyIntolerance"], "AllergyIntolerance", "synthetic-csv-contract")
        .resources[0]
        .payload
    )
    assert allergy["patient"] == {"reference": "Patient/csv-p1"}
    assert allergy["code"] == {"text": "synthetic substance"}
    assert allergy["category"] == ["medication"]
    assert allergy["clinicalStatus"] == {"text": "active"}
    assert allergy["verificationStatus"] == {"text": "confirmed"}
    assert allergy["criticality"] == "high"
    condition = (
        csv_envelope(cases["Condition"], "Condition", "synthetic-csv-contract").resources[0].payload
    )
    assert condition["category"] == [{"text": "problem-list-item"}]
    assert condition["clinicalStatus"] == {"text": "active"}
    assert condition["verificationStatus"] == {"text": "confirmed"}
    assert condition["onsetDateTime"] == "2026-01-01"

    with pytest.raises(HTTPException):
        csv_envelope("source_record_id,source_record_id\np-1,p-2\n", "Patient", "test")
    with pytest.raises(HTTPException):
        csv_envelope("source_record_id\np-1,extra\n", "Patient", "test")


def test_same_external_patient_id_in_different_sources_is_not_auto_merged(client, tenant_id):
    db = admin_session()
    try:
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                subject="test-user-001",
                role="integration_service",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()

    app.dependency_overrides[get_current_principal] = lambda: _integration(tenant_id)
    first = _envelope()
    second = _envelope()
    second["source_system"] = "synthetic-fixture-secondary"
    first_response = client.post(
        "/api/v1/patient-context/imports/json",
        headers={"X-Tenant-ID": tenant_id, "Idempotency-Key": "source-identity-one"},
        json=first,
    )
    second_response = client.post(
        "/api/v1/patient-context/imports/json",
        headers={"X-Tenant-ID": tenant_id, "Idempotency-Key": "source-identity-two"},
        json=second,
    )
    assert first_response.status_code == 200, first_response.text
    assert second_response.status_code == 200, second_response.text
    db = admin_session()
    try:
        patients = (
            db.query(Patient)
            .filter(
                Patient.tenant_id == tenant_id,
                Patient.source_patient_id == "p-1",
            )
            .all()
        )
        assert len(patients) == 2
        assert {patient.source_system for patient in patients} == {
            "synthetic-fixture",
            "synthetic-fixture-secondary",
        }
        assert len({patient.id for patient in patients}) == 2
    finally:
        db.close()


def test_observation_for_unimported_patient_is_quarantined_and_flagged(client, tenant_id):
    """M12 item 2: an unmatched patient reference is flagged and kept out of the patient context."""
    from sqlalchemy import select

    from app.patient_context.models import DataQualityFlag, Observation

    db = admin_session()
    try:
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                subject="test-user-001",
                role="integration_service",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()
    app.dependency_overrides[get_current_principal] = lambda: _integration(tenant_id)
    envelope = _envelope()
    envelope["resources"] = [
        {
            "resource_type": "Observation",
            "source_record_id": "obs-unmatched",
            "payload": {
                "resourceType": "Observation",
                "id": "obs-unmatched",
                "subject": {"reference": "Patient/p-not-imported"},
                "code": {"coding": [{"system": "urn:test", "code": "bp"}]},
                "valueQuantity": {"value": 130, "unit": "mmHg"},
                "effectiveDateTime": "2026-01-02",
            },
        }
    ]
    response = client.post(
        "/api/v1/patient-context/imports/json",
        headers={"X-Tenant-ID": tenant_id, "Idempotency-Key": "batch-unmatched-001"},
        json=envelope,
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["accepted_count"] == 0
    assert result["rejected_count"] == 1

    db = admin_session()
    try:
        stored = db.scalars(
            select(Observation).where(
                Observation.tenant_id == tenant_id, Observation.source_record_id == "obs-unmatched"
            )
        ).all()
        assert stored == []
        flags = db.scalars(
            select(DataQualityFlag).where(
                DataQualityFlag.tenant_id == tenant_id,
                DataQualityFlag.flag_code == "unmatched_patient",
            )
        ).all()
        assert len(flags) == 1
        assert flags[0].patient_id is None
        assert "p-not-imported" in flags[0].reason
    finally:
        db.close()
        app.dependency_overrides.pop(get_current_principal, None)


def _import_and_grant_synthetic_patient(client, tenant_id, idempotency_key):
    db = admin_session()
    try:
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                subject="test-user-001",
                role="integration_service",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()

    app.dependency_overrides[get_current_principal] = lambda: _integration(tenant_id)
    imported = client.post(
        "/api/v1/patient-context/imports/json",
        headers={
            "X-Tenant-ID": tenant_id,
            "Idempotency-Key": idempotency_key,
        },
        json=_envelope(),
    )
    assert imported.status_code == 200, imported.text

    db = admin_session()
    try:
        patient = (
            db.query(Patient)
            .filter(
                Patient.tenant_id == tenant_id,
                Patient.source_system == "synthetic-fixture",
                Patient.source_patient_id == "p-1",
            )
            .one()
        )
        patient_id = patient.id
    finally:
        db.close()

    _grant(tenant_id, patient_id)
    app.dependency_overrides[get_current_principal] = lambda: _clinician(tenant_id)
    return patient_id


def test_authorized_synthetic_patient_list_and_decision_context_snapshot(client, tenant_id):
    """Multi-patient workflow foundation: context is selected server-side and fingerprinted."""
    patient_id = _import_and_grant_synthetic_patient(
        client, tenant_id, "decision-context-snapshot-001"
    )
    headers = {"X-Tenant-ID": tenant_id}

    listed = client.get("/api/v1/patient-context/patients", headers=headers)
    assert listed.status_code == 200, listed.text
    payload = listed.json()
    assert payload["synthetic_only"] is True
    assert [item["patient_id"] for item in payload["items"]] == [patient_id]
    assert payload["items"][0]["synthetic"] is True

    response = client.get(
        f"/api/v1/patient-context/patients/{patient_id}/decision-context",
        headers=headers,
    )
    assert response.status_code == 200, response.text
    context = response.json()
    assert context["patient_id"] == patient_id
    assert context["synthetic"] is True
    assert len(context["snapshot_sha256"]) == 64
    assert context["resource_counts"] == {"Observation": 1}
    assert context["quality_flag_count"] >= 0
    assert context["clinical_input_mapping"]["status"] == "not_approved"
    assert context["clinical_input_mapping"]["clinical_draft_generation_enabled"] is False
    observation = context["timeline"][0]
    assert observation["resource_type"] == "Observation"
    assert observation["provenance"]["source_record_id_external"] == "obs-1"
    assert observation["provenance"]["payload_sha256"]


def test_synthetic_decision_context_requires_explicit_patient_grant(client, tenant_id):
    """The context preview must not widen existing M5 patient-access grants."""
    db = admin_session()
    try:
        db.add(
            UserMembership(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                subject="test-user-001",
                role="integration_service",
                status="active",
            )
        )
        db.commit()
    finally:
        db.close()

    app.dependency_overrides[get_current_principal] = lambda: _integration(tenant_id)
    imported = client.post(
        "/api/v1/patient-context/imports/json",
        headers={"X-Tenant-ID": tenant_id, "Idempotency-Key": "decision-context-no-grant"},
        json=_envelope(),
    )
    assert imported.status_code == 200, imported.text
    db = admin_session()
    try:
        patient_id = (
            db.query(Patient)
            .filter(
                Patient.tenant_id == tenant_id,
                Patient.source_system == "synthetic-fixture",
                Patient.source_patient_id == "p-1",
            )
            .one()
            .id
        )
    finally:
        db.close()

    app.dependency_overrides[get_current_principal] = lambda: _clinician(tenant_id)
    listed = client.get(
        "/api/v1/patient-context/patients",
        headers={"X-Tenant-ID": tenant_id},
    )
    assert listed.status_code == 200, listed.text
    assert listed.json()["items"] == []
    denied = client.get(
        f"/api/v1/patient-context/patients/{patient_id}/decision-context",
        headers={"X-Tenant-ID": tenant_id},
    )
    assert denied.status_code == 404


def _seed_patient_encounter_context(tenant_id: str, suffix: str = "1"):
    from app.patient_context.models import Encounter, Observation

    db = admin_session()
    try:
        batch_id = str(uuid4())
        db.add(
            ImportBatch(
                id=batch_id,
                tenant_id=tenant_id,
                site_id=None,
                actor_sub="synthetic-replay-import",
                source_system="synthetic-replay",
                import_format="json",
                schema_version="1.0",
                transform_version="m12-replay-test",
                idempotency_key=f"replay-{uuid4()}",
                payload_sha256="a" * 64,
                status="completed",
                accepted_count=3,
                duplicate_count=0,
                rejected_count=0,
                correlation_id="synthetic-replay-seed",
            )
        )
        db.flush()

        def source(kind: str, external_id: str, character: str) -> SourceRecord:
            row = SourceRecord(
                id=str(uuid4()),
                tenant_id=tenant_id,
                import_batch_id=batch_id,
                source_system="synthetic-replay",
                source_resource_type=kind,
                source_record_id=external_id,
                source_version_id="v1",
                payload_sha256=character * 64,
                transform_version="m12-replay-test",
                original_payload={"resourceType": kind, "id": external_id},
            )
            db.add(row)
            db.flush()
            return row

        patient_source = source("Patient", f"replay-patient-{suffix}", "b")
        patient_id = str(uuid4())
        db.add(
            Patient(
                id=patient_id,
                tenant_id=tenant_id,
                site_id=None,
                source_system="synthetic-replay",
                source_patient_id=f"replay-patient-{suffix}",
                source_record_id=patient_source.id,
                synthetic=True,
                resource_data={"resourceType": "Patient", "id": f"replay-patient-{suffix}"},
            )
        )
        db.flush()

        encounter_source = source("Encounter", f"replay-encounter-{suffix}", "c")
        encounter_id = str(uuid4())
        db.add(
            Encounter(
                id=encounter_id,
                tenant_id=tenant_id,
                site_id=None,
                source_system="synthetic-replay",
                source_record_id=encounter_source.id,
                patient_id=patient_id,
                status="finished",
                period_start="2026-12-01T09:00:00+00:00",
                period_end="2026-12-01T09:30:00+00:00",
                resource_data={"resourceType": "Encounter", "id": f"replay-encounter-{suffix}"},
            )
        )
        db.flush()

        observation_source = source("Observation", f"replay-observation-{suffix}", "d")
        observation_id = str(uuid4())
        db.add(
            Observation(
                id=observation_id,
                tenant_id=tenant_id,
                site_id=None,
                source_system="synthetic-replay",
                source_record_id=observation_source.id,
                patient_id=patient_id,
                encounter_id=encounter_id,
                code_system="urn:northstar:synthetic-test",
                code="sample-observation",
                effective_at="2026-12-01T09:10:00+00:00",
                value_data={"value": 42, "unit": "synthetic-unit"},
                original_unit="synthetic-unit",
                normalized_value=None,
                normalized_unit=None,
                resource_data={
                    "resourceType": "Observation",
                    "id": f"replay-observation-{suffix}",
                    "valueQuantity": {"value": 42, "unit": "synthetic-unit"},
                },
            )
        )
        db.add(
            PatientAccessGrant(
                id=str(uuid4()),
                tenant_id=tenant_id,
                patient_id=patient_id,
                site_id=None,
                subject="test-user-001",
                status="active",
            )
        )
        db.commit()
        return patient_id, encounter_id, observation_id
    finally:
        db.close()


def test_multi_patient_multi_encounter_replay_and_comparison_are_isolated(client, tenant_id):
    from sqlalchemy import select

    from app.patient_context.models import Encounter, Observation

    patient_a, encounter_a1, observation_a1 = _seed_patient_encounter_context(tenant_id, suffix="1")
    patient_b, encounter_b1, _ = _seed_patient_encounter_context(tenant_id, suffix="2")

    # Add a second encounter and its observation to patient A. Both records use the
    # original synthetic import batch but have independent source identities.
    db = admin_session()
    try:
        original_observation = db.scalar(
            select(Observation).where(Observation.id == observation_a1)
        )
        original_source = db.get(SourceRecord, original_observation.source_record_id)
        batch_id = original_source.import_batch_id

        encounter_source = SourceRecord(
            id=str(uuid4()),
            tenant_id=tenant_id,
            import_batch_id=batch_id,
            source_system="synthetic-replay",
            source_resource_type="Encounter",
            source_record_id="replay-encounter-1b",
            source_version_id="v1",
            payload_sha256="e" * 64,
            transform_version="m12-replay-test",
            original_payload={"resourceType": "Encounter", "id": "replay-encounter-1b"},
        )
        db.add(encounter_source)
        db.flush()
        encounter_a2 = str(uuid4())
        db.add(
            Encounter(
                id=encounter_a2,
                tenant_id=tenant_id,
                site_id=None,
                source_system="synthetic-replay",
                source_record_id=encounter_source.id,
                patient_id=patient_a,
                status="finished",
                period_start="2026-12-02T09:00:00+00:00",
                period_end="2026-12-02T09:30:00+00:00",
                resource_data={
                    "resourceType": "Encounter",
                    "id": "replay-encounter-1b",
                },
            )
        )
        db.flush()

        observation_source = SourceRecord(
            id=str(uuid4()),
            tenant_id=tenant_id,
            import_batch_id=batch_id,
            source_system="synthetic-replay",
            source_resource_type="Observation",
            source_record_id="replay-observation-1b",
            source_version_id="v1",
            payload_sha256="f" * 64,
            transform_version="m12-replay-test",
            original_payload={
                "resourceType": "Observation",
                "id": "replay-observation-1b",
                "valueQuantity": {"value": 55, "unit": "synthetic-unit"},
            },
        )
        db.add(observation_source)
        db.flush()
        db.add(
            Observation(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                source_system="synthetic-replay",
                source_record_id=observation_source.id,
                patient_id=patient_a,
                encounter_id=encounter_a2,
                code_system="urn:northstar:synthetic-test",
                code="sample-observation",
                effective_at="2026-12-02T09:10:00+00:00",
                value_data={"value": 55, "unit": "synthetic-unit"},
                original_unit="synthetic-unit",
                normalized_value=None,
                normalized_unit=None,
                resource_data={
                    "resourceType": "Observation",
                    "id": "replay-observation-1b",
                    "valueQuantity": {"value": 55, "unit": "synthetic-unit"},
                },
            )
        )
        db.commit()
    finally:
        db.close()

    app.dependency_overrides[get_current_principal] = lambda: _clinician(tenant_id)
    headers = {"X-Tenant-ID": tenant_id}
    selections = [
        (patient_a, encounter_a1, "replay-observation-1", "replay-patient-1"),
        (patient_a, encounter_a2, "replay-observation-1b", "replay-patient-1"),
        (patient_b, encounter_b1, "replay-observation-2", "replay-patient-2"),
    ]
    captures = []

    for patient_id, encounter_id, expected_observation, expected_patient in selections:
        response = client.post(
            f"/api/v1/patient-context/patients/{patient_id}/decision-replays",
            headers=headers,
            json={"encounter_id": encounter_id},
        )
        assert response.status_code == 201, response.text
        replay = response.json()
        assert replay["patient_id"] == patient_id
        assert replay["encounter_id"] == encounter_id
        assert replay["snapshot"]["patient"]["resource_data"]["id"] == expected_patient
        timeline = replay["snapshot"]["timeline"]
        encounter_items = [item for item in timeline if item["resource_type"] == "Encounter"]
        observation_items = [item for item in timeline if item["resource_type"] == "Observation"]
        assert len(encounter_items) == 1
        assert encounter_items[0]["resource_id"] == encounter_id
        assert encounter_items[0]["encounter_id"] == encounter_id
        assert len(observation_items) == 1
        assert (
            observation_items[0]["provenance"]["source_record_id_external"] == expected_observation
        )
        assert observation_items[0]["encounter_id"] == encounter_id

        comparison = client.post(
            f"/api/v1/patient-context/patients/{patient_id}/decision-replays/"
            f"{replay['replay_id']}/compare-current",
            headers=headers,
        )
        assert comparison.status_code == 201, comparison.text
        comparison_result = comparison.json()
        assert comparison_result["patient_id"] == patient_id
        assert comparison_result["encounter_id"] == encounter_id
        assert comparison_result["clinical_draft_generation_enabled"] is False
        assert comparison_result["clinical_input_mapping"]["status"] == "not_approved"
        assert comparison_result["counts"]["added"] == 0
        assert comparison_result["counts"]["changed"] == 0
        assert comparison_result["counts"]["missing"] == 0
        assert comparison_result["counts"]["ambiguous"] == 0
        assert comparison_result["counts"]["unchanged"] == 3

        saved = client.get(
            f"/api/v1/patient-context/patients/{patient_id}/decision-replays/"
            f"{replay['replay_id']}/comparisons/{comparison_result['comparison_id']}",
            headers=headers,
        )
        assert saved.status_code == 200, saved.text
        assert saved.json()["integrity_status"] == "verified"
        assert saved.json()["comparison_sha256"] == comparison_result["comparison_sha256"]

        history = client.get(
            f"/api/v1/patient-context/patients/{patient_id}/decision-replays/"
            f"{replay['replay_id']}/comparisons",
            headers=headers,
        )
        assert history.status_code == 200, history.text
        assert len(history.json()["items"]) == 1
        assert history.json()["items"][0]["comparison_id"] == comparison_result["comparison_id"]
        assert history.json()["items"][0]["integrity_status"] == "verified"
        captures.append((patient_id, encounter_id, replay, comparison_result))

    replay_a1 = captures[0][2]
    comparison_a1 = captures[0][3]
    replay_b1 = captures[2][2]
    comparison_b1 = captures[2][3]

    wrong_patient_encounter = client.post(
        f"/api/v1/patient-context/patients/{patient_a}/decision-replays",
        headers=headers,
        json={"encounter_id": encounter_b1},
    )
    assert wrong_patient_encounter.status_code == 404

    wrong_patient_replay = client.get(
        f"/api/v1/patient-context/patients/{patient_a}/decision-replays/"
        f"{replay_b1['replay_id']}/comparisons/{comparison_b1['comparison_id']}",
        headers=headers,
    )
    assert wrong_patient_replay.status_code == 404

    wrong_patient_history = client.get(
        f"/api/v1/patient-context/patients/{patient_a}/decision-replays/"
        f"{replay_b1['replay_id']}/comparisons",
        headers=headers,
    )
    assert wrong_patient_history.status_code == 404

    # Revoking A's grant must not invalidate B's independent replay.
    db = admin_session()
    try:
        grant_a = db.scalar(
            select(PatientAccessGrant).where(
                PatientAccessGrant.tenant_id == tenant_id,
                PatientAccessGrant.patient_id == patient_a,
                PatientAccessGrant.subject == "test-user-001",
            )
        )
        assert grant_a is not None
        grant_a.status = "revoked"
        db.commit()
    finally:
        db.close()

    denied_a = client.get(
        f"/api/v1/patient-context/patients/{patient_a}/decision-replays/"
        f"{replay_a1['replay_id']}/comparisons/{comparison_a1['comparison_id']}",
        headers=headers,
    )
    assert denied_a.status_code == 404
    allowed_b = client.get(
        f"/api/v1/patient-context/patients/{patient_b}/decision-replays/"
        f"{replay_b1['replay_id']}/comparisons/{comparison_b1['comparison_id']}",
        headers=headers,
    )
    assert allowed_b.status_code == 200, allowed_b.text
    assert allowed_b.json()["patient_id"] == patient_b


def test_synthetic_encounter_context_replay_is_persisted_immutable_and_audited(client, tenant_id):
    import hashlib
    import json

    from sqlalchemy import select, text

    from app.patient_context.models import Observation, PatientContextReplay

    patient_id, encounter_id, observation_id = _seed_patient_encounter_context(tenant_id)
    app.dependency_overrides[get_current_principal] = lambda: _clinician(tenant_id)
    headers = {"X-Tenant-ID": tenant_id}

    created = client.post(
        f"/api/v1/patient-context/patients/{patient_id}/decision-replays",
        headers=headers,
        json={"encounter_id": encounter_id},
    )
    assert created.status_code == 201, created.text
    result = created.json()
    assert result["patient_id"] == patient_id
    assert result["encounter_id"] == encounter_id
    assert result["scope"] == "synthetic_nonclinical_encounter_context_replay"
    assert result["integrity_status"] == "verified"
    assert result["clinical_draft_generation_enabled"] is False
    assert result["snapshot"]["clinical_input_mapping"]["status"] == "not_approved"
    assert result["snapshot"]["interpretation"] == "none_context_capture_only"
    assert result["snapshot"]["synthetic_only"] is True
    assert len(result["snapshot_sha256"]) == 64

    envelope = result["decision_replay_envelope"]
    assert envelope["schema_version"] == "northstar.synthetic-patient-decision-replay-envelope.v1"
    assert envelope["scope"] == "synthetic_nonclinical_decision_replay_envelope"
    assert envelope["synthetic_only"] is True
    assert envelope["replay_id"] == result["replay_id"]
    assert envelope["patient_id"] == patient_id
    assert envelope["encounter_id"] == encounter_id
    assert envelope["captured_at"] == result["created_at"]
    assert envelope["context_snapshot_sha256"] == result["snapshot_sha256"]
    assert envelope["context_integrity_status"] == "verified"
    assert envelope["source_record_count"] == 2
    assert {item["source_record_id_external"] for item in envelope["source_record_manifest"]} == {
        "replay-encounter-1",
        "replay-observation-1",
    }
    assert envelope["data_quality_flags"] == result["snapshot"]["patient"]["data_quality"]
    assert envelope["data_quality_flag_count"] == len(envelope["data_quality_flags"])
    assert envelope["clinical_input_mapping"]["status"] == "not_approved"
    assert envelope["clinical_draft_generation_enabled"] is False
    assert envelope["decision_run_link"] == {
        "status": "not_linked",
        "decision_run_id": None,
        "reason_code": "patient_specific_decision_execution_not_enabled",
    }
    unsigned_envelope = {key: value for key, value in envelope.items() if key != "envelope_sha256"}
    assert (
        hashlib.sha256(
            json.dumps(
                unsigned_envelope,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            ).encode("utf-8")
        ).hexdigest()
        == envelope["envelope_sha256"]
    )

    assert (
        hashlib.sha256(
            json.dumps(
                result["snapshot"],
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            ).encode("utf-8")
        ).hexdigest()
        == result["snapshot_sha256"]
    )
    assert {item["resource_type"] for item in result["snapshot"]["timeline"]} == {
        "Encounter",
        "Observation",
    }
    observation = next(
        item for item in result["snapshot"]["timeline"] if item["resource_type"] == "Observation"
    )
    assert observation["encounter_id"] == encounter_id
    assert observation["relationship_scope"] == "encounter"
    assert observation["provenance"]["source_record_id_external"] == "replay-observation-1"

    listed = client.get(
        f"/api/v1/patient-context/patients/{patient_id}/decision-replays",
        headers=headers,
    )
    assert listed.status_code == 200, listed.text
    listed_item = listed.json()["items"][0]
    assert listed_item["replay_id"] == result["replay_id"]
    assert listed_item["decision_replay_envelope_version"] == envelope["schema_version"]
    assert listed_item["decision_replay_envelope_sha256"] == envelope["envelope_sha256"]
    assert listed_item["source_record_count"] == 2
    assert listed_item["data_quality_flag_count"] == envelope["data_quality_flag_count"]
    assert listed_item["decision_run_link_status"] == "not_linked"

    # Later source changes must not change the captured replay.
    db = admin_session()
    try:
        source_observation = db.scalar(select(Observation).where(Observation.id == observation_id))
        source_observation.resource_data = {
            "resourceType": "Observation",
            "id": "replay-observation-1",
            "valueQuantity": {"value": 99, "unit": "changed-after-capture"},
        }
        db.commit()
    finally:
        db.close()

    replayed = client.get(
        f"/api/v1/patient-context/patients/{patient_id}/decision-replays/{result['replay_id']}",
        headers=headers,
    )
    assert replayed.status_code == 200, replayed.text
    assert replayed.json()["snapshot"] == result["snapshot"]
    assert replayed.json()["snapshot_sha256"] == result["snapshot_sha256"]
    assert replayed.json()["decision_replay_envelope"] == envelope

    db = admin_session()
    try:
        stored = db.scalar(
            select(PatientContextReplay).where(PatientContextReplay.id == result["replay_id"])
        )
        assert stored is not None
        with pytest.raises(Exception, match="immutable|northstar_prevent"):
            stored.snapshot_json = {"tampered": True}
            db.commit()
        db.rollback()
        with pytest.raises(Exception, match="immutable|northstar_prevent"):
            db.execute(
                text("DELETE FROM patient_context_replays WHERE id = :replay_id"),
                {"replay_id": result["replay_id"]},
            )
            db.commit()
        db.rollback()
        actions = {
            row.action
            for row in db.scalars(
                select(AuditEvent).where(
                    AuditEvent.tenant_id == tenant_id,
                    AuditEvent.resource_id == result["replay_id"],
                )
            ).all()
        }
        assert "patient_context.decision_replay.created" in actions
        assert "patient_context.decision_replay.read" in actions
    finally:
        db.rollback()
        db.close()


def test_synthetic_context_replay_compare_current_reports_added_changed_missing_and_audit(
    client, tenant_id
):
    from sqlalchemy import select

    from app.patient_context.models import Observation

    patient_id, encounter_id, observation_id = _seed_patient_encounter_context(tenant_id)
    db = admin_session()
    try:
        original = db.scalar(select(Observation).where(Observation.id == observation_id))
        original_source = db.get(SourceRecord, original.source_record_id)
        batch_id = original_source.import_batch_id

        missing_source = SourceRecord(
            id=str(uuid4()),
            tenant_id=tenant_id,
            import_batch_id=batch_id,
            source_system="synthetic-replay",
            source_resource_type="Observation",
            source_record_id="replay-observation-missing",
            source_version_id="v1",
            payload_sha256="e" * 64,
            transform_version="m12-replay-test",
            original_payload={
                "resourceType": "Observation",
                "id": "replay-observation-missing",
            },
        )
        db.add(missing_source)
        db.flush()
        missing_observation = Observation(
            id=str(uuid4()),
            tenant_id=tenant_id,
            site_id=None,
            source_system="synthetic-replay",
            source_record_id=missing_source.id,
            patient_id=patient_id,
            encounter_id=encounter_id,
            code_system="urn:northstar:synthetic-test",
            code="missing-observation",
            effective_at="2026-12-01T09:12:00+00:00",
            value_data={"value": 10, "unit": "synthetic-unit"},
            original_unit="synthetic-unit",
            normalized_value=None,
            normalized_unit=None,
            resource_data={
                "resourceType": "Observation",
                "id": "replay-observation-missing",
                "valueQuantity": {"value": 10, "unit": "synthetic-unit"},
            },
        )
        db.add(missing_observation)
        missing_observation_id = missing_observation.id
        db.commit()
    finally:
        db.close()

    app.dependency_overrides[get_current_principal] = lambda: _clinician(tenant_id)
    headers = {"X-Tenant-ID": tenant_id}
    created = client.post(
        f"/api/v1/patient-context/patients/{patient_id}/decision-replays",
        headers=headers,
        json={"encounter_id": encounter_id},
    )
    assert created.status_code == 201, created.text
    replay_id = created.json()["replay_id"]

    db = admin_session()
    try:
        original = db.scalar(select(Observation).where(Observation.id == observation_id))
        changed_resource_data = {
            "resourceType": "Observation",
            "id": "replay-observation-1",
            "valueQuantity": {"value": 99, "unit": "changed-after-capture"},
        }
        changed_source = SourceRecord(
            id=str(uuid4()),
            tenant_id=tenant_id,
            import_batch_id=batch_id,
            source_system="synthetic-replay",
            source_resource_type="Observation",
            source_record_id="replay-observation-1",
            source_version_id="v2",
            payload_sha256="f" * 64,
            transform_version="m12-replay-test",
            original_payload=changed_resource_data,
        )
        db.add(changed_source)
        db.flush()
        original.source_record_id = changed_source.id
        original.resource_data = changed_resource_data
        original.value_data = {"value": 99, "unit": "changed-after-capture"}

        missing = db.scalar(select(Observation).where(Observation.id == missing_observation_id))
        db.delete(missing)

        batch = db.scalar(
            select(ImportBatch).where(
                ImportBatch.tenant_id == tenant_id,
                ImportBatch.id == batch_id,
            )
        )
        added_external_id = "replay-observation-added"
        added_source = SourceRecord(
            id=str(uuid4()),
            tenant_id=tenant_id,
            import_batch_id=batch.id,
            source_system="synthetic-replay",
            source_resource_type="Observation",
            source_record_id=added_external_id,
            source_version_id="v1",
            payload_sha256="9" * 64,
            transform_version="m12-replay-test",
            original_payload={
                "resourceType": "Observation",
                "id": added_external_id,
                "valueQuantity": {"value": 15, "unit": "synthetic-unit"},
            },
        )
        db.add(added_source)
        db.flush()
        db.add(
            Observation(
                id=str(uuid4()),
                tenant_id=tenant_id,
                site_id=None,
                source_system="synthetic-replay",
                source_record_id=added_source.id,
                patient_id=patient_id,
                encounter_id=encounter_id,
                code_system="urn:northstar:synthetic-test",
                code="added-observation",
                effective_at="2026-12-01T09:14:00+00:00",
                value_data={"value": 15, "unit": "synthetic-unit"},
                original_unit="synthetic-unit",
                normalized_value=None,
                normalized_unit=None,
                resource_data={
                    "resourceType": "Observation",
                    "id": added_external_id,
                    "valueQuantity": {"value": 15, "unit": "synthetic-unit"},
                },
            )
        )
        db.commit()
    finally:
        db.close()

    compared = client.post(
        f"/api/v1/patient-context/patients/{patient_id}/decision-replays/{replay_id}/compare-current",
        headers=headers,
    )
    assert compared.status_code == 201, compared.text
    result = compared.json()
    assert result["integrity_status"] == "recorded"
    assert result["scope"] == "synthetic_nonclinical_context_change_comparison"
    assert result["synthetic_only"] is True
    assert result["baseline"]["replay_id"] == replay_id
    assert result["current"]["snapshot_sha256"]
    assert result["counts"] == {
        "baseline_records": 4,
        "current_records": 4,
        "added": 1,
        "changed": 1,
        "missing": 1,
        "ambiguous": 0,
        "unchanged": 2,
    }
    assert {item["status"] for item in result["changes"]} == {
        "added",
        "changed",
        "missing",
    }
    changed = next(item for item in result["changes"] if item["status"] == "changed")
    assert changed["identity"]["source_record_id_external"] == "replay-observation-1"
    assert changed["baseline"]["source_version_id"] == "v1"
    assert changed["current"]["source_version_id"] == "v2"
    assert result["clinical_input_mapping"]["status"] == "not_approved"
    assert result["clinical_draft_generation_enabled"] is False
    assert result["interpretation"] == "none_nonclinical_record_comparison_only"
    assert "resource_data" not in str(result)

    history = client.get(
        f"/api/v1/patient-context/patients/{patient_id}/decision-replays/{replay_id}/comparisons",
        headers=headers,
    )
    assert history.status_code == 200, history.text
    history_result = history.json()
    assert history_result["synthetic_only"] is True
    assert len(history_result["items"]) == 1
    history_item = history_result["items"][0]
    assert history_item["comparison_id"] == result["comparison_id"]
    assert history_item["comparison_sha256"] == result["comparison_sha256"]
    assert history_item["integrity_status"] == "verified"
    assert history_item["counts"] == result["counts"]
    assert "changes" not in history_item
    assert "resource_data" not in history.text

    reopened = client.get(
        f"/api/v1/patient-context/patients/{patient_id}/decision-replays/{replay_id}/comparisons/{result['comparison_id']}",
        headers=headers,
    )
    assert reopened.status_code == 200, reopened.text
    reopened_result = reopened.json()
    assert reopened_result["integrity_status"] == "verified"
    assert reopened_result["comparison_id"] == result["comparison_id"]
    assert reopened_result["comparison_sha256"] == result["comparison_sha256"]
    assert reopened_result["audit_event_hash"] == result["audit_event_hash"]
    assert reopened_result["audit_event_previous_hash"] == result["audit_event_previous_hash"]
    assert reopened_result["counts"] == result["counts"]
    assert reopened_result["changes"] == result["changes"]
    assert "resource_data" not in reopened.text

    db = admin_session()
    try:
        comparison_event = db.scalar(
            select(AuditEvent).where(
                AuditEvent.tenant_id == tenant_id,
                AuditEvent.id == result["comparison_id"],
                AuditEvent.action == "patient_context.decision_replay.comparison.created",
                AuditEvent.resource_id == replay_id,
            )
        )
        assert comparison_event is not None
        assert comparison_event.event_hash == result["audit_event_hash"]
        assert comparison_event.metadata_json["comparison_sha256"] == result["comparison_sha256"]
        assert comparison_event.metadata_json["comparison_payload"]["counts"]["added"] == 1
        assert "resource_data" not in comparison_event.metadata_json
    finally:
        db.close()


def test_synthetic_context_replay_requires_current_patient_grant_and_matching_encounter(
    client, tenant_id
):
    patient_id, encounter_id, _ = _seed_patient_encounter_context(tenant_id)
    app.dependency_overrides[get_current_principal] = lambda: _clinician(tenant_id)
    headers = {"X-Tenant-ID": tenant_id}

    missing_encounter = client.post(
        f"/api/v1/patient-context/patients/{patient_id}/decision-replays",
        headers=headers,
        json={"encounter_id": str(uuid4())},
    )
    assert missing_encounter.status_code == 404

    created = client.post(
        f"/api/v1/patient-context/patients/{patient_id}/decision-replays",
        headers=headers,
        json={"encounter_id": encounter_id},
    )
    assert created.status_code == 201, created.text

    replay_id = created.json()["replay_id"]
    comparison = client.post(
        f"/api/v1/patient-context/patients/{patient_id}/decision-replays/{replay_id}/compare-current",
        headers=headers,
    )
    assert comparison.status_code == 201, comparison.text
    comparison_id = comparison.json()["comparison_id"]

    db = admin_session()
    try:
        grant = (
            db.query(PatientAccessGrant)
            .filter(
                PatientAccessGrant.tenant_id == tenant_id,
                PatientAccessGrant.patient_id == patient_id,
                PatientAccessGrant.subject == "test-user-001",
            )
            .one()
        )
        grant.status = "revoked"
        db.commit()
    finally:
        db.close()

    denied = client.get(
        f"/api/v1/patient-context/patients/{patient_id}/decision-replays/{replay_id}",
        headers=headers,
    )
    assert denied.status_code == 404
    denied_list = client.get(
        f"/api/v1/patient-context/patients/{patient_id}/decision-replays",
        headers=headers,
    )
    assert denied_list.status_code == 404
    denied_compare = client.post(
        f"/api/v1/patient-context/patients/{patient_id}/decision-replays/{replay_id}/compare-current",
        headers=headers,
    )
    assert denied_compare.status_code == 404
    denied_saved_comparison = client.get(
        f"/api/v1/patient-context/patients/{patient_id}/decision-replays/{replay_id}/comparisons/{comparison_id}",
        headers=headers,
    )
    assert denied_saved_comparison.status_code == 404
    denied_comparison_history = client.get(
        f"/api/v1/patient-context/patients/{patient_id}/decision-replays/{replay_id}/comparisons",
        headers=headers,
    )
    assert denied_comparison_history.status_code == 404
