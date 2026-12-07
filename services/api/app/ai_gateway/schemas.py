from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.evidence.schemas import EvidenceCitation


class SyntheticContract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)


class SyntheticDraftSubmission(SyntheticContract):
    """Public request: a server-owned case selector, never caller-supplied patient facts."""

    case_id: Literal["SYNTH-CASE-001"]


class SyntheticFact(SyntheticContract):
    fact_id: str = Field(pattern=r"^[a-z][a-z0-9_.-]{0,63}$")
    label: str = Field(min_length=1, max_length=100)
    value: str = Field(min_length=1, max_length=250)
    unit: str | None = Field(default=None, max_length=40)
    observed_on: date | None = None
    source_reference: str = Field(pattern=r"^SYNTH-SRC-[A-Z0-9_-]{1,40}$")
    quality_state: Literal["valid", "flagged", "conflicted", "stale"] = "valid"


class SyntheticMissingField(SyntheticContract):
    field_id: str = Field(pattern=r"^[a-z][a-z0-9_.-]{0,63}$")
    label: str = Field(min_length=1, max_length=100)
    reason_code: Literal["not_recorded", "stale", "conflict", "quality_flag", "not_provided"]


class SyntheticDraftRequest(SyntheticContract):
    case_id: str = Field(pattern=r"^SYNTH-[A-Z0-9][A-Z0-9_-]{0,31}$")
    jurisdiction: Literal["ZZ"] = "ZZ"
    evidence_query: str = Field(min_length=2, max_length=250)
    facts: tuple[SyntheticFact, ...] = Field(default=(), max_length=40)
    missing_fields: tuple[SyntheticMissingField, ...] = Field(default=(), max_length=40)

    @model_validator(mode="after")
    def validate_unique_ids_and_size(self) -> "SyntheticDraftRequest":
        fact_ids = [fact.fact_id for fact in self.facts]
        missing_ids = [item.field_id for item in self.missing_fields]
        if len(fact_ids) != len(set(fact_ids)):
            raise ValueError("fact_id values must be unique")
        if len(missing_ids) != len(set(missing_ids)):
            raise ValueError("missing field IDs must be unique")
        if set(fact_ids).intersection(missing_ids):
            raise ValueError("fact and missing field IDs must not overlap")
        total_chars = sum(len(f.label) + len(f.value) + len(f.unit or "") for f in self.facts)
        total_chars += sum(len(item.label) for item in self.missing_fields)
        if total_chars > 12000:
            raise ValueError("synthetic context exceeds the M8 input limit")
        return self


class FactSupport(SyntheticContract):
    fact_id: str = Field(pattern=r"^[a-z][a-z0-9_.-]{0,63}$")
    exact_quote: str = Field(min_length=1, max_length=300)


class EvidenceSupport(SyntheticContract):
    citation_id: str = Field(pattern=r"^ev_[a-f0-9]{64}$")
    exact_quote: str = Field(min_length=1, max_length=500)


class DraftClaim(SyntheticContract):
    text: str = Field(min_length=3, max_length=400)
    fact_support: tuple[FactSupport, ...] = Field(default=(), max_length=10)
    evidence_support: tuple[EvidenceSupport, ...] = Field(default=(), max_length=10)

    @model_validator(mode="after")
    def require_support(self) -> "DraftClaim":
        if not self.evidence_support:
            raise ValueError("every draft claim requires at least one approved evidence citation")
        fact_ids = [item.fact_id for item in self.fact_support]
        evidence_ids = [item.citation_id for item in self.evidence_support]
        if len(fact_ids) != len(set(fact_ids)) or len(evidence_ids) != len(set(evidence_ids)):
            raise ValueError("claim support references must be unique")
        return self


class DraftQuestion(SyntheticContract):
    question: str = Field(min_length=3, max_length=240)
    fact_ids: tuple[str, ...] = Field(default=(), max_length=10)
    missing_field_ids: tuple[str, ...] = Field(default=(), max_length=10)

    @model_validator(mode="after")
    def require_context_reference(self) -> "DraftQuestion":
        if not self.fact_ids and not self.missing_field_ids:
            raise ValueError("clinician questions must point to a supplied fact or missing field")
        return self


