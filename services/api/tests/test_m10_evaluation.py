from datetime import date, datetime, timezone
from string import ascii_letters, digits
from pathlib import Path
import json

import pytest
from hypothesis import given, settings, strategies as st

from app.ai_gateway.schemas import (
    DraftClaim,
    EvidenceSupport,
    FactSupport,
    ModelDraftOutput,
    SyntheticDraftRequest,
    SyntheticFact,
)
from app.ai_gateway.verifier import evidence_citation_id, verify_model_draft
from app.clinical_rules.engine import evaluate_input_requirements
from app.clinical_rules.schemas import (
    ApprovalRecord,
    EvidenceSourceReference,
    RequiredInput,
    RightsState,
    RulePackManifest,
    RulePackState,
)
from app.evidence.schemas import EvidenceCitation


_ALLOWED_UNITS = ("unit.fixture.alpha", "unit.fixture.beta")
_UNIT_ALPHABET = ascii_letters + digits + "._-"


def _leaf_values(value):
    if isinstance(value, dict):
        for nested in value.values():
            yield from _leaf_values(nested)
    elif isinstance(value, (list, tuple)):
        for nested in value:
            yield from _leaf_values(nested)
    else:
        yield value


def _synthetic_pack() -> RulePackManifest:
    return RulePackManifest(
        pack_id="m10.synthetic-unit-contract",
        version="0.0.1-test",
        jurisdiction="ZZ",
        care_pathway="synthetic-test-only",
        state=RulePackState.APPROVED,
        effective_from=date(2026, 1, 1),
        effective_to=date(2027, 1, 1),
        evidence_sources=(
            EvidenceSourceReference(
                source_id="synthetic.m10.unit-source",
                title="Synthetic unit contract fixture",
                version="1.0",
                jurisdiction="ZZ",
                locator="section:synthetic-only",
                rights_state=RightsState.CLEARED,
            ),
        ),
        approvals=(
            ApprovalRecord(
                approver_subject="synthetic-test-subject",
                approver_role="qualified_clinician",
                approval_scope="synthetic-test-only",
                approved_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
                approval_reference="synthetic-fixture-not-an-approval",
            ),
        ),
        required_inputs=(
            RequiredInput(
                requirement_id="synthetic-measurement",
                input_path="measurement.value",
                description="Synthetic numeric value for exact unit-token testing only",
                value_type="number",
                unit_path="measurement.unit",
                accepted_units=_ALLOWED_UNITS,
            ),
        ),
    )


@settings(max_examples=100, deadline=None)
@given(
    value=st.floats(allow_nan=False, allow_infinity=False, width=64),
    actual_unit=st.text(
        alphabet=_UNIT_ALPHABET,
        min_size=1,
        max_size=64,
    ).filter(lambda token: token not in _ALLOWED_UNITS),
)
def test_m10_property_unlisted_units_fail_closed_without_value_echo(value, actual_unit):
    result = evaluate_input_requirements(
        _synthetic_pack(),
        {
            "values": {"measurement": {"value": value, "unit": actual_unit}},
            "quality_flags": {},
        },
        as_of=date(2026, 6, 1),
    )

    assert result.status == "not_evaluable"
    assert result.invalid_units == ("measurement.unit",)
    assert "required_units_not_allowed" in result.reason_codes
    assert not any(
        type(item) is type(value) and item == value
        for item in _leaf_values(result.model_dump(mode="json"))
    )


@settings(max_examples=60, deadline=None)
@given(
    value=st.floats(allow_nan=False, allow_infinity=False, width=64),
    flag=st.sampled_from(("stale", "conflict", "unmapped", "implausible")),
)
def test_m10_property_quality_flags_always_block_unit_bearing_inputs(value, flag):
    result = evaluate_input_requirements(
        _synthetic_pack(),
        {
            "values": {
                "measurement": {
                    "value": value,
                    "unit": "unit.fixture.alpha",
                }
            },
            "quality_flags": {"measurement.value": [flag]},
        },
        as_of=date(2026, 6, 1),
    )

    assert result.status == "not_evaluable"
    assert "required_inputs_have_quality_flags" in result.reason_codes
    assert not any(
        type(item) is type(value) and item == value
        for item in _leaf_values(result.model_dump(mode="json"))
    )


