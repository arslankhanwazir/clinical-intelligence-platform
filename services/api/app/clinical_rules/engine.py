import hashlib
import json
from datetime import date
from typing import Any

from pydantic import BaseModel, ConfigDict

from app.clinical_rules.schemas import (
    RightsState,
    RulePackManifest,
    RulePackState,
)


class InputGateResult(BaseModel):
    """Result of input-presence checks only; never a clinical assessment."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    status: str
    reason_codes: tuple[str, ...] = ()
    missing_inputs: tuple[str, ...] = ()
    unusable_inputs: tuple[str, ...] = ()
    pack_id: str
    pack_version: str
    pack_sha256: str
    evidence_source_ids: tuple[str, ...] = ()
    clinical_rule_logic_executed: bool = False


def _pack_digest(pack: RulePackManifest) -> str:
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


def _pack_blockers(pack: RulePackManifest, as_of: date) -> list[str]:
    blockers: list[str] = []
    if pack.state != RulePackState.APPROVED:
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
    elif any(source.rights_state != RightsState.CLEARED for source in pack.evidence_sources):
        blockers.append("evidence_rights_not_cleared")
    if not _approval_metadata_present(pack):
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


def evaluate_input_requirements(
    pack: RulePackManifest,
    context: dict[str, Any],
    *,
    as_of: date | None = None,
) -> InputGateResult:
    """Gate a pack and check required-field presence without evaluating clinical logic.

    Expected context:
      {
        "values": {"patient": {"some_field": "..."}},
        "quality_flags": {"patient.some_field": ["stale", "conflict"]}
      }

    Any quality flag on a required input makes that input unusable. Values are not copied
    into the result, logged, scored, converted or interpreted.
    """
    evaluation_date = as_of or date.today()
    digest = _pack_digest(pack)
    source_ids = tuple(source.source_id for source in pack.evidence_sources)
    blockers = _pack_blockers(pack, evaluation_date)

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
    if not isinstance(values, dict) or not isinstance(quality_flags, dict):
        return InputGateResult(
            status="not_evaluable",
            reason_codes=("input_context_schema_invalid",),
            pack_id=pack.pack_id,
            pack_version=pack.version,
            pack_sha256=digest,
            evidence_source_ids=source_ids,
        )

    missing: list[str] = []
    unusable: list[str] = []
    for requirement in pack.required_inputs:
        path = requirement.input_path
        if not _is_present(_get_path(values, path)):
            missing.append(path)
            continue
        flags = quality_flags.get(path, [])
        if flags:
            unusable.append(path)

    if missing or unusable:
        reasons: list[str] = []
        if missing:
            reasons.append("required_inputs_missing")
        if unusable:
            reasons.append("required_inputs_have_quality_flags")
        return InputGateResult(
            status="not_evaluable",
            reason_codes=tuple(reasons),
            missing_inputs=tuple(sorted(set(missing))),
            unusable_inputs=tuple(sorted(set(unusable))),
            pack_id=pack.pack_id,
            pack_version=pack.version,
            pack_sha256=digest,
            evidence_source_ids=source_ids,
        )

    return InputGateResult(
        status="input_requirements_satisfied",
        reason_codes=("input_presence_checks_only",),
        pack_id=pack.pack_id,
        pack_version=pack.version,
        pack_sha256=digest,
        evidence_source_ids=source_ids,
    )
