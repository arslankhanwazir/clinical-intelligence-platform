import math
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
    """Immutable M7 source-version pointer; rights are verified against M7 at evaluation time."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    source_id: str = Field(min_length=1, max_length=120)
    source_version_id: str | None = Field(default=None, min_length=36, max_length=36)
    document_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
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


class RuleExpression(BaseModel):
    """Typed, unit-agnostic comparison contract for a future reviewed rule."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    expression_id: str = Field(min_length=1, max_length=120)
    input_path: str = Field(
        min_length=1,
        max_length=240,
        pattern=r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)*$",
    )
    operator: Literal[
        "equals",
        "not_equals",
        "one_of",
        "not_one_of",
        "greater_than",
        "greater_than_or_equal",
        "less_than",
        "less_than_or_equal",
    ]
    expected_value: str | int | float | bool | tuple[str | int | float | bool, ...] | None = None
    unit_token: str | None = Field(default=None, min_length=1, max_length=80)

    @model_validator(mode="after")
    def validate_expected_value(self) -> "RuleExpression":
        if self.unit_token is not None and self.unit_token != self.unit_token.strip():
            raise ValueError("unit_token must be trimmed")
        numeric_operators = {
            "greater_than",
            "greater_than_or_equal",
            "less_than",
            "less_than_or_equal",
        }
        membership_operators = {"one_of", "not_one_of"}

        if self.operator in numeric_operators:
            if (
                isinstance(self.expected_value, bool)
                or not isinstance(self.expected_value, (int, float))
                or (
                    isinstance(self.expected_value, float)
                    and not math.isfinite(self.expected_value)
                )
            ):
                raise ValueError("numeric comparisons require a finite numeric expected_value")
            return self

        if self.operator in membership_operators:
            if not isinstance(self.expected_value, tuple) or not self.expected_value:
                raise ValueError("membership comparisons require a non-empty tuple")
            if any(
                isinstance(value, float) and not math.isfinite(value)
                for value in self.expected_value
            ):
                raise ValueError("membership values must be finite")
            typed_values = {(type(value).__name__, str(value)) for value in self.expected_value}
            if len(typed_values) != len(self.expected_value):
                raise ValueError("membership values must be unique")
            return self

        if self.expected_value is None or isinstance(self.expected_value, tuple):
            raise ValueError("equality comparisons require one scalar expected_value")
        if isinstance(self.expected_value, float) and not math.isfinite(self.expected_value):
            raise ValueError("expected_value must be finite")
        return self


class RuleDefinition(BaseModel):
    """Declarative conditions; result_code is a neutral identifier, not a clinical instruction."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    rule_id: str = Field(min_length=1, max_length=120)
    description: str = Field(min_length=1, max_length=500)
    result_code: str = Field(
        min_length=2,
        max_length=120,
        pattern=r"^[a-z][a-z0-9_.-]+$",
    )
    applicability: tuple[RuleExpression, ...] = Field(default=(), max_length=30)
    exclusions: tuple[RuleExpression, ...] = Field(default=(), max_length=30)


class RulePackManifest(BaseModel):
    """Versioned metadata envelope for a future governed rule pack."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.1"] = "1.1"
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
    rules: tuple[RuleDefinition, ...] = Field(default=(), max_length=200)

    @model_validator(mode="after")
    def validate_effective_window(self) -> "RulePackManifest":
        if (
            self.effective_from is not None
            and self.effective_to is not None
            and self.effective_to < self.effective_from
        ):
            raise ValueError("effective_to must be on or after effective_from")
        rule_ids = [rule.rule_id for rule in self.rules]
        if len(rule_ids) != len(set(rule_ids)):
            raise ValueError("rule_id values must be unique within a rule pack")
        required_inputs_by_path = {item.input_path: item for item in self.required_inputs}
        for rule in self.rules:
            for expression in (*rule.applicability, *rule.exclusions):
                requirement = required_inputs_by_path.get(expression.input_path)
                if requirement is None:
                    raise ValueError(
                        "every rule expression input_path must be declared in required_inputs"
                    )
                if requirement.unit_path is not None:
                    if expression.unit_token is None:
                        raise ValueError(
                            "expressions for unit-bearing inputs require an exact unit_token"
                        )
                    if expression.unit_token not in requirement.accepted_units:
                        raise ValueError(
                            "expression unit_token must appear in the input accepted_units"
                        )
                elif expression.unit_token is not None:
                    raise ValueError(
                        "unit_token cannot be set when the required input has no unit_path"
                    )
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


class RulePackWorkflowAction(BaseModel):
    """Expected immutable manifest and external approval-artifact digest for one transition."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    manifest_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    approval_reference: str | None = Field(
        default=None,
        min_length=71,
        max_length=71,
        pattern=r"^sha256:[0-9a-f]{64}$",
    )
    reason: str | None = Field(default=None, min_length=1, max_length=500)


class RulePackWorkflowEventResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: str
    rule_pack_version_id: str
    sequence_no: int
    event_type: str
    from_state: str
    to_state: str
    manifest_sha256: str
    previous_event_sha256: str
    event_sha256: str
    actor_sub: str
    approval_reference: str | None
    reason: str | None
    occurred_at: datetime
