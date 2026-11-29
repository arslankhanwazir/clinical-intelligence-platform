from datetime import date, datetime, timezone

from app.clinical_rules.engine import evaluate_input_requirements
from app.clinical_rules.schemas import (
    ApprovalRecord,
    EvidenceSourceReference,
    RequiredInput,
    RightsState,
    RulePackManifest,
    RulePackState,
)


def _test_pack(**overrides) -> RulePackManifest:
    # Entirely synthetic fixture metadata; this is not a real clinician approval.
    values = {
        "pack_id": "test.hypertension-follow-up",
        "version": "0.0.1-test",
        "jurisdiction": "PK",
        "care_pathway": "adult-primary-care-hypertension-follow-up",
        "state": RulePackState.APPROVED,
        "effective_from": date(2026, 1, 1),
        "effective_to": date(2027, 1, 1),
        "evidence_sources": (
            EvidenceSourceReference(
                source_id="synthetic-guideline-fixture",
                title="Synthetic evidence metadata fixture",
                version="test-version",
                jurisdiction="PK",
                locator="section:test-only",
                rights_state=RightsState.CLEARED,
            ),
        ),
        "approvals": (
            ApprovalRecord(
                approver_subject="synthetic-test-reviewer",
                approver_role="qualified_clinician",
                approval_scope="adult-primary-care-hypertension-follow-up",
                approved_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
                approval_reference="test-fixture-only",
            ),
        ),
        "required_inputs": (
            RequiredInput(
                requirement_id="required-1",
                input_path="patient.example_value",
                description="Synthetic test field; no clinical meaning",
            ),
        ),
    }
    values.update(overrides)
    return RulePackManifest(**values)


def test_draft_pack_is_blocked_even_when_sources_exist():
    pack = _test_pack(state=RulePackState.DRAFT)
    result = evaluate_input_requirements(
        pack,
        {"values": {"patient": {"example_value": 123}}, "quality_flags": {}},
        as_of=date(2026, 6, 1),
    )
    assert result.status == "blocked"
    assert "rule_pack_not_approved" in result.reason_codes
    assert result.clinical_rule_logic_executed is False


def test_source_without_commercial_rights_blocks_pack():
    source = EvidenceSourceReference(
        source_id="restricted-source",
        title="Restricted source fixture",
        version="v1",
        jurisdiction="PK",
        locator="section:1",
        rights_state=RightsState.PERMISSION_REQUIRED,
    )
    pack = _test_pack(evidence_sources=(source,))
    result = evaluate_input_requirements(pack, {"values": {}, "quality_flags": {}})
    assert result.status == "blocked"
    assert "evidence_rights_not_cleared" in result.reason_codes


def test_missing_required_input_is_not_evaluable_not_a_pass():
    result = evaluate_input_requirements(
        _test_pack(),
        {"values": {"patient": {}}, "quality_flags": {}},
        as_of=date(2026, 6, 1),
    )
    assert result.status == "not_evaluable"
    assert result.missing_inputs == ("patient.example_value",)
    assert result.clinical_rule_logic_executed is False


def test_quality_flag_makes_required_input_unusable():
    result = evaluate_input_requirements(
        _test_pack(),
        {
            "values": {"patient": {"example_value": 123}},
            "quality_flags": {"patient.example_value": ["stale", "conflict"]},
        },
        as_of=date(2026, 6, 1),
    )
    assert result.status == "not_evaluable"
    assert result.unusable_inputs == ("patient.example_value",)


def test_zero_and_false_are_present_values_not_missing():
    pack = _test_pack(
        required_inputs=(
            RequiredInput(
                requirement_id="zero",
                input_path="measure.zero_value",
                description="Synthetic presence test",
            ),
            RequiredInput(
                requirement_id="false",
                input_path="measure.false_value",
                description="Synthetic presence test",
            ),
        )
    )
    result = evaluate_input_requirements(
        pack,
        {"values": {"measure": {"zero_value": 0, "false_value": False}}, "quality_flags": {}},
        as_of=date(2026, 6, 1),
    )
    assert result.status == "input_requirements_satisfied"
    assert result.clinical_rule_logic_executed is False


def test_expired_pack_is_blocked():
    result = evaluate_input_requirements(
        _test_pack(effective_to=date(2026, 5, 31)),
        {"values": {"patient": {"example_value": 123}}, "quality_flags": {}},
        as_of=date(2026, 6, 1),
    )
    assert result.status == "blocked"
    assert "rule_pack_expired" in result.reason_codes


def test_pack_hash_is_deterministic_and_bound_to_manifest():
    pack = _test_pack()
    first = evaluate_input_requirements(pack, {"values": {"patient": {"example_value": 1}}})
    second = evaluate_input_requirements(pack, {"values": {"patient": {"example_value": 1}}})
    changed = evaluate_input_requirements(
        _test_pack(version="0.0.2-test"), {"values": {"patient": {"example_value": 1}}}
    )
    assert first.pack_sha256 == second.pack_sha256
    assert first.pack_sha256 != changed.pack_sha256
