from datetime import date, datetime, timezone

import pytest
from pydantic import ValidationError

from app.clinical_rules.evaluator import evaluate_rule_conditions
from app.clinical_rules.schemas import (
    ApprovalRecord,
    EvidenceSourceReference,
    RequiredInput,
    RightsState,
    RuleDefinition,
    RuleExpression,
    RulePackManifest,
    RulePackState,
)


def _approved_synthetic_pack(
    *,
    value_type: str = "string",
    rule: RuleDefinition | None = None,
) -> RulePackManifest:
    if rule is None:
        rule = RuleDefinition(
            rule_id="synthetic.category-check",
            description="Synthetic category predicate; no clinical meaning",
            result_code="synthetic_category_matches",
            applicability=(
                RuleExpression(
                    expression_id="synthetic.category-is-alpha",
                    input_path="context.category",
                    operator="equals",
                    expected_value="alpha",
                ),
            ),
        )
    input_path = (
        "context.score" if value_type == "number" else "context.category"
    )
    return RulePackManifest(
        pack_id="synthetic.expression-pack",
        version="0.0.1-test",
        jurisdiction="XX",
        care_pathway="synthetic-expression-tests-only",
        state=RulePackState.APPROVED,
        effective_from=date(2026, 1, 1),
        effective_to=date(2027, 1, 1),
        evidence_sources=(
            EvidenceSourceReference(
                source_id="synthetic-evidence",
                title="Synthetic evidence metadata fixture",
                version="test-only",
                jurisdiction="XX",
                locator="section:test-only",
                rights_state=RightsState.CLEARED,
            ),
        ),
        approvals=(
            ApprovalRecord(
                approver_subject="synthetic-reviewer",
                approver_role="qualified_clinician",
                approval_scope="synthetic-expression-tests-only",
                approved_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
                approval_reference="test-fixture-not-an-approval",
            ),
        ),
        required_inputs=(
            RequiredInput(
                requirement_id="synthetic-expression-input",
                input_path=input_path,
                description="Synthetic test input; no clinical meaning",
                value_type=value_type,
            ),
        ),
        rules=(rule,),
    )


def test_applicability_conditions_can_match_synthetic_case():
    pack = _approved_synthetic_pack()
    result = evaluate_rule_conditions(
        pack,
        "synthetic.category-check",
        {"values": {"context": {"category": "alpha"}}, "quality_flags": {}},
        as_of=date(2026, 6, 1),
    )

    assert result.status == "applicable"
    assert result.result_code == "synthetic_category_matches"
    assert result.condition_expressions_evaluated is True


def test_failed_applicability_condition_returns_not_applicable():
    pack = _approved_synthetic_pack()
    result = evaluate_rule_conditions(
        pack,
        "synthetic.category-check",
        {"values": {"context": {"category": "beta"}}, "quality_flags": {}},
        as_of=date(2026, 6, 1),
    )

    assert result.status == "not_applicable"
    assert result.result_code is None
    assert result.reason_codes == ("applicability_condition_not_met",)


def test_matching_exclusion_condition_returns_excluded():
    rule = RuleDefinition(
        rule_id="synthetic.exclusion-check",
        description="Synthetic exclusion predicate; no clinical meaning",
        result_code="synthetic_allowed_case",
        exclusions=(
            RuleExpression(
                expression_id="synthetic.restricted-category",
                input_path="context.category",
                operator="equals",
                expected_value="restricted",
            ),
        ),
    )
    pack = _approved_synthetic_pack(rule=rule)
    result = evaluate_rule_conditions(
        pack,
        rule.rule_id,
        {"values": {"context": {"category": "restricted"}}, "quality_flags": {}},
        as_of=date(2026, 6, 1),
    )

    assert result.status == "excluded"
    assert result.result_code is None
    assert result.reason_codes == ("exclusion_condition_matched",)


def test_numeric_predicate_uses_generic_synthetic_value_only():
    rule = RuleDefinition(
        rule_id="synthetic.numeric-check",
        description="Synthetic numeric comparison; no clinical meaning",
        result_code="synthetic_numeric_condition_matched",
        applicability=(
            RuleExpression(
                expression_id="synthetic.score-above-example",
                input_path="context.score",
                operator="greater_than",
                expected_value=10,
            ),
        ),
    )
    pack = _approved_synthetic_pack(value_type="number", rule=rule)
    result = evaluate_rule_conditions(
        pack,
        rule.rule_id,
        {"values": {"context": {"score": 10.5}}, "quality_flags": {}},
        as_of=date(2026, 6, 1),
    )

    assert result.status == "applicable"
    assert result.result_code == "synthetic_numeric_condition_matched"


