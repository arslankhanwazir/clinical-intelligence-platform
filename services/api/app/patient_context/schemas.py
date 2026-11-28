from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


ResourceType = Literal[
    "Patient",
    "Encounter",
    "Medication",
    "Observation",
    "MedicationStatement",
    "AllergyIntolerance",
    "Condition",
]


class ImportResource(BaseModel):
    model_config = ConfigDict(extra="forbid")

    resource_type: ResourceType
    source_record_id: str = Field(min_length=1, max_length=255)
    source_version_id: str | None = Field(default=None, max_length=160)
    source_last_updated_at: str | None = Field(default=None, max_length=80)
    source_recorded_at: str | None = Field(default=None, max_length=80)
    effective_time: Any | None = None
    payload: dict[str, Any]
    source_payload: dict[str, Any] | None = None

    @field_validator("source_record_id")
    @classmethod
    def trim_source_record_id(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("source_record_id must not be blank")
        return normalized


class ImportEnvelope(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"] = "1.0"
    source_system: str = Field(min_length=1, max_length=120, pattern=r"^[A-Za-z0-9_.:-]+$")
    data_classification: Literal["synthetic"]
    transform_version: str = Field(min_length=1, max_length=80)
    resources: list[ImportResource] = Field(min_length=1, max_length=500)


class ImportResult(BaseModel):
    batch_id: str
    status: str
    accepted_count: int
    duplicate_count: int
    rejected_count: int
    replayed: bool = False


class PatientContextResponse(BaseModel):
    patient_id: str
    source_system: str
    synthetic: bool
    resource_data: dict[str, Any]
    provenance: dict[str, Any]
    data_quality: list[dict[str, Any]] = Field(default_factory=list)


class FreshnessPolicyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_system: str = Field(min_length=1, max_length=120, pattern=r"^[A-Za-z0-9_.:-]+$")
    resource_type: ResourceType
    max_age_seconds: int = Field(ge=1, le=31536000)
    policy_version: str = Field(min_length=1, max_length=80)
    active: bool = True


class AccessGrantRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject: str = Field(min_length=1, max_length=255)
