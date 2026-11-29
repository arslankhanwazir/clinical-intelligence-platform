import math
from datetime import date
from typing import Any, Literal, TypedDict

from pydantic import BaseModel, ConfigDict

from app.clinical_rules.engine import evaluate_input_requirements
from app.clinical_rules.schemas import RequiredInput, RuleExpression, RulePackManifest

_MISSING = object()


class RuleConditionResult(BaseModel):
    """Neutral condition outcome; it is not a diagnosis or treatment recommendation."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    status: Literal["blocked", "not_evaluable", "not_applicable", "excluded", "applicable"]
    reason_codes: tuple[str, ...]
    pack_id: str
    pack_version: str
    pack_sha256: str
    rule_id: str
    result_code: str | None = None
    condition_expressions_evaluated: bool = False
    clinical_rule_logic_executed: Literal[False] = False
    clinical_recommendation_generated: Literal[False] = False
    clinical_rule_logic_executed: Literal[False] = False


class _RuleConditionMetadata(TypedDict):
    pack_id: str
    pack_version: str
    pack_sha256: str
    rule_id: str


def _get_path(values: dict[str, Any], path: str) -> Any:
    current: Any = values
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return _MISSING
        current = current[part]
    return current


def _strict_equal(left: Any, right: Any) -> bool:
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right) and left == right
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return math.isfinite(left) and math.isfinite(right) and left == right
    return type(left) is type(right) and left == right


def _evaluate_expression(
    expression: RuleExpression,
    values: dict[str, Any],
    quality_flags: dict[str, list[str]],
    required_inputs_by_path: dict[str, RequiredInput],
) -> Literal["matched", "not_matched", "not_evaluable"]:
    if quality_flags.get(expression.input_path):
        return "not_evaluable"

    requirement = required_inputs_by_path[expression.input_path]
    if requirement.unit_path is not None:
        if quality_flags.get(requirement.unit_path):
            return "not_evaluable"
        actual_unit = _get_path(values, requirement.unit_path)
        if actual_unit is _MISSING or actual_unit != expression.unit_token:
            return "not_evaluable"

    actual = _get_path(values, expression.input_path)
    if actual is _MISSING or actual is None:
        return "not_evaluable"
    if isinstance(actual, float) and not math.isfinite(actual):
        return "not_evaluable"

    operator = expression.operator
    expected = expression.expected_value

    if operator == "equals":
        return "matched" if _strict_equal(actual, expected) else "not_matched"
    if operator == "not_equals":
        return "not_matched" if _strict_equal(actual, expected) else "matched"
    if operator == "one_of":
        assert isinstance(expected, tuple)
        return (
            "matched"
            if any(_strict_equal(actual, candidate) for candidate in expected)
            else "not_matched"
        )
    if operator == "not_one_of":
        assert isinstance(expected, tuple)
        return (
            "not_matched"
            if any(_strict_equal(actual, candidate) for candidate in expected)
            else "matched"
        )

    if (
        isinstance(actual, bool)
        or not isinstance(actual, (int, float))
        or not math.isfinite(actual)
        or isinstance(expected, bool)
        or not isinstance(expected, (int, float))
        or not math.isfinite(expected)
    ):
        return "not_evaluable"

    if operator == "greater_than":
        matched = actual > expected
    elif operator == "greater_than_or_equal":
        matched = actual >= expected
    elif operator == "less_than":
        matched = actual < expected
    else:  # less_than_or_equal
        matched = actual <= expected
    return "matched" if matched else "not_matched"


def evaluate_rule_conditions(
    pack: RulePackManifest,
    rule_id: str,
    context: dict[str, Any],
    *,
    as_of: date | None = None,
) -> RuleConditionResult:
    """Evaluate typed applicability/exclusion predicates only after the pack/input gate passes.

    This is generic deterministic condition machinery. No clinical thresholds, unit conversions,
    diagnoses, treatment logic or patient-facing recommendations are included. It is not exposed
    through the API; the API currently registers and lists draft packs only.
    """
    rule = next((item for item in pack.rules if item.rule_id == rule_id), None)
    if rule is None:
        raise ValueError("rule_id is not present in the supplied rule pack")

    gate = evaluate_input_requirements(pack, context, as_of=as_of)
    base: _RuleConditionMetadata = {
        "pack_id": pack.pack_id,
        "pack_version": pack.version,
        "pack_sha256": gate.pack_sha256,
        "rule_id": rule.rule_id,
    }
    if gate.status == "blocked":
        return RuleConditionResult(
            status="blocked",
            reason_codes=("input_gate_blocked", *gate.reason_codes),
            condition_expressions_evaluated=False,
            **base,
        )
    if gate.status == "not_evaluable":
        return RuleConditionResult(
            status="not_evaluable",
            reason_codes=("input_gate_not_evaluable", *gate.reason_codes),
            condition_expressions_evaluated=False,
            **base,
        )

    values = context.get("values", {})
    quality_flags = context.get("quality_flags", {})
    if not isinstance(values, dict) or not isinstance(quality_flags, dict):
        return RuleConditionResult(
            status="not_evaluable",
            reason_codes=("input_context_schema_invalid",),
            condition_expressions_evaluated=False,
            **base,
        )

    required_inputs_by_path = {item.input_path: item for item in pack.required_inputs}
    for expression in rule.applicability:
        outcome = _evaluate_expression(expression, values, quality_flags, required_inputs_by_path)
        if outcome == "not_evaluable":
            return RuleConditionResult(
                status="not_evaluable",
                reason_codes=("applicability_input_not_evaluable",),
                condition_expressions_evaluated=True,
                **base,
            )
        if outcome == "not_matched":
            return RuleConditionResult(
                status="not_applicable",
                reason_codes=("applicability_condition_not_met",),
                condition_expressions_evaluated=True,
                **base,
            )

    for expression in rule.exclusions:
        outcome = _evaluate_expression(
            expression, values, quality_flags, required_inputs_by_path
        )
        if outcome == "not_evaluable":
            return RuleConditionResult(
                status="not_evaluable",
                reason_codes=("exclusion_input_not_evaluable",),
                condition_expressions_evaluated=True,
                **base,
            )
        if outcome == "matched":
            return RuleConditionResult(
                status="excluded",
                reason_codes=("exclusion_condition_matched",),
                condition_expressions_evaluated=True,
                **base,
            )

    return RuleConditionResult(
        status="applicable",
        reason_codes=("applicability_passed_no_exclusion_matched",),
        result_code=rule.result_code,
        condition_expressions_evaluated=True,
        **base,
    )
