from datetime import date

from app.ai_gateway.schemas import (
    SyntheticDraftRequest,
    SyntheticFact,
    SyntheticMissingField,
)

_ALLOWED_CASE_ID = "SYNTH-CASE-001"


def build_synthetic_request(case_id: str) -> SyntheticDraftRequest:
    """Return one fixed server-owned fixture; caller text never becomes model context."""
    if case_id != _ALLOWED_CASE_ID:
        raise ValueError("Only the fixed synthetic demonstration case is available")
    return SyntheticDraftRequest(
        case_id=_ALLOWED_CASE_ID,
        jurisdiction="ZZ",
        evidence_query="synthetic quarterly schedule",
        facts=(
            SyntheticFact(
                fact_id="visit-frequency",
                label="Synthetic visit frequency",
                value="quarterly",
                source_reference="SYNTH-SRC-CASE-001",
                quality_state="valid",
                observed_on=date(2026, 11, 30),
            ),
            SyntheticFact(
                fact_id="sample-count",
                label="Synthetic sample count",
                value="3",
                unit="items",
                source_reference="SYNTH-SRC-CASE-001",
                quality_state="valid",
                observed_on=date(2026, 11, 30),
            ),
        ),
        missing_fields=(
            SyntheticMissingField(
                field_id="last-review-date",
                label="Last review date",
                reason_code="not_recorded",
            ),
        ),
    )
