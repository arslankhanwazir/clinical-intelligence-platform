import hashlib
import json
import math
from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from app.clinical_rules.schemas import (
    RightsState,
    RulePackManifest,
    RulePackState,
)


class InputGateResult(BaseModel):
    """Result of type/presence/unit checks only; never a clinical assessment."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    status: Literal["blocked", "not_evaluable", "input_requirements_satisfied"]
    reason_codes: tuple[str, ...] = ()
    missing_inputs: tuple[str, ...] = ()
    invalid_inputs: tuple[str, ...] = ()
    missing_units: tuple[str, ...] = ()
    invalid_units: tuple[str, ...] = ()
    unusable_inputs: tuple[str, ...] = ()
    pack_id: str
    pack_version: str
    pack_sha256: str
    evidence_source_ids: tuple[str, ...] = ()
    clinical_rule_logic_executed: Literal[False] = False


def pack_manifest_sha256(pack: RulePackManifest) -> str:
    canonical = json.dumps(
        pack.model_dump(mode="json"),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _approval_metadata_present(pack: RulePackManifest) -> bool:
    """Check metadata shape only. Trusted identity/credential checks belong in the API layer."""
    for approval in pack.approvals:
        if (
            approval.approver_role == "qualified_clinician"
            and approval.approval_scope == pack.care_pathway
            and approval.approver_subject.strip()
            and approval.approval_reference.strip()
        ):
            return True
    return False


def _pack_blockers(
    pack: RulePackManifest,
    as_of: date,
    *,
    trusted_workflow_approval: bool = False,
    trusted_source_clearance: bool = False,
) -> list[str]:
    blockers: list[str] = []
    if pack.state != RulePackState.APPROVED and not trusted_workflow_approval:
        blockers.append("rule_pack_not_approved")
    if pack.effective_from is None:
        blockers.append("effective_start_date_missing")
    elif as_of < pack.effective_from:
        blockers.append("rule_pack_not_yet_effective")
    if pack.effective_to is None:
        blockers.append("effective_end_date_missing")
    elif as_of > pack.effective_to:
        blockers.append("rule_pack_expired")
    if not pack.evidence_sources:
        blockers.append("evidence_sources_missing")
    elif not trusted_source_clearance and any(
        source.rights_state != RightsState.CLEARED for source in pack.evidence_sources
    ):
        blockers.append("evidence_rights_not_cleared")
    if not trusted_workflow_approval and not _approval_metadata_present(pack):
        blockers.append("qualified_clinician_approval_metadata_missing")
    if not pack.required_inputs:
        blockers.append("required_input_contract_missing")
    return blockers


def _get_path(values: dict[str, Any], path: str) -> Any:
    current: Any = values
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def _is_present(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, dict, tuple, set)):
        return len(value) > 0
    # Zero and False are valid present values; the engine does not interpret them clinically.
    return True


def _matches_value_type(value: Any, value_type: str) -> bool:
    if value_type == "any":
        return True
    if value_type == "number":
        return type(value) is int or (type(value) is float and math.isfinite(value))
    if value_type == "string":
        return isinstance(value, str)
    if value_type == "boolean":
        return isinstance(value, bool)
    if value_type == "object":
        return isinstance(value, dict)
    if value_type == "array":
        return isinstance(value, list)
    return False


def _valid_quality_flags(value: dict[str, Any]) -> bool:
    """Require a dotted-path -> list of non-empty string flag codes mapping."""
    return all(
        isinstance(path, str)
        and bool(path.strip())
        and isinstance(flags, list)
        and all(isinstance(flag, str) and bool(flag.strip()) for flag in flags)
        for path, flags in value.items()
    )


def evaluate_input_requirements(
    pack: RulePackManifest,
    context: dict[str, Any],
    *,
    as_of: date | None = None,
    trusted_workflow_approval: bool = False,
    trusted_source_clearance: bool = False,
) -> InputGateResult:
    """Gate a pack and check field presence, declared value types and exact unit tokens.

    Expected context:
      {
        "values": {
          "patient": {"some_field": 12.3, "some_unit": "unit.fixture"}
        },
        "quality_flags": {"patient.some_field": ["stale", "conflict"]}
      }

    Unit tokens are compared exactly and case-sensitively. Unit-bearing inputs must be declared
    numeric and finite. No unit conversion, interpretation, range check, score, diagnosis or
    treatment logic is performed. Any quality flag on a required value or its required unit
    makes that input unusable. Values are never copied into the result.
    """
    evaluation_date = as_of or date.today()
    digest = pack_manifest_sha256(pack)
    source_ids = tuple(source.source_id for source in pack.evidence_sources)
    blockers = _pack_blockers(
        pack,
        evaluation_date,
        trusted_workflow_approval=trusted_workflow_approval,
        trusted_source_clearance=trusted_source_clearance,
    )

    if blockers:
        return InputGateResult(
            status="blocked",
            reason_codes=tuple(blockers),
            pack_id=pack.pack_id,
            pack_version=pack.version,
            pack_sha256=digest,
            evidence_source_ids=source_ids,
        )

    values = context.get("values", {})
    quality_flags = context.get("quality_flags", {})
    if (
        not isinstance(values, dict)
        or not isinstance(quality_flags, dict)
        or not _valid_quality_flags(quality_flags)
    ):
        return InputGateResult(
            status="not_evaluable",
            reason_codes=("input_context_schema_invalid",),
            pack_id=pack.pack_id,
            pack_version=pack.version,
            pack_sha256=digest,
            evidence_source_ids=source_ids,
        )

    missing: list[str] = []
    invalid: list[str] = []
    missing_units: list[str] = []
    invalid_units: list[str] = []
    unusable: list[str] = []

    for requirement in pack.required_inputs:
        path = requirement.input_path
        value = _get_path(values, path)
        if not _is_present(value):
            missing.append(path)
            continue

        if not _matches_value_type(value, requirement.value_type):
            invalid.append(path)

        if quality_flags.get(path):
            unusable.append(path)

        if requirement.unit_path is not None:
            unit_path = requirement.unit_path
            unit_value = _get_path(values, unit_path)
            if not _is_present(unit_value):
                missing_units.append(unit_path)
            elif not isinstance(unit_value, str) or unit_value not in requirement.accepted_units:
                invalid_units.append(unit_path)
            if quality_flags.get(unit_path):
                unusable.append(unit_path)

    if missing or invalid or missing_units or invalid_units or unusable:
        reasons: list[str] = []
        if missing:
            reasons.append("required_inputs_missing")
        if invalid:
            reasons.append("required_inputs_wrong_type")
        if missing_units:
            reasons.append("required_units_missing")
        if invalid_units:
            reasons.append("required_units_not_allowed")
        if unusable:
            reasons.append("required_inputs_have_quality_flags")
        return InputGateResult(
            status="not_evaluable",
            reason_codes=tuple(reasons),
            missing_inputs=tuple(sorted(set(missing))),
            invalid_inputs=tuple(sorted(set(invalid))),
            missing_units=tuple(sorted(set(missing_units))),
            invalid_units=tuple(sorted(set(invalid_units))),
            unusable_inputs=tuple(sorted(set(unusable))),
            pack_id=pack.pack_id,
            pack_version=pack.version,
            pack_sha256=digest,
            evidence_source_ids=source_ids,
        )

    return InputGateResult(
        status="input_requirements_satisfied",
        reason_codes=("input_type_presence_and_exact_unit_checks_only",),
        pack_id=pack.pack_id,
        pack_version=pack.version,
        pack_sha256=digest,
        evidence_source_ids=source_ids,
    )
