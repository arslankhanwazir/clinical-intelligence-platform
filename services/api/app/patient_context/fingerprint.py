"""M12 item 3 (stored-context half): canonical SHA-256 fingerprint of one patient's stored context.

Covers every column of every stored clinical table for the patient, plus the patient's data-quality
flags, sorted by primary key so insertion order does not change the result. It fingerprints what is
STORED. It does not decide whether a draft used it; that linkage is a separate, clinician-approved step.
"""

import hashlib
import json
from typing import Any

from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from app.patient_context.models import (
    AllergyIntolerance,
    Condition,
    DataQualityFlag,
    Encounter,
    Medication,
    MedicationStatement,
    Observation,
    Patient,
)

_PATIENT_TABLES = (Encounter, Observation, MedicationStatement, AllergyIntolerance, Condition)


def _row_dict(obj: Any) -> dict[str, Any]:
    return {column.key: getattr(obj, column.key) for column in inspect(obj).mapper.column_attrs}


def stored_context_sha256(db: Session, *, tenant_id: str, patient_id: str) -> str:
    patient = db.scalar(
        select(Patient).where(Patient.tenant_id == tenant_id, Patient.id == patient_id)
    )
    if patient is None:
        raise LookupError("Patient is not stored for this tenant")
    snapshot: dict[str, Any] = {"patient": _row_dict(patient), "tables": {}}
    for model in _PATIENT_TABLES:
        rows = db.scalars(
            select(model)
            .where(model.tenant_id == tenant_id, model.patient_id == patient_id)
            .order_by(model.id)
        ).all()
        snapshot["tables"][model.__tablename__] = [_row_dict(row) for row in rows]
    # Medication is a catalogue (no patient column): include only the entries the patient's statements use.
    medication_ids = sorted(
        {
            row["medication_id"]
            for row in snapshot["tables"]["medication_statements"]
            if row["medication_id"]
        }
    )
    medications = (
        db.scalars(
            select(Medication)
            .where(Medication.tenant_id == tenant_id, Medication.id.in_(medication_ids))
            .order_by(Medication.id)
        ).all()
        if medication_ids
        else []
    )
    snapshot["tables"]["medications"] = [_row_dict(row) for row in medications]
    flags = db.scalars(
        select(DataQualityFlag)
        .where(DataQualityFlag.tenant_id == tenant_id, DataQualityFlag.patient_id == patient_id)
        .order_by(DataQualityFlag.id)
    ).all()
    snapshot["data_quality_flags"] = [_row_dict(row) for row in flags]
    encoded = json.dumps(
        snapshot, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str
    )
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()
