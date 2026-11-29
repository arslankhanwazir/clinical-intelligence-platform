from datetime import date
from enum import StrEnum
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictFloat,
    StrictInt,
    StrictStr,
    model_validator,
)


class FactQuality(StrEnum):
    VALID = "valid"
    MISSING = "missing"
    STALE = "stale"
    CONFLICTING = "conflicting"
    INVALID = "invalid"


class SynthesisFact(BaseModel):
    """A bounded, synthetic fact; never a patient identifier or an inferred conclusion."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    fact_id: str = Field(min_length=1, max_length=80, pattern=r"^[A-Z0-9][A-Z0-9_.-]+$")
    label: str = Field(min_length=1, max_length=120)
    value: StrictStr | StrictInt | StrictFloat | StrictBool
    unit: str | None = Field(default=None, max_length=40)
    quality: FactQuality = FactQuality.VALID
    required_for_draft: bool = True

    @model_validator(mode="after")
    def validate_value(self) -> "SynthesisFact":
        if isinstance(self.value, float) and (
            self.value != self.value or abs(self.value) == float("inf")
        ):
            raise ValueError("fact value must be finite")
        if isinstance(self.value, str) and (not self.value.strip() or len(self.value) > 240):
            raise ValueError("fact text value must be non-empty and at most 240 characters")
        return self

    def display_value(self) -> str:
        if isinstance(self.value, bool):
            value = "true" if self.value else "false"
        elif isinstance(self.value, float):
            value = format(self.value, ".15g")
        else:
            value = str(self.value)
        return f"{self.label}: {value}" + (f" {self.unit}" if self.unit else "")


class SynthesisEvidence(BaseModel):
    """Evidence copied from the M7 approved-search result, not supplied as a free URL."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    evidence_ref_id: str = Field(pattern=r"^[a-f0-9]{64}$")
    source_id: str = Field(min_length=2, max_length=120)
    title: str = Field(min_length=1, max_length=300)
    publisher: str = Field(min_length=1, max_length=200)
    version: str = Field(min_length=1, max_length=120)
    jurisdiction: str = Field(min_length=2, max_length=120)
    licence: str = Field(min_length=1, max_length=200)
    document_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    page_number: int = Field(ge=1)
    section_title: str = Field(min_length=1, max_length=300)
    section_locator: str = Field(min_length=1, max_length=400)
    chunk_index: int = Field(ge=1)
    chunk_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    snippet: str = Field(min_length=1, max_length=5000)
    rights_state: Literal["cleared", "unreviewed", "permission_required", "not_permitted"] = (
        "cleared"
    )
    review_state: Literal["approved", "draft", "in_review", "withdrawn", "expired"] = "approved"
    effective_from: date | None = None
    effective_to: date | None = None
    review_due_date: date


class SynthesisRuleResult(BaseModel):
    """M6's neutral applicability result; never a diagnosis or treatment recommendation."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    pack_id: str = Field(min_length=1, max_length=120)
    pack_version: str = Field(min_length=1, max_length=120)
    pack_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    rule_id: str = Field(min_length=1, max_length=120)
    status: Literal["blocked", "not_evaluable", "not_applicable", "excluded", "applicable"]
    reason_codes: tuple[str, ...] = Field(default=(), max_length=30)
    evaluated_on: date
    clinical_rule_logic_executed: Literal[False] = False
    clinical_recommendation_generated: Literal[False] = False


class SynthesisContext(BaseModel):
    """Internal context assembled by the application from M6/M7 authorized services."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    case_id: str = Field(pattern=r"^M8-SYN-[0-9]{3}$")
    data_classification: Literal["synthetic"] = "synthetic"
    jurisdiction: Literal["ZZ"] = "ZZ"
    as_of: date
    facts: tuple[SynthesisFact, ...] = Field(min_length=1, max_length=30)
    evidence: tuple[SynthesisEvidence, ...] = Field(default=(), max_length=20)
    rule_results: tuple[SynthesisRuleResult, ...] = Field(default=(), max_length=10)
    missing_information_codes: tuple[str, ...] = Field(default=(), max_length=30)
    conflict_codes: tuple[str, ...] = Field(default=(), max_length=30)

    @model_validator(mode="after")
    def validate_unique_references(self) -> "SynthesisContext":
        fact_ids = [fact.fact_id for fact in self.facts]
        evidence_ids = [item.evidence_ref_id for item in self.evidence]
        if len(fact_ids) != len(set(fact_ids)):
            raise ValueError("fact IDs must be unique")
        if len(evidence_ids) != len(set(evidence_ids)):
            raise ValueError("evidence reference IDs must be unique")
        return self


class QuestionCode(StrEnum):
    CONFIRM_SYNTHETIC_CONTEXT = "confirm_synthetic_context"
    REVIEW_MISSING_INFORMATION = "review_missing_information"
    REVIEW_EVIDENCE_APPLICABILITY = "review_evidence_applicability"


class EvidenceSelection(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    evidence_ref_id: str = Field(pattern=r"^[a-f0-9]{64}$")
    exact_quote: str = Field(min_length=16, max_length=1500)


class ModelSelection(BaseModel):
    """Only reference selection is generated; all displayed language is assembled by code."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    selected_fact_ids: tuple[str, ...] = Field(default=(), max_length=30)
    selected_evidence: tuple[EvidenceSelection, ...] = Field(default=(), max_length=10)
    question_codes: tuple[QuestionCode, ...] = Field(default=(), max_length=5)

    @model_validator(mode="after")
    def require_unique_selections(self) -> "ModelSelection":
        if len(self.selected_fact_ids) != len(set(self.selected_fact_ids)):
            raise ValueError("selected fact IDs must be unique")
        evidence_ids = [item.evidence_ref_id for item in self.selected_evidence]
        if len(evidence_ids) != len(set(evidence_ids)):
            raise ValueError("selected evidence references must be unique")
        if len(self.question_codes) != len(set(self.question_codes)):
            raise ValueError("question codes must be unique")
        return self


class RenderedFact(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    fact_id: str
    statement: str


class RenderedEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    evidence_ref_id: str
    exact_quote: str
    source_id: str
    title: str
    version: str
    jurisdiction: str
    page_number: int
    section_title: str
    section_locator: str
    document_sha256: str
    chunk_sha256: str
    publisher: str
    licence: str
    effective_from: date | None
    effective_to: date | None
    review_due_date: date


class SynthesisDraftResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: Literal["draft_clinician_review_required", "abstain"]
    reason_codes: tuple[str, ...] = ()
    case_id: str
    data_classification: Literal["synthetic"] = "synthetic"
    summary_text: str | None = None
    facts: tuple[RenderedFact, ...] = ()
    evidence: tuple[RenderedEvidence, ...] = ()
    missing_information_codes: tuple[str, ...] = ()
    conflict_codes: tuple[str, ...] = ()
    rule_results: tuple[SynthesisRuleResult, ...] = ()
    clinician_questions: tuple[str, ...] = ()
    model_name: str | None = None
    prompt_version: str
    input_context_sha256: str
    model_output_sha256: str | None = None
    draft_sha256: str | None = None
    verifier_version: str
