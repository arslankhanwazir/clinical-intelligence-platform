import hashlib
import json
import math
from datetime import date
from typing import Any, Literal, TypedDict

from pydantic import BaseModel, ConfigDict

from app.clinical_rules.engine import evaluate_input_requirements, pack_manifest_sha256
from app.clinical_rules.workflow import verify_workflow_event_chain
from app.clinical_rules.schemas import (
    EvidenceSourceReference,
    RequiredInput,
    RuleExpression,
    RulePackManifest,
)

_MISSING = object()


class RuleConditionResult(BaseModel):
    """Neutral condition outcome with reproducibility metadata, never a clinical recommendation."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    status: Literal["blocked", "not_evaluable", "not_applicable", "excluded", "applicable"]
    reason_codes: tuple[str, ...]
    pack_id: str
    pack_version: str
    pack_sha256: str
    rule_id: str
    effective_from: date | None
    effective_to: date | None
    evaluated_on: date
    evidence_sources: tuple[EvidenceSourceReference, ...]
    input_snapshot_sha256: str | None
    approval_event_id: str | None = None
    approval_event_sha256: str | None = None
    result_code: str | None = None
    condition_expressions_evaluated: bool = False
    clinical_rule_logic_executed: Literal[False] = False
    clinical_recommendation_generated: Literal[False] = False


class _RuleConditionMetadata(TypedDict):
    pack_id: str
    pack_version: str
    pack_sha256: str
    rule_id: str
    effective_from: date | None
    effective_to: date | None
    evaluated_on: date
    evidence_sources: tuple[EvidenceSourceReference, ...]
    input_snapshot_sha256: str | None
    approval_event_id: str | None
    approval_event_sha256: str | None


def _get_path(values: dict[str, Any], path: str) -> Any:
    current: Any = values
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return _MISSING
        current = current[part]
    return current


def _context_sha256(context: Any) -> str | None:
    """Hash the exact JSON input snapshot without returning or persisting its values.

    Non-JSON values, mixed/non-string object keys and non-finite numbers cannot be reproduced
    safely. In those cases the evaluator abstains instead of evaluating an unhashable snapshot.
    """
    try:
        payload = json.dumps(
            context,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError):
        return None
    return hashlib.sha256(payload).hexdigest()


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


def _trusted_workflow_blockers(
    *,
    pack: RulePackManifest,
    manifest_sha256: str,
    workflow_events: list[Any] | None,
    reviewer_subjects: frozenset[str] | None,
    trusted_sources: tuple[EvidenceSourceReference, ...] | None,
    pack_author: str | None,
    tenant_id: str | None,
    pack_version_id: str | None,
) -> tuple[tuple[str, ...], Any | None]:
    """Require server-resolved, manifest-bound approval and M7 source attestations."""
    if (
        not workflow_events
        or reviewer_subjects is None
        or trusted_sources is None
        or not pack_author
        or not tenant_id
        or not pack_version_id
    ):
        return (("trusted_approval_context_missing",), None)
    if not verify_workflow_event_chain(
        workflow_events, expected_manifest_sha256=manifest_sha256
    ):
        return (("rule_pack_workflow_history_integrity_failed",), None)
    if any(
        event.tenant_id != tenant_id or event.rule_pack_version_id != pack_version_id
        for event in workflow_events
    ):
        return (("rule_pack_workflow_tenant_or_version_mismatch",), None)
    if workflow_events[-1].to_state != "active":
        return (("rule_pack_not_active",), None)

    approvals = [
        event for event in workflow_events
        if event.event_type == "approved"
        and event.from_state == "in_review"
        and event.to_state == "approved"
    ]
    if not approvals:
        return (("rule_pack_approval_event_missing",), None)
    approval = approvals[-1]
    reference = approval.approval_reference or ""
    if (
        approval.actor_sub == pack_author
        or approval.actor_sub not in reviewer_subjects
        or not reference.startswith("sha256:")
        or len(reference) != 71
        or any(character not in "0123456789abcdef" for character in reference[7:])
    ):
        return (("rule_pack_approval_reviewer_not_trusted",), None)

    if any(
        not source.source_version_id or not source.document_sha256
        for source in pack.evidence_sources
    ):
        return (("m7_source_version_binding_missing",), None)
    expected_by_version = {
        source.source_version_id: source
        for source in pack.evidence_sources
        if source.source_version_id is not None
    }
    trusted_by_version = {
        source.source_version_id: source
        for source in trusted_sources
        if source.source_version_id is not None
    }
    if (
        not expected_by_version
        or len(expected_by_version) != len(pack.evidence_sources)
        or len(trusted_by_version) != len(trusted_sources)
        or set(expected_by_version) != set(trusted_by_version)
    ):
        return (("m7_source_version_missing_or_duplicated",), None)

    for version_id, expected in expected_by_version.items():
        trusted = trusted_by_version[version_id]
        if trusted.rights_state.value != "cleared":
            return (("m7_source_rights_not_cleared",), None)
        for field in (
            "source_id",
            "source_version_id",
            "document_sha256",
            "title",
            "version",
            "jurisdiction",
            "locator",
        ):
            if getattr(expected, field) != getattr(trusted, field):
                return (("m7_source_reference_mismatch",), None)
        if trusted.jurisdiction != pack.jurisdiction:
            return (("m7_source_jurisdiction_mismatch",), None)
    return ((), approval)


def evaluate_rule_conditions(
    pack: RulePackManifest,
    rule_id: str,
    context: dict[str, Any],
    *,
    as_of: date | None = None,
    trusted_workflow_events: list[Any] | None = None,
    trusted_reviewer_subjects: frozenset[str] | None = None,
    trusted_source_references: tuple[EvidenceSourceReference, ...] | None = None,
    pack_author: str | None = None,
    tenant_id: str | None = None,
    pack_version_id: str | None = None,
) -> RuleConditionResult:
    """Evaluate generic applicability/exclusion predicates with exact result lineage.

    This is neutral predicate machinery only. It contains no clinical thresholds, unit conversions,
    diagnoses, treatment logic or patient-facing recommendations. The API does not expose it.
    """
    rule = next((item for item in pack.rules if item.rule_id == rule_id), None)
    if rule is None:
        raise ValueError("rule_id is not present in the supplied rule pack")

    evaluation_date = as_of or date.today()
    pack_digest = pack_manifest_sha256(pack)
    if not isinstance(context, dict):
        return RuleConditionResult(
            status="not_evaluable",
            reason_codes=("input_context_schema_invalid",),
            pack_id=pack.pack_id,
            pack_version=pack.version,
            pack_sha256=pack_digest,
            rule_id=rule.rule_id,
            effective_from=pack.effective_from,
            effective_to=pack.effective_to,
            evaluated_on=evaluation_date,
            evidence_sources=pack.evidence_sources,
            input_snapshot_sha256=None,
            condition_expressions_evaluated=False,
        )

    digest = _context_sha256(context)
    base: _RuleConditionMetadata = {
        "pack_id": pack.pack_id,
        "pack_version": pack.version,
        "pack_sha256": pack_digest,
        "rule_id": rule.rule_id,
        "effective_from": pack.effective_from,
        "effective_to": pack.effective_to,
        "evaluated_on": evaluation_date,
        "evidence_sources": pack.evidence_sources,
        "input_snapshot_sha256": digest,
        "approval_event_id": None,
        "approval_event_sha256": None,
    }

    trusted_mode = any(
        value is not None
        for value in (
            trusted_workflow_events,
            trusted_reviewer_subjects,
            trusted_source_references,
            pack_author,
            tenant_id,
            pack_version_id,
        )
    )
    if trusted_mode:
        trust_reasons, approval_event = _trusted_workflow_blockers(
            pack=pack,
            manifest_sha256=pack_digest,
            workflow_events=trusted_workflow_events,
            reviewer_subjects=trusted_reviewer_subjects,
            trusted_sources=trusted_source_references,
            pack_author=pack_author,
            tenant_id=tenant_id,
            pack_version_id=pack_version_id,
        )
        if trust_reasons:
            return RuleConditionResult(
                status="blocked",
                reason_codes=trust_reasons,
                condition_expressions_evaluated=False,
                **base,
            )
        assert approval_event is not None and trusted_source_references is not None
        base["evidence_sources"] = trusted_source_references
        base["approval_event_id"] = approval_event.id
        base["approval_event_sha256"] = approval_event.event_sha256

    # A result is only reproducible if its exact input snapshot can be canonicalized and hashed.
    # Never echo the snapshot or fall back to a hash of repr()/str() output.
    if digest is None:
        return RuleConditionResult(
            status="not_evaluable",
            reason_codes=("input_snapshot_not_canonicalizable",),
            pack_id=pack.pack_id,
            pack_version=pack.version,
            pack_sha256=pack_digest,
            rule_id=rule.rule_id,
            effective_from=pack.effective_from,
            effective_to=pack.effective_to,
            evaluated_on=evaluation_date,
            evidence_sources=pack.evidence_sources,
            input_snapshot_sha256=None,
            condition_expressions_evaluated=False,
        )

    gate = evaluate_input_requirements(
        pack,
        context,
        as_of=evaluation_date,
        trusted_workflow_approval=trusted_mode,
        trusted_source_clearance=trusted_mode,
    )
    base["pack_sha256"] = gate.pack_sha256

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
        outcome = _evaluate_expression(expression, values, quality_flags, required_inputs_by_path)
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
