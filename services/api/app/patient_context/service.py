import csv
import hashlib
import io
import json
import math
from datetime import datetime, timedelta, timezone
from typing import Any, cast
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.audit import append_audit_event
from app.db.models import Site
from app.patient_context.models import (
    AllergyIntolerance,
    Condition,
    Medication,
    DataQualityFlag,
    Encounter,
    ImportBatch,
    MedicationStatement,
    Observation,
    Patient,
    PatientAccessGrant,
    SourceRecord,
    SourceFreshnessPolicy,
)
from app.patient_context.schemas import ImportEnvelope, ImportResource, ResourceType

TRANSFORM_VERSION = "m5.1"
SUPPORTED = {
    "Patient",
    "Encounter",
    "Medication",
    "Observation",
    "MedicationStatement",
    "AllergyIntolerance",
    "Condition",
}


def canonical_json(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
        "utf-8"
    )


def digest(value: Any) -> str:
    return hashlib.sha256(canonical_json(value)).hexdigest()


def _temporal_lexical(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        return value
    return canonical_json(value).decode("utf-8")


def _first_coding(value: Any) -> tuple[str | None, str | None]:
    if not isinstance(value, dict):
        return None, None
    codings = value.get("coding")
    if not isinstance(codings, list) or not codings:
        return None, None
    coding = codings[0]
    if not isinstance(coding, dict):
        return None, None
    return coding.get("system"), coding.get("code")


def fhir_envelope(bundle: dict[str, Any], source_system: str) -> ImportEnvelope:
    if bundle.get("resourceType") != "Bundle" or bundle.get("type") not in {
        "collection",
        "searchset",
    }:
        raise HTTPException(
            status_code=422, detail="Only FHIR R4 collection/searchset Bundles are supported"
        )
    entries = bundle.get("entry")
    if not isinstance(entries, list) or not entries:
        raise HTTPException(status_code=422, detail="FHIR Bundle must contain entries")
    resources: list[ImportResource] = []
    for entry in entries:
        resource = entry.get("resource") if isinstance(entry, dict) else None
        if not isinstance(resource, dict):
            raise HTTPException(status_code=422, detail="FHIR Bundle entry is missing a resource")
        kind = resource.get("resourceType")
        if kind not in SUPPORTED:
            raise HTTPException(status_code=422, detail=f"Unsupported FHIR resource type: {kind}")
        if not isinstance(resource.get("id"), str) or not resource["id"].strip():
            raise HTTPException(status_code=422, detail="FHIR resource id is required")
        if kind not in {"Patient", "Medication"}:
            subject = resource.get("subject") or resource.get("patient")
            reference = subject.get("reference") if isinstance(subject, dict) else None
            if not isinstance(reference, str) or not reference:
                raise HTTPException(status_code=422, detail=f"{kind} requires a patient reference")
            if reference.startswith(("http://", "https://", "//")):
                raise HTTPException(
                    status_code=422, detail="External FHIR references are not fetched"
                )
            parts = reference.split("/")
            if len(parts) != 2 or parts[0] != "Patient":
                raise HTTPException(
                    status_code=422, detail="FHIR patient reference must be Patient/id"
                )
        meta_value = resource.get("meta")
        meta: dict[str, Any] = meta_value if isinstance(meta_value, dict) else {}
        effective = resource.get("effectiveDateTime") or resource.get("effectivePeriod")
        recorded = (
            resource.get("recordedDate") or resource.get("dateAsserted") or resource.get("issued")
        )
        resources.append(
            ImportResource(
                resource_type=kind,
                source_record_id=resource["id"],
                source_version_id=meta.get("versionId"),
                source_last_updated_at=meta.get("lastUpdated"),
                source_recorded_at=recorded,
                effective_time=effective,
                payload=resource,
            )
        )
    return ImportEnvelope(
        source_system=source_system,
        data_classification="synthetic",
        transform_version=TRANSFORM_VERSION,
        resources=resources,
    )


def csv_envelope(content: str, resource_type: str, source_system: str) -> ImportEnvelope:
    if resource_type not in SUPPORTED:
        raise HTTPException(status_code=422, detail="Unsupported CSV resource type")
    reader = csv.DictReader(io.StringIO(content))
    required = {"source_record_id"}
    if resource_type not in {"Patient", "Medication"}:
        required.add("patient_source_record_id")
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
        raise HTTPException(
            status_code=422, detail="CSV template is missing required technical columns"
        )

    allowed_columns = {
        "Patient": {"active", "birthDate", "gender", "name"},
        "Encounter": {"status", "class_code", "period_start", "period_end"},
        "Observation": {"code", "code_system", "value", "unit", "effective_time", "status"},
        "Medication": {"code", "code_system", "status", "form"},
        "MedicationStatement": {
            "status",
            "medication",
            "effective_start",
            "effective_end",
            "dosage",
        },
        "AllergyIntolerance": {
            "code",
            "code_system",
            "substance",
            "category",
            "clinical_status",
            "verification_status",
            "criticality",
        },
        "Condition": {
            "code",
            "code_system",
            "category",
            "clinical_status",
            "verification_status",
            "onset",
            "abatement",
        },
    }
    technical = {
        "source_record_id",
        "source_version_id",
        "source_last_updated_at",
        "source_recorded_at",
        "patient_source_record_id",
        "effective_time",
    }
    resources: list[ImportResource] = []
    if len(reader.fieldnames) != len(set(reader.fieldnames)):
        raise HTTPException(status_code=422, detail="CSV column names must be unique")
    for row in reader:
        if None in row:
            raise HTTPException(
                status_code=422, detail="CSV row contains more values than the header"
            )
        source_id = (row.get("source_record_id") or "").strip()
        if not source_id:
            raise HTTPException(status_code=422, detail="CSV source_record_id must not be blank")

        def val(key: str) -> str | None:
            value = row.get(key)
            return value.strip() if isinstance(value, str) and value.strip() else None

        payload: dict[str, Any] = {"resourceType": resource_type, "id": source_id}
        patient_ref = val("patient_source_record_id")
        if patient_ref:
            patient_key = "patient" if resource_type == "AllergyIntolerance" else "subject"
            payload[patient_key] = {"reference": f"Patient/{patient_ref}"}
        if resource_type == "Patient":
            active = val("active")
            if active is not None:
                if active.lower() not in {"true", "false"}:
                    raise HTTPException(
                        status_code=422, detail="CSV Patient active must be true or false"
                    )
                payload["active"] = active.lower() == "true"
            for key in ("birthDate", "gender"):
                if val(key) is not None:
                    payload[key] = val(key)
            if val("name") is not None:
                payload["name"] = [{"text": val("name")}]
        elif resource_type == "Encounter":
            if val("status") is not None:
                payload["status"] = val("status")
            if val("class_code") is not None:
                payload["class"] = {
                    "system": "urn:northstar:csv:encounter-class",
                    "code": val("class_code"),
                }
            if val("period_start") or val("period_end"):
                payload["period"] = {
                    k: v
                    for k, v in (("start", val("period_start")), ("end", val("period_end")))
                    if v
                }
        elif resource_type == "Observation":
            if val("code") or val("code_system"):
                coding = {
                    k: v for k, v in (("code", val("code")), ("system", val("code_system"))) if v
                }
                payload["code"] = {"coding": [coding]}
            if val("status") is not None:
                payload["status"] = val("status")
            if val("effective_time") is not None:
                payload["effectiveDateTime"] = val("effective_time")
            value_text = val("value")
            if value_text is not None:
                try:
                    number = float(value_text)
                    if not math.isfinite(number):
                        raise ValueError
                    payload["valueQuantity"] = {
                        "value": number,
                        **({"unit": val("unit")} if val("unit") else {}),
                    }
                except ValueError:
                    payload["valueString"] = value_text
        elif resource_type == "Medication":
            if val("code") or val("code_system"):
                payload["code"] = {
                    "coding": [
                        {
                            k: v
                            for k, v in (("code", val("code")), ("system", val("code_system")))
                            if v
                        }
                    ]
                }
            if val("status") is not None:
                payload["status"] = val("status")
            if val("form") is not None:
                payload["form"] = {"text": val("form")}
        elif resource_type == "MedicationStatement":
            if val("status") is not None:
                payload["status"] = val("status")
            if val("medication") is not None:
                payload["medicationCodeableConcept"] = {"text": val("medication")}
            if val("effective_start") or val("effective_end"):
                payload["effectivePeriod"] = {
                    k: v
                    for k, v in (("start", val("effective_start")), ("end", val("effective_end")))
                    if v
                }
            if val("dosage") is not None:
                payload["dosage"] = [{"text": val("dosage")}]
        elif resource_type == "AllergyIntolerance":
            code_concept: dict[str, Any] = {}
            if val("code") or val("code_system"):
                code_concept["coding"] = [
                    {k: v for k, v in (("code", val("code")), ("system", val("code_system"))) if v}
                ]
            if val("substance") is not None:
                code_concept["text"] = val("substance")
            if code_concept:
                payload["code"] = code_concept
            if val("category") is not None:
                payload["category"] = [val("category")]
            if val("clinical_status") is not None:
                payload["clinicalStatus"] = {"text": val("clinical_status")}
            if val("verification_status") is not None:
                payload["verificationStatus"] = {"text": val("verification_status")}
            if val("criticality") is not None:
                payload["criticality"] = val("criticality")
        elif resource_type == "Condition":
            if val("code") or val("code_system"):
                payload["code"] = {
                    "coding": [
                        {
                            k: v
                            for k, v in (("code", val("code")), ("system", val("code_system")))
                            if v
                        }
                    ]
                }
            if val("category") is not None:
                payload["category"] = [{"text": val("category")}]
            if val("clinical_status") is not None:
                payload["clinicalStatus"] = {"text": val("clinical_status")}
            if val("verification_status") is not None:
                payload["verificationStatus"] = {"text": val("verification_status")}
            if val("onset") is not None:
                payload["onsetDateTime"] = val("onset")
            if val("abatement") is not None:
                payload["abatementDateTime"] = val("abatement")

        unmapped = sorted(
            key
            for key in row
            if isinstance(key, str)
            and key not in technical
            and key not in allowed_columns[resource_type]
        )
        if unmapped:
            payload["_unmapped_columns"] = unmapped
        source_payload = {key: value for key, value in row.items() if key is not None}
        resources.append(
            ImportResource(
                resource_type=cast(ResourceType, resource_type),
                source_record_id=source_id,
                source_version_id=val("source_version_id"),
                source_last_updated_at=val("source_last_updated_at"),
                source_recorded_at=val("source_recorded_at"),
                effective_time=val("effective_time"),
                payload=payload,
                source_payload=source_payload,
            )
        )
    return ImportEnvelope(
        source_system=source_system,
        data_classification="synthetic",
        transform_version=TRANSFORM_VERSION,
        resources=resources,
    )


def _patient_source_id(item: ImportResource) -> str:
    if item.resource_type == "Patient":
        return item.source_record_id
    payload = item.payload
    if isinstance(payload.get("patient_source_record_id"), str):
        return payload["patient_source_record_id"]
    subject = payload.get("subject") or payload.get("patient")
    reference = subject.get("reference") if isinstance(subject, dict) else None
    if not isinstance(reference, str) or not reference:
        raise HTTPException(
            status_code=422, detail=f"{item.resource_type} requires a patient reference"
        )
    if reference.startswith(("http://", "https://", "//")):
        raise HTTPException(status_code=422, detail="External FHIR references are not fetched")
    parts = reference.split("/")
    if len(parts) == 2 and parts[0] == "Patient":
        return parts[1]
    raise HTTPException(
        status_code=422, detail="Patient reference must be a local Patient/id reference"
    )


def _find_patient_id(
    db: Session, tenant_id: str, source_system: str, source_id: str, site_id: str | None
) -> str | None:
    """Like _extract_patient_id, but returns None when the patient is not imported (quarantine path).

    A patient that exists in a different site scope still fails closed (HTTP 422).
    """
    row = db.scalar(
        select(Patient).where(
            Patient.tenant_id == tenant_id,
            Patient.source_system == source_system,
            Patient.source_patient_id == source_id,
        )
    )
    if row is None:
        return None
    if row.site_id != site_id:
        raise HTTPException(
            status_code=422, detail="Referenced Patient belongs to a different site scope"
        )
    return row.id


def _extract_patient_id(
    db: Session, tenant_id: str, source_system: str, source_id: str, site_id: str | None
) -> str:
    row = db.scalar(
        select(Patient).where(
            Patient.tenant_id == tenant_id,
            Patient.source_system == source_system,
            Patient.source_patient_id == source_id,
        )
    )
    if row is None:
        raise HTTPException(
            status_code=422, detail="Referenced Patient is not imported for this source"
        )
    if row.site_id != site_id:
        raise HTTPException(
            status_code=422, detail="Referenced Patient belongs to a different site scope"
        )
    return row.id


def _quality_flags(
    item: ImportResource,
    source_id: str,
    patient_id: str | None,
    tenant_id: str,
    source_record_id: str,
) -> list[DataQualityFlag]:
    flags: list[DataQualityFlag] = []
    if item.resource_type == "Observation":

        def add_observation_flag(flag_code: str, field_path: str, reason: str) -> None:
            flags.append(
                DataQualityFlag(
                    id=str(uuid4()),
                    tenant_id=tenant_id,
                    patient_id=patient_id,
                    source_record_id=source_record_id,
                    resource_type=item.resource_type,
                    flag_code=flag_code,
                    field_path=field_path,
                    reason=reason,
                    source_refs=[source_id],
                    policy_version=TRANSFORM_VERSION,
                )
            )

        code = item.payload.get("code")
        codings = code.get("coding") if isinstance(code, dict) else None
        if not isinstance(codings, list) or not codings:
            add_observation_flag("missing", "code.coding", "FHIR Observation code coding is absent")

        value_fields = (
            "valueQuantity",
            "valueString",
            "valueCodeableConcept",
            "valueBoolean",
            "valueInteger",
            "valueRange",
            "valueRatio",
            "valueSampledData",
            "valueTime",
            "valueDateTime",
            "valuePeriod",
        )
        if not any(
            field in item.payload and item.payload[field] is not None for field in value_fields
        ):
            add_observation_flag(
                "missing", "value[x]", "FHIR Observation has no supported value[x] field"
            )

        quantity = item.payload.get("valueQuantity")
        if isinstance(quantity, dict):
            if "value" not in quantity:
                add_observation_flag(
                    "missing", "valueQuantity.value", "FHIR Quantity value is absent"
                )
            else:
                number = quantity.get("value")
                if (
                    isinstance(number, bool)
                    or not isinstance(number, (int, float))
                    or not math.isfinite(number)
                ):
                    add_observation_flag(
                        "implausible",
                        "valueQuantity.value",
                        "FHIR Quantity value is not a finite JSON number",
                    )

        effective = (
            item.payload.get("effectiveDateTime")
            or item.payload.get("effectivePeriod")
            or item.effective_time
        )
        effective_start = effective.get("start") if isinstance(effective, dict) else effective
        if isinstance(effective_start, str) and "T" in effective_start:
            parsed_effective = _effective_timestamp(item)
            if parsed_effective is None:
                add_observation_flag(
                    "implausible",
                    "effective[x]",
                    "Timestamp contains a time but is invalid or has no explicit timezone",
                )
            elif parsed_effective > datetime.now(timezone.utc) + timedelta(minutes=5):
                add_observation_flag(
                    "implausible",
                    "effective[x]",
                    "Observation effective timestamp is in the future",
                )
    unmapped_columns = item.payload.get("_unmapped_columns")
    if isinstance(unmapped_columns, list) and unmapped_columns:
        flags.append(
            DataQualityFlag(
                id=str(uuid4()),
                tenant_id=tenant_id,
                patient_id=patient_id,
                source_record_id=source_record_id,
                resource_type=item.resource_type,
                flag_code="unmapped",
                field_path=None,
                reason="CSV columns have no configured canonical mapping: "
                + ", ".join(str(v) for v in unmapped_columns[:20]),
                source_refs=[source_id],
                policy_version=TRANSFORM_VERSION,
            )
        )
    return flags


def _effective_timestamp(item: ImportResource) -> datetime | None:
    value: Any = item.effective_time
    if value is None:
        value = item.payload.get("effectiveDateTime") or item.payload.get("effectivePeriod")
    if isinstance(value, dict):
        value = value.get("start")
    if not isinstance(value, str) or "T" not in value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def _freshness_flag(
    db: Session,
    *,
    item: ImportResource,
    tenant_id: str,
    source_system: str,
    patient_id: str | None,
    source_record_id: str,
) -> DataQualityFlag | None:
    policy = db.scalar(
        select(SourceFreshnessPolicy).where(
            SourceFreshnessPolicy.tenant_id == tenant_id,
            SourceFreshnessPolicy.source_system == source_system,
            SourceFreshnessPolicy.resource_type == item.resource_type,
            SourceFreshnessPolicy.active.is_(True),
        )
    )
    effective_at = _effective_timestamp(item)
    if policy is None or effective_at is None:
        return None
    age_seconds = (datetime.now(timezone.utc) - effective_at).total_seconds()
    if age_seconds <= policy.max_age_seconds:
        return None
    return DataQualityFlag(
        id=str(uuid4()),
        tenant_id=tenant_id,
        patient_id=patient_id,
        source_record_id=source_record_id,
        resource_type=item.resource_type,
        flag_code="stale",
        field_path="effective[x]",
        reason=f"Source-specific freshness policy exceeded ({policy.max_age_seconds} seconds)",
        source_refs=[item.source_record_id],
        policy_version=policy.policy_version,
    )


def _record_observation_conflicts(
    db: Session,
    *,
    observation: Observation,
    source_record_id: str,
    source_external_id: str,
    tenant_id: str,
) -> None:
    candidates = db.scalars(
        select(Observation).where(
            Observation.tenant_id == tenant_id,
            Observation.patient_id == observation.patient_id,
            Observation.code_system == observation.code_system,
            Observation.code == observation.code,
            Observation.effective_at == observation.effective_at,
            Observation.id != observation.id,
        )
    ).all()
    for candidate in candidates:
        if canonical_json(candidate.value_data) == canonical_json(observation.value_data):
            continue
        existing_flag = db.scalar(
            select(DataQualityFlag.id).where(
                DataQualityFlag.tenant_id == tenant_id,
                DataQualityFlag.source_record_id == source_record_id,
                DataQualityFlag.flag_code == "conflict",
                DataQualityFlag.resource_internal_id == observation.id,
            )
        )
        if existing_flag is None:
            db.add(
                DataQualityFlag(
                    id=str(uuid4()),
                    tenant_id=tenant_id,
                    patient_id=observation.patient_id,
                    source_record_id=source_record_id,
                    resource_type="Observation",
                    resource_internal_id=observation.id,
                    flag_code="conflict",
                    field_path="value[x]",
                    reason="Another source record for the same patient, code and effective time has a different value",
                    source_refs=[source_external_id, candidate.source_record_id],
                    policy_version=TRANSFORM_VERSION,
                )
            )
        candidate_flag = db.scalar(
            select(DataQualityFlag.id).where(
                DataQualityFlag.tenant_id == tenant_id,
                DataQualityFlag.source_record_id == candidate.source_record_id,
                DataQualityFlag.flag_code == "conflict",
                DataQualityFlag.resource_internal_id == candidate.id,
            )
        )
        if candidate_flag is None:
            db.add(
                DataQualityFlag(
                    id=str(uuid4()),
                    tenant_id=tenant_id,
                    patient_id=candidate.patient_id,
                    source_record_id=candidate.source_record_id,
                    resource_type="Observation",
                    resource_internal_id=candidate.id,
                    flag_code="conflict",
                    field_path="value[x]",
                    reason="Another source record for the same patient, code and effective time has a different value",
                    source_refs=[source_external_id, candidate.source_record_id],
                    policy_version=TRANSFORM_VERSION,
                )
            )


def import_envelope(
    db: Session,
    *,
    envelope: ImportEnvelope,
    tenant_id: str,
    site_id: str | None,
    actor_sub: str,
    correlation_id: str,
    idempotency_key: str,
    import_format: str,
) -> dict[str, Any]:
    if not idempotency_key or len(idempotency_key) > 120:
        raise HTTPException(status_code=400, detail="A valid Idempotency-Key header is required")
    if not envelope.resources:
        raise HTTPException(status_code=422, detail="Import must contain at least one resource")
    if site_id:
        site = db.scalar(
            select(Site).where(
                Site.id == site_id, Site.tenant_id == tenant_id, Site.status == "active"
            )
        )
        if site is None:
            raise HTTPException(
                status_code=403, detail="Selected site is unavailable for this tenant"
            )

    payload_hash = digest(envelope.model_dump(mode="json"))
    existing_batch = db.scalar(
        select(ImportBatch).where(
            ImportBatch.tenant_id == tenant_id,
            ImportBatch.idempotency_key == idempotency_key,
        )
    )
    if existing_batch:
        if existing_batch.payload_sha256 != payload_hash:
            raise HTTPException(
                status_code=409, detail="Idempotency key was already used for a different payload"
            )
        return {
            "batch_id": existing_batch.id,
            "status": existing_batch.status,
            "accepted_count": existing_batch.accepted_count,
            "duplicate_count": existing_batch.duplicate_count,
            "rejected_count": existing_batch.rejected_count,
            "replayed": True,
        }

    batch_id = str(uuid4())
    batch = ImportBatch(
        id=batch_id,
        tenant_id=tenant_id,
        site_id=site_id,
        actor_sub=actor_sub,
        source_system=envelope.source_system,
        import_format=import_format,
        schema_version=envelope.schema_version,
        transform_version=envelope.transform_version,
        idempotency_key=idempotency_key,
        payload_sha256=payload_hash,
        status="completed",
        accepted_count=0,
        duplicate_count=0,
        rejected_count=0,
        correlation_id=correlation_id,
    )
    db.add(batch)
    db.flush()

    # Patient records are inserted first so Bundle order cannot cause forward-reference failures.
    ordered = sorted(
        envelope.resources,
        key=lambda r: (
            0
            if r.resource_type == "Patient"
            else 1
            if r.resource_type == "Encounter"
            else 2
            if r.resource_type == "Medication"
            else 3
        ),
    )
    source_ids: dict[str, str] = {}
    accepted = 0
    quarantined = 0
    duplicates = 0
    for item in ordered:
        raw = {key: value for key, value in item.payload.items() if key != "_unmapped_columns"}
        source_id = item.source_record_id
        declared_type = raw.get("resourceType")
        if declared_type is not None and declared_type != item.resource_type:
            raise HTTPException(
                status_code=422, detail="Payload resourceType does not match envelope"
            )
        if raw.get("id") is not None and raw.get("id") != source_id:
            raise HTTPException(
                status_code=422, detail="Payload id does not match source_record_id"
            )
        if import_format == "json" and declared_type != item.resource_type:
            raise HTTPException(
                status_code=422, detail="Canonical JSON payload must declare its resourceType"
            )
        source_payload = item.source_payload if item.source_payload is not None else raw
        raw_hash = digest(source_payload)
        source_version = item.source_version_id or raw_hash
        prior_version_id = db.scalar(
            select(SourceRecord.id)
            .where(
                SourceRecord.tenant_id == tenant_id,
                SourceRecord.source_system == envelope.source_system,
                SourceRecord.source_resource_type == item.resource_type,
                SourceRecord.source_record_id == source_id,
            )
            .limit(1)
        )
        source = db.scalar(
            select(SourceRecord).where(
                SourceRecord.tenant_id == tenant_id,
                SourceRecord.source_system == envelope.source_system,
                SourceRecord.source_resource_type == item.resource_type,
                SourceRecord.source_record_id == source_id,
                SourceRecord.source_version_id == source_version,
                SourceRecord.payload_sha256 == raw_hash,
            )
        )
        if source:
            source_ids[f"{item.resource_type}/{source_id}"] = source.id
            duplicates += 1
            continue
        source_record_id = str(uuid4())
        source = SourceRecord(
            id=source_record_id,
            tenant_id=tenant_id,
            import_batch_id=batch_id,
            source_system=envelope.source_system,
            source_resource_type=item.resource_type,
            source_record_id=source_id,
            source_version_id=source_version,
            source_last_updated_at=item.source_last_updated_at,
            source_recorded_at=item.source_recorded_at,
            effective_time=_temporal_lexical(item.effective_time),
            payload_sha256=raw_hash,
            transform_version=envelope.transform_version,
            original_payload=source_payload,
        )
        db.add(source)
        db.flush()
        source_ids[f"{item.resource_type}/{source_id}"] = source_record_id
        if prior_version_id is not None:
            existing_patient_id = None
            if item.resource_type == "Patient":
                existing_patient = db.scalar(
                    select(Patient).where(
                        Patient.tenant_id == tenant_id,
                        Patient.source_system == envelope.source_system,
                        Patient.source_patient_id == source_id,
                    )
                )
                if existing_patient is not None and existing_patient.site_id != site_id:
                    raise HTTPException(
                        status_code=409,
                        detail="Patient source identity is already assigned to a different site",
                    )
                existing_patient_id = existing_patient.id if existing_patient is not None else None
            else:
                patient_source_id = _patient_source_id(item)
                existing_patient_id = _extract_patient_id(
                    db, tenant_id, envelope.source_system, patient_source_id, site_id
                )
            db.add(
                DataQualityFlag(
                    id=str(uuid4()),
                    tenant_id=tenant_id,
                    patient_id=existing_patient_id,
                    source_record_id=source_record_id,
                    resource_type=item.resource_type,
                    flag_code="conflict",
                    field_path=None,
                    reason="A changed source version was retained, but version ordering is not established; the prior canonical projection was left unchanged",
                    source_refs=[source_id],
                    policy_version=envelope.transform_version,
                )
            )
            accepted += 1
            continue
        quality_patient_id: str | None = None
        if item.resource_type == "Patient":
            patient = db.scalar(
                select(Patient).where(
                    Patient.tenant_id == tenant_id,
                    Patient.source_system == envelope.source_system,
                    Patient.source_patient_id == source_id,
                )
            )
            if patient:
                if patient.site_id != site_id:
                    raise HTTPException(
                        status_code=409,
                        detail="Patient source identity is already assigned to a different site",
                    )
                patient.source_record_id = source_record_id
                patient.resource_data = raw
                patient.updated_at = datetime.now(timezone.utc)
            else:
                patient = Patient(
                    id=str(uuid4()),
                    tenant_id=tenant_id,
                    site_id=site_id,
                    source_system=envelope.source_system,
                    source_patient_id=source_id,
                    source_record_id=source_record_id,
                    synthetic=True,
                    resource_data=raw,
                )
                db.add(patient)
            db.flush()
            quality_patient_id = patient.id
        elif item.resource_type == "Medication":
            existing_medication = db.scalar(
                select(Medication).where(
                    Medication.tenant_id == tenant_id,
                    Medication.source_system == envelope.source_system,
                    Medication.source_record_id == source_record_id,
                )
            )
            values = dict(
                tenant_id=tenant_id,
                site_id=site_id,
                source_system=envelope.source_system,
                source_record_id=source_record_id,
                resource_data=raw,
            )
            if existing_medication is None:
                db.add(Medication(id=str(uuid4()), **values))
            else:
                for key, value in values.items():
                    setattr(existing_medication, key, value)
        else:
            patient_source_id = _patient_source_id(item)
            matched_patient_id = _find_patient_id(
                db, tenant_id, envelope.source_system, patient_source_id, site_id
            )
            if matched_patient_id is None:
                # M12 item 2: keep the raw record for audit, do not project it, flag it explicitly.
                db.add(
                    DataQualityFlag(
                        id=str(uuid4()),
                        tenant_id=tenant_id,
                        patient_id=None,
                        source_record_id=source_record_id,
                        resource_type=item.resource_type,
                        flag_code="unmatched_patient",
                        field_path=None,
                        reason=(
                            f"Referenced Patient {patient_source_id} is not imported for this source; "
                            "the resource is quarantined and was not added to the patient context"
                        ),
                        source_refs=[source_id],
                        policy_version=envelope.transform_version,
                    )
                )
                quarantined += 1
                continue
            patient_id = matched_patient_id
            quality_patient_id = patient_id
            encounter_id = None
            encounter_reference = raw.get("encounter") or raw.get("context")
            if isinstance(encounter_reference, dict):
                reference = encounter_reference.get("reference")
                if isinstance(reference, str):
                    if reference.startswith(("http://", "https://", "//")):
                        raise HTTPException(
                            status_code=422,
                            detail="External FHIR encounter references are not fetched",
                        )
                    parts = reference.split("/")
                    if len(parts) != 2 or parts[0] != "Encounter":
                        raise HTTPException(
                            status_code=422, detail="Encounter reference must be Encounter/id"
                        )
                    encounter_projection = db.scalar(
                        select(Encounter)
                        .join(SourceRecord, SourceRecord.id == Encounter.source_record_id)
                        .where(
                            Encounter.tenant_id == tenant_id,
                            Encounter.source_system == envelope.source_system,
                            SourceRecord.source_record_id == parts[1],
                        )
                    )
                    if (
                        encounter_projection is None
                        or encounter_projection.patient_id != patient_id
                    ):
                        raise HTTPException(
                            status_code=422,
                            detail="Encounter reference is unresolved or belongs to another Patient",
                        )
                    encounter_id = encounter_projection.id
            if item.resource_type == "Encounter":
                encounter_projection = db.scalar(
                    select(Encounter).where(
                        Encounter.tenant_id == tenant_id,
                        Encounter.source_system == envelope.source_system,
                        Encounter.source_record_id == source_id,
                    )
                )
                values = dict(
                    tenant_id=tenant_id,
                    site_id=site_id,
                    source_system=envelope.source_system,
                    source_record_id=source_record_id,
                    patient_id=patient_id,
                    status=raw.get("status"),
                    period_start=(raw.get("period") or {}).get("start"),
                    period_end=(raw.get("period") or {}).get("end"),
                    resource_data=raw,
                )
                if encounter_projection:
                    for key, value in values.items():
                        setattr(encounter_projection, key, value)
                else:
                    db.add(Encounter(id=str(uuid4()), **values))
            elif item.resource_type == "Observation":
                code_system, code = _first_coding(raw.get("code"))
                quantity_value = raw.get("valueQuantity")
                quantity: dict[str, Any] = {}
                if isinstance(quantity_value, dict):
                    quantity = quantity_value
                effective = (
                    raw.get("effectiveDateTime")
                    or raw.get("effectivePeriod")
                    or item.effective_time
                )
                observation_projection = db.scalar(
                    select(Observation).where(
                        Observation.tenant_id == tenant_id,
                        Observation.source_system == envelope.source_system,
                        Observation.source_record_id == source_id,
                    )
                )
                values = dict(
                    tenant_id=tenant_id,
                    site_id=site_id,
                    source_system=envelope.source_system,
                    source_record_id=source_record_id,
                    patient_id=patient_id,
                    encounter_id=encounter_id,
                    code_system=code_system,
                    code=code,
                    effective_at=_temporal_lexical(effective),
                    value_data=raw.get("valueQuantity")
                    or raw.get("valueString")
                    or raw.get("valueCodeableConcept")
                    or raw.get("valueBoolean"),
                    original_unit=quantity.get("unit"),
                    normalized_value=None,
                    normalized_unit=None,
                    resource_data=raw,
                )
                if observation_projection:
                    for key, value in values.items():
                        setattr(observation_projection, key, value)
                else:
                    db.add(Observation(id=str(uuid4()), **values))
            elif item.resource_type == "MedicationStatement":
                period = raw.get("effectivePeriod") or {}
                medication_id = None
                medication_reference = raw.get("medicationReference")
                if isinstance(medication_reference, dict):
                    reference = medication_reference.get("reference")
                    if isinstance(reference, str):
                        if reference.startswith(("http://", "https://", "//")):
                            raise HTTPException(
                                status_code=422,
                                detail="External FHIR Medication references are not fetched",
                            )
                        parts = reference.split("/")
                        if len(parts) != 2 or parts[0] != "Medication":
                            raise HTTPException(
                                status_code=422, detail="Medication reference must be Medication/id"
                            )
                        medication_source = db.scalar(
                            select(SourceRecord).where(
                                SourceRecord.tenant_id == tenant_id,
                                SourceRecord.source_system == envelope.source_system,
                                SourceRecord.source_resource_type == "Medication",
                                SourceRecord.source_record_id == parts[1],
                            )
                        )
                        if medication_source is None:
                            raise HTTPException(
                                status_code=422, detail="Medication reference is unresolved"
                            )
                        medication = db.scalar(
                            select(Medication).where(
                                Medication.tenant_id == tenant_id,
                                Medication.source_system == envelope.source_system,
                                Medication.source_record_id == medication_source.id,
                            )
                        )
                        if medication is None:
                            raise HTTPException(
                                status_code=422, detail="Medication reference is unresolved"
                            )
                        medication_id = medication.id
                medication_projection = db.scalar(
                    select(MedicationStatement).where(
                        MedicationStatement.tenant_id == tenant_id,
                        MedicationStatement.source_system == envelope.source_system,
                        MedicationStatement.source_record_id == source_id,
                    )
                )
                values = dict(
                    tenant_id=tenant_id,
                    site_id=site_id,
                    source_system=envelope.source_system,
                    source_record_id=source_record_id,
                    patient_id=patient_id,
                    encounter_id=encounter_id,
                    medication_id=medication_id,
                    status=raw.get("status"),
                    effective_start=period.get("start") or raw.get("effectiveDateTime"),
                    effective_end=period.get("end"),
                    resource_data=raw,
                )
                if medication_projection:
                    for key, value in values.items():
                        setattr(medication_projection, key, value)
                else:
                    db.add(MedicationStatement(id=str(uuid4()), **values))
            elif item.resource_type == "AllergyIntolerance":
                allergy_projection = db.scalar(
                    select(AllergyIntolerance).where(
                        AllergyIntolerance.tenant_id == tenant_id,
                        AllergyIntolerance.source_system == envelope.source_system,
                        AllergyIntolerance.source_record_id == source_id,
                    )
                )
                values = dict(
                    tenant_id=tenant_id,
                    site_id=site_id,
                    source_system=envelope.source_system,
                    source_record_id=source_record_id,
                    patient_id=patient_id,
                    resource_data=raw,
                )
                if allergy_projection:
                    for key, value in values.items():
                        setattr(allergy_projection, key, value)
                else:
                    db.add(AllergyIntolerance(id=str(uuid4()), **values))
            elif item.resource_type == "Condition":
                condition_projection = db.scalar(
                    select(Condition).where(
                        Condition.tenant_id == tenant_id,
                        Condition.source_system == envelope.source_system,
                        Condition.source_record_id == source_id,
                    )
                )
                values = dict(
                    tenant_id=tenant_id,
                    site_id=site_id,
                    source_system=envelope.source_system,
                    source_record_id=source_record_id,
                    patient_id=patient_id,
                    encounter_id=encounter_id,
                    resource_data=raw,
                )
                if condition_projection:
                    for key, value in values.items():
                        setattr(condition_projection, key, value)
                else:
                    db.add(Condition(id=str(uuid4()), **values))
        db.flush()
        for flag in _quality_flags(
            item,
            source_id,
            quality_patient_id,
            tenant_id,
            source_record_id,
        ):
            db.add(flag)
        stale_flag = _freshness_flag(
            db,
            item=item,
            tenant_id=tenant_id,
            source_system=envelope.source_system,
            patient_id=quality_patient_id,
            source_record_id=source_record_id,
        )
        if stale_flag is not None:
            db.add(stale_flag)
        if item.resource_type == "Observation":
            current_observation = db.scalar(
                select(Observation).where(
                    Observation.tenant_id == tenant_id,
                    Observation.source_record_id == source_record_id,
                )
            )
            if current_observation is not None:
                _record_observation_conflicts(
                    db,
                    observation=current_observation,
                    source_record_id=source_record_id,
                    source_external_id=source_id,
                    tenant_id=tenant_id,
                )
        accepted += 1

    batch.accepted_count = accepted
    batch.duplicate_count = duplicates
    db.flush()
    append_audit_event(
        db,
        tenant_id=tenant_id,
        actor_sub=actor_sub,
        action="patient_context.import",
        resource_type="ImportBatch",
        resource_id=batch_id,
        outcome="success",
        correlation_id=correlation_id,
        metadata={"quarantined_count": quarantined},
    )
    db.commit()
    return {
        "batch_id": batch_id,
        "status": "completed",
        "accepted_count": accepted,
        "duplicate_count": duplicates,
        "rejected_count": quarantined,
        "replayed": False,
    }


def read_patient_context(
    db: Session,
    *,
    tenant_id: str,
    patient_id: str,
    subject: str,
    site_id: str | None,
) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    grant = db.scalar(
        select(PatientAccessGrant).where(
            PatientAccessGrant.tenant_id == tenant_id,
            PatientAccessGrant.patient_id == patient_id,
            PatientAccessGrant.subject == subject,
            PatientAccessGrant.status == "active",
            (PatientAccessGrant.valid_from.is_(None) | (PatientAccessGrant.valid_from <= now)),
            (PatientAccessGrant.valid_until.is_(None) | (PatientAccessGrant.valid_until > now)),
            PatientAccessGrant.site_id == site_id
            if site_id
            else PatientAccessGrant.site_id.is_(None),
        )
    )
    if grant is None:
        raise HTTPException(status_code=404, detail="Patient context is unavailable")
    patient = db.scalar(
        select(Patient).where(
            Patient.id == patient_id,
            Patient.tenant_id == tenant_id,
            Patient.synthetic.is_(True),
            Patient.site_id == site_id if site_id else Patient.site_id.is_(None),
        )
    )
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient context is unavailable")
    source = db.get(SourceRecord, patient.source_record_id)
    flags = db.scalars(
        select(DataQualityFlag)
        .where(DataQualityFlag.tenant_id == tenant_id, DataQualityFlag.patient_id == patient_id)
        .order_by(DataQualityFlag.detected_at.desc())
    ).all()
    return {
        "patient_id": patient.id,
        "source_system": patient.source_system,
        "synthetic": patient.synthetic,
        "resource_data": patient.resource_data,
        "provenance": {
            "source_system": source.source_system if source else None,
            "source_record_id": source.id if source else None,
            "source_resource_type": source.source_resource_type if source else None,
            "source_record_id_external": source.source_record_id if source else None,
            "source_version_id": source.source_version_id if source else None,
            "source_last_updated_at": source.source_last_updated_at if source else None,
            "source_recorded_at": source.source_recorded_at if source else None,
            "effective_time": source.effective_time if source else None,
            "received_at": source.received_at.isoformat() if source else None,
            "payload_sha256": source.payload_sha256 if source else None,
            "transform_version": source.transform_version if source else None,
            "import_batch_id": source.import_batch_id if source else None,
        },
        "data_quality": [
            {
                "code": flag.flag_code,
                "field_path": flag.field_path,
                "reason": flag.reason,
                "detected_at": flag.detected_at.isoformat(),
                "policy_version": flag.policy_version,
            }
            for flag in flags
        ],
    }
