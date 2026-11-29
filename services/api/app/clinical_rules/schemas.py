from datetime import date, datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class RulePackState(StrEnum):
    DRAFT = "draft"
    IN_REVIEW = "in_review"
    APPROVED = "approved"
    RETIRED = "retired"


class RightsState(StrEnum):
    UNREVIEWED = "unreviewed"
    PERMISSION_REQUIRED = "permission_required"
    NOT_PERMITTED = "not_permitted"
    CLEARED = "cleared"


class EvidenceSourceReference(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    source_id: str = Field(min_length=1, max_length=120)
    title: str = Field(min_length=1, max_length=300)
    version: str = Field(min_length=1, max_length=120)
    jurisdiction: str = Field(min_length=2, max_length=120)
    locator: str = Field(min_length=1, max_length=240)
    rights_state: RightsState = RightsState.UNREVIEWED


class ApprovalRecord(BaseModel):
    """Approval metadata only; this model does not verify identity or credentials."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    approver_subject: str = Field(min_length=1, max_length=255)
    approver_role: Literal["qualified_clinician", "clinical_safety_reviewer"]
    approval_scope: str = Field(min_length=1, max_length=160)
    approved_at: datetime
    approval_reference: str = Field(min_length=1, max_length=240)

    @field_validator("approved_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("approved_at must include a timezone")
        return value


class RequiredInput(BaseModel):
    """A neutral type/presence and exact-unit requirement, not a clinical decision rule."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    requirement_id: str = Field(min_length=1, max_length=120)
    input_path: str = Field(
        min_length=1,
        max_length=240,
        pattern=r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)*$",
    )
    description: str = Field(min_length=1, max_length=500)
    value_type: Literal["any", "number", "string", "boolean", "object", "array"] = "any"
    unit_path: str | None = Field(
        default=None,
        min_length=1,
        max_length=240,
        pattern=r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)*$",
    )
    accepted_units: tuple[str, ...] = Field(default=(), max_length=20)

    @model_validator(mode="after")
    def validate_unit_contract(self) -> "RequiredInput":
        if self.unit_path is None and self.accepted_units:
            raise ValueError("accepted_units requires unit_path")
        if self.unit_path is not None and not self.accepted_units:
            raise ValueError("unit_path requires at least one accepted unit token")
        if self.unit_path is not None and self.value_type != "number":
            raise ValueError("unit-bearing inputs must declare value_type='number'")
        if self.unit_path == self.input_path:
            raise ValueError("unit_path must be different from input_path")
        if any(not unit or unit != unit.strip() or len(unit) > 80 for unit in self.accepted_units):
            raise ValueError(
                "unit tokens must be non-empty, trimmed strings of at most 80 characters"
            )
        if len(set(self.accepted_units)) != len(self.accepted_units):
            raise ValueError("accepted unit tokens must be unique")
        return self


class RulePackManifest(BaseModel):
    """Versioned metadata envelope for a future governed rule pack."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.0"] = "1.0"
    pack_id: str = Field(
        min_length=2,
        max_length=80,
        pattern=r"^[a-z0-9][a-z0-9._-]+$",
    )
    version: str = Field(min_length=1, max_length=80)
    jurisdiction: str = Field(min_length=2, max_length=120)
    care_pathway: str = Field(min_length=1, max_length=160)
    state: RulePackState = RulePackState.DRAFT
    effective_from: date | None = None
    effective_to: date | None = None
    evidence_sources: tuple[EvidenceSourceReference, ...] = ()
    approvals: tuple[ApprovalRecord, ...] = ()
    required_inputs: tuple[RequiredInput, ...] = ()

    @model_validator(mode="after")
    def validate_effective_window(self) -> "RulePackManifest":
        if (
            self.effective_from is not None
            and self.effective_to is not None
            and self.effective_to < self.effective_from
        ):
            raise ValueError("effective_to must be on or after effective_from")
        return self


class RulePackVersionResponse(BaseModel):
    """Tenant-visible rule-pack version metadata; contains no patient context or evaluation values."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: str
    pack_id: str
    version: str
    jurisdiction: str
    care_pathway: str
    state: RulePackState
    effective_from: date | None
    effective_to: date | None
    manifest_sha256: str
    manifest_json: dict[str, Any]
    created_by: str
    created_at: datetime