class ModelDraftOutput(SyntheticContract):
    decision: Literal["draft", "abstain"]
    claims: tuple[DraftClaim, ...] = Field(default=(), max_length=12)
    missing_field_ids: tuple[str, ...] = Field(default=(), max_length=40)
    clinician_questions: tuple[DraftQuestion, ...] = Field(default=(), max_length=10)
    abstain_reason_code: (
        Literal[
            "insufficient_context",
            "no_relevant_evidence",
            "contradictory_context",
            "unsafe_or_out_of_scope",
        ]
        | None
    ) = None

    @model_validator(mode="after")
    def validate_decision(self) -> "ModelDraftOutput":
        if self.decision == "draft":
            if not self.claims:
                raise ValueError("draft decision requires at least one claim")
            if self.abstain_reason_code is not None:
                raise ValueError("draft decision cannot include an abstain reason")
        else:
            if self.claims:
                raise ValueError("abstain decision cannot include claims")
            if self.abstain_reason_code is None:
                raise ValueError("abstain decision requires a reason code")
        if len(self.missing_field_ids) != len(set(self.missing_field_ids)):
            raise ValueError("missing_field_ids must be unique")
        return self


class VerifiedFact(SyntheticContract):
    fact_id: str
    label: str
    value: str
    unit: str | None
    observed_on: date | None
    source_reference: str
    quality_state: Literal["valid", "flagged", "conflicted", "stale"]


class VerifiedEvidenceSupport(SyntheticContract):
    citation_id: str
    exact_quote: str
    citation: EvidenceCitation


class VerifiedClaim(SyntheticContract):
    text: str
    fact_support: tuple[VerifiedFact, ...] = ()
    evidence_support: tuple[VerifiedEvidenceSupport, ...] = ()


class RetrievedEvidence(SyntheticContract):
    citation_id: str
    citation: EvidenceCitation


class DraftVerification(SyntheticContract):
    status: Literal["passed", "rejected", "not_run"]
    checks: tuple[str, ...] = ()
    reason_codes: tuple[str, ...] = ()


class RuleSourceLineage(SyntheticContract):
    source_id: str
    source_version_id: str = Field(min_length=36, max_length=36)
    document_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    title: str
    version: str
    jurisdiction: str
    locator: str


class M6RuleEvaluationTrace(SyntheticContract):
    status: Literal["blocked", "not_evaluable", "not_applicable", "excluded", "applicable"]
    pack_id: str | None = None
    pack_version: str | None = None
    pack_sha256: str | None = None
    rule_id: str | None = None
    result_code: str | None = None
    input_snapshot_sha256: str | None = None
    approval_event_id: str | None = None
    approval_event_sha256: str | None = None
    evidence_sources: tuple[RuleSourceLineage, ...] = ()
    reason_codes: tuple[str, ...] = ()


class SyntheticDraftResponse(SyntheticContract):
    status: Literal["draft", "abstained"]
    case_id: str
    jurisdiction: Literal["ZZ"]
    summary: str | None = None
    decision_run_id: str | None = None
    claims: tuple[VerifiedClaim, ...] = ()
    missing_fields: tuple[SyntheticMissingField, ...] = ()
    clinician_questions: tuple[DraftQuestion, ...] = ()
    evidence: tuple[RetrievedEvidence, ...] = ()
    patient_context_snapshot_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    m6_rule_evaluation: M6RuleEvaluationTrace
    rule_results_status: Literal[
        "blocked", "not_evaluable", "not_applicable", "excluded", "applicable"
    ]
    verification: DraftVerification
    provider: Literal["ollama"] = "ollama"
    model: str | None = None
    prompt_version: str
    reason_codes: tuple[str, ...] = ()
    disclaimer: str = (
        "Synthetic engineering draft only. Not a diagnosis, treatment recommendation, "
        "clinical instruction or approved patient-care output. A qualified clinician must "
        "independently review any future authorized clinical workflow."
    )
