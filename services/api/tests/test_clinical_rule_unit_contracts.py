from datetime import date, datetime, timezone

import pytest
from pydantic import ValidationError

from app.clinical_rules.engine import evaluate_input_requirements
from app.clinical_rules.schemas import (
    ApprovalRecord,
    EvidenceSourceReference,
    RequiredInput,
    RightsState,
    RulePackManifest,
    RulePackState,
)


def _pack(required_input: RequiredInput) -> RulePackManifest:
    """Synthetic metadata only; this is not evidence of a real approval or source licence."""
    return RulePackManifest(
        pack_id="test.unit-contract",
        version="0.0.1-test",
        jurisdiction="XX",
        care_pathway="synthetic-test-only",
        state=RulePackState.APPROVED,
        effective_from=date(2026, 1, 1),
        effective_to=date(2027, 1, 1),
        evidence_sources=(
            EvidenceSourceReference(
                source_id="synthetic-source-fixture",
                title="Synthetic source metadata fixture",
                version="test-version",
                jurisdiction="XX",
                locator="section:test-only",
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
        required_inputs=(required_input,),
    )


def _quantity_requirement() -> RequiredInput:
    return RequiredInput(
        requirement_id="synthetic-quantity",
        input_path="measurement.value",
        description="Synthetic value used only to test exact unit matching",
        value_type="number",
        unit_path="measurement.unit",
        accepted_units=("unit.fixture.alpha", "unit.fixture.beta"),
    )


def test_exact_allowed_unit_token_passes_presence_gate_only():
    result = evaluate_input_requirements(
        _pack(_quantity_requirement()),
        {
            "values": {
                "measurement": {
                    "value": 12.5,
                    "unit": "unit.fixture.alpha",
                }
            },
            "quality_flags": {},
        },
        as_of=date(2026, 6, 1),
    )

    assert result.status == "input_requirements_satisfied"
    assert result.reason_codes == ("input_type_presence_and_exact_unit_checks_only",)
    assert result.clinical_rule_logic_executed is False


def test_missing_required_unit_is_not_evaluable():
    result = evaluate_input_requirements(
        _pack(_quantity_requirement()),
        {"values": {"measurement": {"value": 12.5}}, "quality_flags": {}},
        as_of=date(2026, 6, 1),
    )

    assert result.status == "not_evaluable"
    assert result.missing_units == ("measurement.unit",)
    assert "required_units_missing" in result.reason_codes


def test_unlisted_unit_token_is_not_evaluable_and_is_not_converted():
    result = evaluate_input_requirements(
        _pack(_quantity_requirement()),
        {
            "values": {
                "measurement": {
                    "value": 12.5,
                    "unit": "unit.fixture.gamma",
                }
            },
            "quality_flags": {},
        },
        as_of=date(2026, 6, 1),
    )

    assert result.status == "not_evaluable"
    assert result.invalid_units == ("measurement.unit",)
    assert "required_units_not_allowed" in result.reason_codes


def test_quality_flag_on_required_unit_makes_it_unusable():
    result = evaluate_input_requirements(
        _pack(_quantity_requirement()),
        {
            "values": {
                "measurement": {
                    "value": 12.5,
                    "unit": "unit.fixture.alpha",
                }
            },
            "quality_flags": {"measurement.unit": ["unmapped"]},
        },
        as_of=date(2026, 6, 1),
    )

    assert result.status == "not_evaluable"
    assert result.unusable_inputs == ("measurement.unit",)
    assert "required_inputs_have_quality_flags" in result.reason_codes


@pytest.mark.parametrize("value", ["12.5", True, float("nan"), float("inf")])
def test_unit_bearing_value_must_be_finite_numeric_data(value):
    result = evaluate_input_requirements(
        _pack(_quantity_requirement()),
        {
            "values": {
                "measurement": {
                    "value": value,
                    "unit": "unit.fixture.alpha",
                }
            },
            "quality_flags": {},
        },
        as_of=date(2026, 6, 1),
    )

    assert result.status == "not_evaluable"
    assert result.invalid_inputs == ("measurement.value",)
    assert "required_inputs_wrong_type" in result.reason_codes


def test_unit_path_requires_an_explicit_allow_list():
    with pytest.raises(ValidationError):
        RequiredInput(
            requirement_id="invalid-contract",
            input_path="measurement.value",
            description="Synthetic schema validation",
            value_type="number",
            unit_path="measurement.unit",
        )


def test_allow_list_cannot_exist_without_a_unit_path():
    with pytest.raises(ValidationError):
        RequiredInput(
            requirement_id="invalid-contract",
            input_path="measurement.value",
            description="Synthetic schema validation",
            accepted_units=("unit.fixture.alpha",),
        )


def test_unit_bearing_input_must_declare_numeric_value_type():
    with pytest.raises(ValidationError):
        RequiredInput(
            requirement_id="invalid-contract",
            input_path="measurement.value",
            description="Synthetic schema validation",
            value_type="string",
            unit_path="measurement.unit",
            accepted_units=("unit.fixture.alpha",),
        )


def test_unit_path_must_not_be_the_value_path():
    with pytest.raises(ValidationError):
        RequiredInput(
            requirement_id="invalid-contract",
            input_path="measurement.value",
            description="Synthetic schema validation",
            value_type="number",
            unit_path="measurement.value",
            accepted_units=("unit.fixture.alpha",),
        )


def test_duplicate_unit_tokens_are_rejected():
    with pytest.raises(ValidationError):
        RequiredInput(
            requirement_id="invalid-contract",
            input_path="measurement.value",
            description="Synthetic schema validation",
            value_type="number",
            unit_path="measurement.unit",
            accepted_units=("unit.fixture.alpha", "unit.fixture.alpha"),
        )


def test_malformed_quality_flags_make_context_not_evaluable():
    result = evaluate_input_requirements(
        _pack(_quantity_requirement()),
        {
            "values": {
                "measurement": {
                    "value": 12.5,
                    "unit": "unit.fixture.alpha",
                }
            },
            "quality_flags": {"measurement.value": "stale"},
        },
        as_of=date(2026, 6, 1),
    )

    assert result.status == "not_evaluable"
    assert result.reason_codes == ("input_context_schema_invalid",)


def test_gate_result_never_contains_submitted_values():
    private_test_value = 987654.321
    result = evaluate_input_requirements(
        _pack(_quantity_requirement()),
        {
            "values": {
                "measurement": {
                    "value": private_test_value,
                    "unit": "unit.fixture.alpha",
                }
            },
            "quality_flags": {},
        },
        as_of=date(2026, 6, 1),
    )

    assert str(private_test_value) not in result.model_dump_json()
