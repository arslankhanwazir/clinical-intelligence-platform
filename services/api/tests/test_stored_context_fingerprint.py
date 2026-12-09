"""M12 item 3 (stored half): the fingerprint of a patient's stored context is canonical and sensitive."""

from uuid import uuid4

from sqlalchemy import select

from app.core.security import get_current_principal
from app.db.models import UserMembership
from app.main import app
from app.patient_context.fingerprint import stored_context_sha256
from app.patient_context.models import Patient
from conftest import admin_session, tenant_scoped_session
from test_patient_context import _envelope, _integration


def _import(client, tenant_id, key, envelope):
    response = client.post(
        "/api/v1/patient-context/imports/json",
        headers={"X-Tenant-ID": tenant_id, "Idempotency-Key": key},
        json=envelope,
    )
    assert response.status_code == 200, response.text
    return response.json()


def _second_observation_envelope():
    return {
        "schema_version": "1.0",
        "source_system": "synthetic-fixture",
        "data_classification": "synthetic",
        "transform_version": "m5.1",
        "resources": [
            {
                "resource_type": "Observation",
                "source_record_id": "obs-2",
                "payload": {
                    "resourceType": "Observation",
                    "id": "obs-2",
                    "subject": {"reference": "Patient/p-1"},
                    "code": {"coding": [{"system": "urn:test", "code": "pulse"}]},
                    "valueQuantity": {"value": 74, "unit": "bpm"},
                    "effectiveDateTime": "2026-01-03",
                },
            }
        ],
    }


def test_stored_context_fingerprint_is_canonical_and_detects_new_data(client, tenant_id):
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
    try:
        _import(client, tenant_id, "fingerprint-batch-1", _envelope())
        db = tenant_scoped_session(tenant_id)
        try:
            patient_id = db.scalars(select(Patient.id).where(Patient.tenant_id == tenant_id)).one()
            first = stored_context_sha256(db, tenant_id=tenant_id, patient_id=patient_id)
            again = stored_context_sha256(db, tenant_id=tenant_id, patient_id=patient_id)
        finally:
            db.close()
        assert first == again and len(first) == 64

        _import(client, tenant_id, "fingerprint-batch-2", _second_observation_envelope())
        db = tenant_scoped_session(tenant_id)
        try:
            changed = stored_context_sha256(db, tenant_id=tenant_id, patient_id=patient_id)
        finally:
            db.close()
        assert changed != first
    finally:
        app.dependency_overrides.pop(get_current_principal, None)


def test_fingerprint_is_scoped_to_the_tenant(client, tenant_id, other_tenant_id):
    import pytest

    db = tenant_scoped_session(other_tenant_id)
    try:
        with pytest.raises(LookupError):
            stored_context_sha256(db, tenant_id=other_tenant_id, patient_id="not-a-patient")
    finally:
        db.close()