def test_missing_applicability_input_abstains():
    pack = _approved_synthetic_pack()
    result = evaluate_rule_conditions(
        pack,
        "synthetic.category-check",
        {"values": {"context": {}}, "quality_flags": {}},
        as_of=date(2026, 6, 1),
    )

    assert result.status == "not_evaluable"
    assert result.condition_expressions_evaluated is False


def test_quality_flag_on_condition_input_abstains():
    pack = _approved_synthetic_pack()
    result = evaluate_rule_conditions(
        pack,
        "synthetic.category-check",
        {
            "values": {"context": {"category": "alpha"}},
            "quality_flags": {"context.category": ["conflict"]},
        },
        as_of=date(2026, 6, 1),
    )

    assert result.status == "not_evaluable"
    assert result.condition_expressions_evaluated is False


def test_numeric_condition_rejects_boolean_actual_value():
    rule = RuleDefinition(
        rule_id="synthetic.numeric-check",
        description="Synthetic numeric comparison; no clinical meaning",
        result_code="synthetic_numeric_condition_matched",
        applicability=(
            RuleExpression(
                expression_id="synthetic.score-above-example",
                input_path="context.score",
                operator="greater_than",
                expected_value=10,
            ),
        ),
    )
    base_pack = _approved_synthetic_pack(value_type="any", rule=rule)
    pack = RulePackManifest.model_validate(
        {
            **base_pack.model_dump(mode="python"),
            "required_inputs": (
                RequiredInput(
                    requirement_id="synthetic-score",
                    input_path="context.score",
                    description="Synthetic numeric test input",
                    value_type="any",
                ),
            ),
        }
    )
    result = evaluate_rule_conditions(
        pack,
        rule.rule_id,
        {"values": {"context": {"score": True}}, "quality_flags": {}},
        as_of=date(2026, 6, 1),
    )

    assert result.status == "not_evaluable"


@pytest.mark.parametrize(
    ("operator", "expected_value"),
    [
        ("equals", None),
        ("greater_than", True),
        ("one_of", ()),
        ("one_of", ("alpha", "alpha")),
    ],
)
def test_invalid_expression_contracts_are_rejected(operator, expected_value):
    with pytest.raises(ValidationError):
        RuleExpression(
            expression_id="synthetic.invalid-expression",
            input_path="context.category",
            operator=operator,
            expected_value=expected_value,
        )


def test_rule_expression_must_reference_a_declared_required_input():
    rule = RuleDefinition(
        rule_id="synthetic.unknown-input",
        description="Synthetic rule referencing an undeclared field",
        result_code="synthetic_unknown",
        applicability=(
            RuleExpression(
                expression_id="synthetic.unknown-field",
                input_path="context.unknown",
                operator="equals",
                expected_value="x",
            ),
        ),
    )
    with pytest.raises(ValidationError, match="required_inputs"):
        _approved_synthetic_pack(rule=rule)


def test_duplicate_rule_identifiers_are_rejected():
    rule = RuleDefinition(
        rule_id="synthetic.duplicate",
        description="Synthetic rule",
        result_code="synthetic_rule",
    )
    pack = _approved_synthetic_pack(rule=rule)
    with pytest.raises(ValidationError, match="rule_id"):
        RulePackManifest.model_validate(
            {
                **pack.model_dump(mode="python"),
                "rules": (rule, rule),
            }
        )


def test_condition_result_does_not_echo_submitted_values():
    private_test_value = "synthetic-private-value-987"
    rule = RuleDefinition(
        rule_id="synthetic.echo-check",
        description="Synthetic non-echo test",
        result_code="synthetic_match",
        applicability=(
            RuleExpression(
                expression_id="synthetic.private-value-match",
                input_path="context.category",
                operator="equals",
                expected_value=private_test_value,
            ),
        ),
    )
    pack = _approved_synthetic_pack(rule=rule)
    result = evaluate_rule_conditions(
        pack,
        rule.rule_id,
        {"values": {"context": {"category": private_test_value}}, "quality_flags": {}},
        as_of=date(2026, 6, 1),
    )

    assert result.status == "applicable"
    assert private_test_value not in result.model_dump_json()


def test_non_finite_numeric_input_abstains_even_for_any_type():
    pack = _approved_synthetic_pack(value_type="any")
    result = evaluate_rule_conditions(
        pack,
        "synthetic.category-check",
        {"values": {"context": {"category": float("nan")}}, "quality_flags": {}},
        as_of=date(2026, 6, 1),
    )

    assert result.status == "not_evaluable"