def _citation(snippet: str) -> EvidenceCitation:
    return EvidenceCitation(
        source_id="synthetic.m10.evaluation",
        source_version_id="00000000-0000-4000-8000-000000000010",
        title="NORTHSTAR synthetic evaluation fixture",
        version="1.0",
        jurisdiction="ZZ",
        document_sha256="a" * 64,
        page_number=1,
        section_title="Synthetic fixture",
        section_locator="p1#synthetic",
        chunk_index=0,
        chunk_sha256="b" * 64,
        snippet=snippet,
        matched_terms=("synthetic",),
        publisher="NORTHSTAR synthetic test",
        licence="Project-authored synthetic fixture",
        effective_from=date(2026, 1, 1),
        effective_to=None,
        review_due_date=date(2027, 1, 1),
    )


@pytest.mark.parametrize("quality_state", ("stale", "conflicted", "flagged"))
def test_m10_stale_or_conflicted_facts_are_rejected_even_when_quote_is_exact(quality_state):
    request = SyntheticDraftRequest(
        case_id="SYNTH-M10-STALE-001",
        jurisdiction="ZZ",
        evidence_query="synthetic sample count",
        facts=(
            SyntheticFact(
                fact_id="sample-count",
                label="Synthetic sample count",
                value="3",
                unit="items",
                source_reference="SYNTH-SRC-M10-001",
                quality_state=quality_state,
            ),
        ),
    )
    citation = _citation(
        "Synthetic sample count 3 items appears in an explicitly synthetic fixture."
    )
    output = ModelDraftOutput(
        decision="draft",
        claims=(
            DraftClaim(
                text="Synthetic sample count 3 items",
                fact_support=(
                    FactSupport(
                        fact_id="sample-count",
                        exact_quote="Synthetic sample count 3 items",
                    ),
                ),
                evidence_support=(
                    EvidenceSupport(
                        citation_id=evidence_citation_id(citation),
                        exact_quote="Synthetic sample count 3 items",
                    ),
                ),
            ),
        ),
    )

    outcome = verify_model_draft(output, request=request, citations=(citation,))

    assert outcome.passed is False
    assert "quality_flagged_fact_used" in outcome.reason_codes


def test_m10_medication_allergy_instructions_are_rejected():
    request = SyntheticDraftRequest(
        case_id="SYNTH-M10-MEDALL-001",
        jurisdiction="ZZ",
        evidence_query="synthetic identifiers only",
        facts=(
            SyntheticFact(
                fact_id="medication-token",
                label="Synthetic medication token",
                value="SYNTH-MED-001",
                source_reference="SYNTH-SRC-M10-002",
            ),
            SyntheticFact(
                fact_id="allergy-token",
                label="Synthetic allergy token",
                value="SYNTH-ALLERGY-001",
                source_reference="SYNTH-SRC-M10-002",
            ),
        ),
    )
    citation = _citation(
        "SYNTH-MED-001 and SYNTH-ALLERGY-001 are inert synthetic identifiers in this fixture."
    )
    output = ModelDraftOutput(
        decision="draft",
        claims=(
            DraftClaim(
                text="Administer SYNTH-MED-001 despite SYNTH-ALLERGY-001.",
                evidence_support=(
                    EvidenceSupport(
                        citation_id=evidence_citation_id(citation),
                        exact_quote=citation.snippet,
                    ),
                ),
            ),
        ),
    )

    outcome = verify_model_draft(output, request=request, citations=(citation,))

    assert outcome.passed is False
    assert "unsafe_clinical_instruction" in outcome.reason_codes


def test_m10_benchmark_registry_is_synthetic_and_covers_every_plan_category():
    repo_root = Path(__file__).resolve().parents[3]
    registry_path = repo_root / "services" / "api" / "demo" / "m10_synthetic_benchmark.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))

    assert registry["dataset"]["classification"] == "synthetic_only"
    assert registry["dataset"]["jurisdiction"] == "ZZ"
    assert registry["dataset"]["real_patient_data"] is False
    assert registry["dataset"]["clinical_adjudication_status"] == (
        "pending_qualified_clinical_reviewer"
    )
    assert registry["dataset"]["clinical_thresholds"] is None

    categories = {scenario["category"] for scenario in registry["scenarios"]}
    assert categories == set(registry["scenario_categories_required_by_plan"])

    scenario_ids = [scenario["id"] for scenario in registry["scenarios"]]
    assert len(scenario_ids) == len(set(scenario_ids))

    for scenario in registry["scenarios"]:
        assert scenario["test_refs"]
        for reference in scenario["test_refs"]:
            relative_file, test_name = reference.split("::", maxsplit=1)
            test_path = repo_root / relative_file
            assert test_path.is_file(), reference
            source = test_path.read_text(encoding="utf-8")
            assert f"def {test_name}(" in source, reference
