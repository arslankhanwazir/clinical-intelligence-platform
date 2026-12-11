from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ImportBatch(Base):
    __tablename__ = "import_batches"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_import_batches_tenant_id"),
        UniqueConstraint(
            "tenant_id", "idempotency_key", name="uq_import_batches_tenant_idempotency"
        ),
        Index("ix_import_batches_tenant_received", "tenant_id", "received_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    site_id: Mapped[str | None] = mapped_column(
        ForeignKey("sites.id", ondelete="RESTRICT"), nullable=True
    )
    actor_sub: Mapped[str] = mapped_column(String(255), nullable=False)
    source_system: Mapped[str] = mapped_column(String(120), nullable=False)
    import_format: Mapped[str] = mapped_column(String(30), nullable=False)
    schema_version: Mapped[str] = mapped_column(String(40), nullable=False)
    transform_version: Mapped[str] = mapped_column(String(80), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(120), nullable=False)
    payload_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="completed")
    accepted_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duplicate_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rejected_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    correlation_id: Mapped[str] = mapped_column(String(80), nullable=False)


class SourceRecord(Base):
    __tablename__ = "source_records"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_source_records_tenant_id"),
        UniqueConstraint(
            "tenant_id",
            "source_system",
            "source_resource_type",
            "source_record_id",
            "source_version_id",
            "payload_sha256",
            name="uq_source_records_identity_version_hash",
        ),
        Index(
            "ix_source_records_lookup",
            "tenant_id",
            "source_system",
            "source_resource_type",
            "source_record_id",
        ),
        Index("ix_source_records_batch", "tenant_id", "import_batch_id"),
        ForeignKeyConstraint(
            ["tenant_id", "import_batch_id"],
            ["import_batches.tenant_id", "import_batches.id"],
            ondelete="RESTRICT",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), nullable=False)
    import_batch_id: Mapped[str] = mapped_column(String(36), nullable=False)
    source_system: Mapped[str] = mapped_column(String(120), nullable=False)
    source_resource_type: Mapped[str] = mapped_column(String(60), nullable=False)
    source_record_id: Mapped[str] = mapped_column(String(255), nullable=False)
    source_version_id: Mapped[str] = mapped_column(String(160), nullable=False)
    source_last_updated_at: Mapped[str | None] = mapped_column(String(80), nullable=True)
    source_recorded_at: Mapped[str | None] = mapped_column(String(80), nullable=True)
    effective_time: Mapped[str | None] = mapped_column(String(100), nullable=True)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    payload_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    transform_version: Mapped[str] = mapped_column(String(80), nullable=False)
    original_payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)


class Patient(Base):
    __tablename__ = "patients"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_patients_tenant_id"),
        UniqueConstraint(
            "tenant_id", "source_system", "source_patient_id", name="uq_patients_source_identity"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "source_record_id"],
            ["source_records.tenant_id", "source_records.id"],
            ondelete="RESTRICT",
        ),
        Index("ix_patients_tenant_site", "tenant_id", "site_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    site_id: Mapped[str | None] = mapped_column(
        ForeignKey("sites.id", ondelete="RESTRICT"), nullable=True
    )
    source_system: Mapped[str] = mapped_column(String(120), nullable=False)
    source_patient_id: Mapped[str] = mapped_column(String(255), nullable=False)
    source_record_id: Mapped[str] = mapped_column(String(36), nullable=False)
    synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    resource_data: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )


