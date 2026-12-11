"""Server-owned synthetic decision-context snapshots.

This module deliberately stops before clinical interpretation. It assembles tenant- and
grant-scoped synthetic records with provenance and a reproducible fingerprint. Clinical
input mapping, rule eligibility, and AI draft generation remain disabled until clinician
approval of the mapping contract.
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.patient_context.models import (
    AllergyIntolerance,
    Condition,
    Encounter,
    MedicationStatement,
    Observation,
    Patient,
    PatientAccessGrant,
    SourceRecord,
)
from app.patient_context.service import canonical_json, read_patient_context


def _source_provenance(
    db: Session, *, tenant_id: str, source_record_id: str
) -> dict[str, Any] | None:
    source = db.scalar(
        select(SourceRecord).where(
            SourceRecord.id == source_record_id,
            SourceRecord.tenant_id == tenant_id,
        )
    )
    if source is None:
        return None
    return {
        "source_system": source.source_system,
        "resource_type": source.source_resource_type,
        "source_record_id": source.id,
        "source_record_id_external": source.source_record_id,
        "source_version_id": source.source_version_id,
        "source_last_updated_at": source.source_last_updated_at,
        "source_recorded_at": source.source_recorded_at,
        "effective_time": source.effective_time,
        "received_at": source.received_at.isoformat(),
        "payload_sha256": source.payload_sha256,
        "transform_version": source.transform_version,
        "import_batch_id": source.import_batch_id,
    }


def list_accessible_synthetic_patients(
    db: Session,
    *,
    tenant_id: str,
    subject: str,
    site_id: str | None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """List only synthetic patients with a current explicit grant for this actor/site."""
    now = datetime.now(timezone.utc)
    grant_scope = select(PatientAccessGrant.id).where(
        PatientAccessGrant.tenant_id == Patient.tenant_id,
        PatientAccessGrant.patient_id == Patient.id,
        PatientAccessGrant.subject == subject,
        PatientAccessGrant.status == "active",
        or_(
            PatientAccessGrant.valid_from.is_(None),
            PatientAccessGrant.valid_from <= now,
        ),
        or_(
            PatientAccessGrant.valid_until.is_(None),
            PatientAccessGrant.valid_until > now,
        ),
        (
            PatientAccessGrant.site_id == site_id
            if site_id
            else PatientAccessGrant.site_id.is_(None)
        ),
    )
    rows = db.scalars(
        select(Patient)
        .where(
            Patient.tenant_id == tenant_id,
            Patient.synthetic.is_(True),
            Patient.site_id == site_id if site_id else Patient.site_id.is_(None),
            grant_scope.exists(),
        )
        .order_by(Patient.updated_at.desc(), Patient.id)
        .limit(max(1, min(limit, 100)))
    ).all()
    return [
        {
            "patient_id": row.id,
            "source_system": row.source_system,
            "source_patient_id": row.source_patient_id,
            "updated_at": row.updated_at.isoformat(),
            "synthetic": True,
        }
        for row in rows
    ]


def read_synthetic_decision_context(
    db: Session,
    *,
    tenant_id: str,
    patient_id: str,
    subject: str,
    site_id: str | None,
    encounter_id: str | None = None,
) -> dict[str, Any]:
    """Build a reproducible patient or encounter-scoped synthetic context snapshot."""
    patient = read_patient_context(
        db,
        tenant_id=tenant_id,
        patient_id=patient_id,
        subject=subject,
        site_id=site_id,
    )

    if encounter_id is not None:
        selected_encounter = db.scalar(
            select(Encounter.id).where(
                Encounter.id == encounter_id,
                Encounter.tenant_id == tenant_id,
                Encounter.patient_id == patient_id,
                Encounter.site_id == site_id if site_id else Encounter.site_id.is_(None),
            )
        )
        if selected_encounter is None:
            raise HTTPException(status_code=404, detail="Encounter context is unavailable")

    resource_models: tuple[tuple[type[Any], str, str | None], ...] = (
        (Encounter, "Encounter", "period_start"),
        (Observation, "Observation", "effective_at"),
        (MedicationStatement, "MedicationStatement", "effective_start"),
        (AllergyIntolerance, "AllergyIntolerance", None),
        (Condition, "Condition", None),
    )
    timeline: list[dict[str, Any]] = []
    for model, resource_type, time_field in resource_models:
        statement = select(model).where(
            model.tenant_id == tenant_id,
            model.patient_id == patient_id,
            model.site_id == site_id if site_id else model.site_id.is_(None),
        )
        if encounter_id is not None:
            if model is Encounter:
                statement = statement.where(model.id == encounter_id)
            elif hasattr(model, "encounter_id"):
                statement = statement.where(
                    or_(model.encounter_id == encounter_id, model.encounter_id.is_(None))
                )
        rows = db.scalars(statement).all()
        for row in rows:
            source_record_id = row.source_record_id
            linked_encounter_id = (
                row.id if isinstance(row, Encounter) else getattr(row, "encounter_id", None)
            )
            timeline.append(
                {
                    "resource_type": resource_type,
                    "resource_id": row.id,
                    "encounter_id": linked_encounter_id,
                    "relationship_scope": (
                        "encounter"
                        if isinstance(row, Encounter)
                        or (encounter_id is not None and linked_encounter_id == encounter_id)
                        else "patient_level"
                    ),
                    "effective_time": getattr(row, time_field) if time_field else None,
                    "source_record_id": source_record_id,
                    "provenance": _source_provenance(
                        db,
                        tenant_id=tenant_id,
                        source_record_id=source_record_id,
                    ),
                    "resource_data": row.resource_data,
                }
            )

    timeline.sort(
        key=lambda item: (
            item["effective_time"] or "",
            item["resource_type"],
            item["resource_id"],
        ),
        reverse=True,
    )
    snapshot = {
        "patient_id": patient_id,
        "encounter_id": encounter_id,
        "patient": patient,
        "timeline": timeline,
    }
    snapshot_sha256 = hashlib.sha256(canonical_json(snapshot)).hexdigest()
    counts: dict[str, int] = {}
    for item in timeline:
        counts[item["resource_type"]] = counts.get(item["resource_type"], 0) + 1

    return {
        "patient_id": patient_id,
        "encounter_id": encounter_id,
        "synthetic": True,
        "snapshot_sha256": snapshot_sha256,
        "patient": patient,
        "timeline": timeline,
        "resource_counts": counts,
        "quality_flag_count": len(patient["data_quality"]),
        "clinical_input_mapping": {
            "status": "not_approved",
            "version": None,
            "clinical_draft_generation_enabled": False,
            "reason_code": "clinician_input_mapping_not_approved",
        },
        "scope": "synthetic_nonclinical_context_preview",
    }