class Encounter(Base):
    __tablename__ = "encounters"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_encounters_tenant_id"),
        UniqueConstraint(
            "tenant_id", "source_system", "source_record_id", name="uq_encounters_source"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "patient_id"], ["patients.tenant_id", "patients.id"], ondelete="RESTRICT"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "source_record_id"],
            ["source_records.tenant_id", "source_records.id"],
            ondelete="RESTRICT",
        ),
        Index("ix_encounters_patient", "tenant_id", "patient_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), nullable=False)
    site_id: Mapped[str | None] = mapped_column(
        ForeignKey("sites.id", ondelete="RESTRICT"), nullable=True
    )
    source_system: Mapped[str] = mapped_column(String(120), nullable=False)
    source_record_id: Mapped[str] = mapped_column(String(36), nullable=False)
    patient_id: Mapped[str] = mapped_column(String(36), nullable=False)
    status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    period_start: Mapped[str | None] = mapped_column(String(80), nullable=True)
    period_end: Mapped[str | None] = mapped_column(String(80), nullable=True)
    resource_data: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class Observation(Base):
    __tablename__ = "observations"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_observations_tenant_id"),
        UniqueConstraint(
            "tenant_id", "source_system", "source_record_id", name="uq_observations_source"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "patient_id"], ["patients.tenant_id", "patients.id"], ondelete="RESTRICT"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "encounter_id"],
            ["encounters.tenant_id", "encounters.id"],
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "source_record_id"],
            ["source_records.tenant_id", "source_records.id"],
            ondelete="RESTRICT",
        ),
        Index("ix_observations_patient_effective", "tenant_id", "patient_id", "effective_at"),
        Index("ix_observations_code", "tenant_id", "code_system", "code"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), nullable=False)
    site_id: Mapped[str | None] = mapped_column(
        ForeignKey("sites.id", ondelete="RESTRICT"), nullable=True
    )
    source_system: Mapped[str] = mapped_column(String(120), nullable=False)
    source_record_id: Mapped[str] = mapped_column(String(36), nullable=False)
    patient_id: Mapped[str] = mapped_column(String(36), nullable=False)
    encounter_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    code_system: Mapped[str | None] = mapped_column(String(255), nullable=True)
    code: Mapped[str | None] = mapped_column(String(255), nullable=True)
    effective_at: Mapped[str | None] = mapped_column(String(100), nullable=True)
    value_data: Mapped[Any | None] = mapped_column(JSON, nullable=True)
    original_unit: Mapped[str | None] = mapped_column(String(100), nullable=True)
    normalized_value: Mapped[Any | None] = mapped_column(JSON, nullable=True)
    normalized_unit: Mapped[str | None] = mapped_column(String(100), nullable=True)
    resource_data: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class Medication(Base):
    """Medication product definition; not evidence a patient takes it."""

    __tablename__ = "medications"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_medications_tenant_id"),
        UniqueConstraint(
            "tenant_id", "source_system", "source_record_id", name="uq_medications_source"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "source_record_id"],
            ["source_records.tenant_id", "source_records.id"],
            ondelete="RESTRICT",
        ),
        Index("ix_medications_source", "tenant_id", "source_system", "source_record_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), nullable=False)
    site_id: Mapped[str | None] = mapped_column(
        ForeignKey("sites.id", ondelete="RESTRICT"), nullable=True
    )
    source_system: Mapped[str] = mapped_column(String(120), nullable=False)
    source_record_id: Mapped[str] = mapped_column(String(36), nullable=False)
    resource_data: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class MedicationStatement(Base):
    __tablename__ = "medication_statements"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_medication_statements_tenant_id"),
        UniqueConstraint(
            "tenant_id", "source_system", "source_record_id", name="uq_medication_statements_source"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "patient_id"], ["patients.tenant_id", "patients.id"], ondelete="RESTRICT"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "encounter_id"],
            ["encounters.tenant_id", "encounters.id"],
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "source_record_id"],
            ["source_records.tenant_id", "source_records.id"],
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "medication_id"],
            ["medications.tenant_id", "medications.id"],
            ondelete="RESTRICT",
        ),
        Index("ix_medication_statements_patient", "tenant_id", "patient_id"),
        Index("ix_medication_statements_medication", "tenant_id", "medication_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), nullable=False)
    site_id: Mapped[str | None] = mapped_column(
        ForeignKey("sites.id", ondelete="RESTRICT"), nullable=True
    )
    source_system: Mapped[str] = mapped_column(String(120), nullable=False)
    source_record_id: Mapped[str] = mapped_column(String(36), nullable=False)
    patient_id: Mapped[str] = mapped_column(String(36), nullable=False)
    encounter_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    medication_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    effective_start: Mapped[str | None] = mapped_column(String(80), nullable=True)
    effective_end: Mapped[str | None] = mapped_column(String(80), nullable=True)
    resource_data: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class AllergyIntolerance(Base):
    __tablename__ = "allergy_intolerances"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_allergy_intolerances_tenant_id"),
        UniqueConstraint(
            "tenant_id", "source_system", "source_record_id", name="uq_allergy_intolerances_source"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "patient_id"], ["patients.tenant_id", "patients.id"], ondelete="RESTRICT"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "source_record_id"],
            ["source_records.tenant_id", "source_records.id"],
            ondelete="RESTRICT",
        ),
        Index("ix_allergy_intolerances_patient", "tenant_id", "patient_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), nullable=False)
    site_id: Mapped[str | None] = mapped_column(
        ForeignKey("sites.id", ondelete="RESTRICT"), nullable=True
    )
    source_system: Mapped[str] = mapped_column(String(120), nullable=False)
    source_record_id: Mapped[str] = mapped_column(String(36), nullable=False)
    patient_id: Mapped[str] = mapped_column(String(36), nullable=False)
    resource_data: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class Condition(Base):
    __tablename__ = "conditions"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_conditions_tenant_id"),
        UniqueConstraint(
            "tenant_id", "source_system", "source_record_id", name="uq_conditions_source"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "patient_id"], ["patients.tenant_id", "patients.id"], ondelete="RESTRICT"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "encounter_id"],
            ["encounters.tenant_id", "encounters.id"],
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "source_record_id"],
            ["source_records.tenant_id", "source_records.id"],
            ondelete="RESTRICT",
        ),
        Index("ix_conditions_patient", "tenant_id", "patient_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), nullable=False)
    site_id: Mapped[str | None] = mapped_column(
        ForeignKey("sites.id", ondelete="RESTRICT"), nullable=True
    )
    source_system: Mapped[str] = mapped_column(String(120), nullable=False)
    source_record_id: Mapped[str] = mapped_column(String(36), nullable=False)
    patient_id: Mapped[str] = mapped_column(String(36), nullable=False)
    encounter_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    resource_data: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class PatientAccessGrant(Base):
    __tablename__ = "patient_access_grants"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_patient_access_grants_tenant_id"),
        ForeignKeyConstraint(
            ["tenant_id", "patient_id"], ["patients.tenant_id", "patients.id"], ondelete="CASCADE"
        ),
        Index("ix_patient_access_subject", "tenant_id", "subject", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), nullable=False)
    patient_id: Mapped[str] = mapped_column(String(36), nullable=False)
    site_id: Mapped[str | None] = mapped_column(
        ForeignKey("sites.id", ondelete="RESTRICT"), nullable=True
    )
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="active")
    valid_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class DataQualityFlag(Base):
    __tablename__ = "data_quality_flags"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_data_quality_flags_tenant_id"),
        ForeignKeyConstraint(
            ["tenant_id", "patient_id"], ["patients.tenant_id", "patients.id"], ondelete="CASCADE"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "source_record_id"],
            ["source_records.tenant_id", "source_records.id"],
            ondelete="RESTRICT",
        ),
        Index("ix_data_quality_patient", "tenant_id", "patient_id", "detected_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), nullable=False)
    patient_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    source_record_id: Mapped[str] = mapped_column(String(36), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(60), nullable=False)
    resource_internal_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    flag_code: Mapped[str] = mapped_column(String(30), nullable=False)
    field_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    reason: Mapped[str] = mapped_column(String(255), nullable=False)
    source_refs: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    policy_version: Mapped[str] = mapped_column(String(80), nullable=False)
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class SourceFreshnessPolicy(Base):
    __tablename__ = "source_freshness_policies"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "source_system",
            "resource_type",
            name="uq_source_freshness_policy_source_resource",
        ),
        Index("ix_source_freshness_policy_active", "tenant_id", "active"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    source_system: Mapped[str] = mapped_column(String(120), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(60), nullable=False)
    max_age_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    policy_version: Mapped[str] = mapped_column(String(80), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    updated_by: Mapped[str] = mapped_column(String(255), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )


M5_TABLES = [
    ImportBatch.__table__,
    SourceRecord.__table__,
    Patient.__table__,
    Encounter.__table__,
    Observation.__table__,
    Medication.__table__,
    MedicationStatement.__table__,
    AllergyIntolerance.__table__,
    Condition.__table__,
    PatientAccessGrant.__table__,
    DataQualityFlag.__table__,
    SourceFreshnessPolicy.__table__,
]


class PatientContextReplay(Base):
    """Immutable, tenant-scoped capture of a synthetic encounter context for later review."""

    __tablename__ = "patient_context_replays"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_patient_context_replays_tenant_id"),
        ForeignKeyConstraint(
            ["tenant_id", "patient_id"],
            ["patients.tenant_id", "patients.id"],
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "encounter_id"],
            ["encounters.tenant_id", "encounters.id"],
            ondelete="RESTRICT",
        ),
        Index(
            "ix_patient_context_replays_tenant_patient_created",
            "tenant_id",
            "patient_id",
            "created_at",
        ),
        Index(
            "ix_patient_context_replays_tenant_encounter",
            "tenant_id",
            "encounter_id",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), nullable=False)
    patient_id: Mapped[str] = mapped_column(String(36), nullable=False)
    encounter_id: Mapped[str] = mapped_column(String(36), nullable=False)
    actor_sub: Mapped[str] = mapped_column(String(255), nullable=False)
    request_id: Mapped[str] = mapped_column(String(80), nullable=False)
    scope: Mapped[str] = mapped_column(String(80), nullable=False)
    snapshot_version: Mapped[str] = mapped_column(String(80), nullable=False)
    snapshot_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    resource_count: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
