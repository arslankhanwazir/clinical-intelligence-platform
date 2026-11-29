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
    input_path_override: str | None = None,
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
    input_path = input_path_override or (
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
                source_version_id="00000000-0000-4000-8000-000000000001",
                document_sha256="a" * 64,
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
    assert result.clinical_rule_logic_executed is False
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
    assert result.clinical_rule_logic_executed is False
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
    pack = _approved_synthetic_pack(
        value_type="any",
        rule=rule,
        input_path_override="context.score",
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


def _unit_bound_synthetic_pack(unit_token: str | None) -> RulePackManifest:
    """Two allowed synthetic unit labels prove that each expression must select one exact token."""
    rule = RuleDefinition(
        rule_id="synthetic.unit-bound-comparison",
        description="Synthetic numeric comparison with explicit unit binding",
        result_code="synthetic_unit_bound_match",
        applicability=(
            RuleExpression(
                expression_id="synthetic.unit-bound-greater-than",
                input_path="context.measurement",
                operator="greater_than",
                expected_value=10,
                unit_token=unit_token,
            ),
        ),
    )
    return RulePackManifest(
        pack_id="synthetic.unit-bound-pack",
        version="0.0.1-test",
        jurisdiction="XX",
        care_pathway="synthetic-unit-binding-tests-only",
        state=RulePackState.APPROVED,
        effective_from=date(2026, 1, 1),
        effective_to=date(2027, 1, 1),
        evidence_sources=(
            EvidenceSourceReference(
                source_id="synthetic-unit-evidence",
                source_version_id="00000000-0000-4000-8000-000000000002",
                document_sha256="b" * 64,
                title="Synthetic unit evidence fixture",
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
                approval_scope="synthetic-unit-binding-tests-only",
                approved_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
                approval_reference="test-fixture-not-an-approval",
            ),
        ),
        required_inputs=(
            RequiredInput(
                requirement_id="synthetic-measurement",
                input_path="context.measurement",
                description="Synthetic numeric test value; no clinical meaning",
                value_type="number",
                unit_path="context.unit",
                accepted_units=("unit.fixture.alpha", "unit.fixture.beta"),
            ),
        ),
        rules=(rule,),
    )


def test_rule_condition_requires_and_matches_one_exact_declared_unit():
    pack = _unit_bound_synthetic_pack("unit.fixture.alpha")
    result = evaluate_rule_conditions(
        pack,
        "synthetic.unit-bound-comparison",
        {
            "values": {
                "context": {
                    "measurement": 11.5,
                    "unit": "unit.fixture.alpha",
                }
            },
            "quality_flags": {},
        },
        as_of=date(2026, 6, 1),
    )

    assert result.status == "applicable"
    assert result.result_code == "synthetic_unit_bound_match"
    assert result.clinical_rule_logic_executed is False


def test_other_allowed_unit_abstains_instead_of_converting():
    pack = _unit_bound_synthetic_pack("unit.fixture.alpha")
    result = evaluate_rule_conditions(
        pack,
        "synthetic.unit-bound-comparison",
        {
            "values": {
                "context": {
                    "measurement": 11.5,
                    "unit": "unit.fixture.beta",
                }
            },
            "quality_flags": {},
        },
        as_of=date(2026, 6, 1),
    )

    assert result.status == "not_evaluable"
    assert result.result_code is None


def test_unit_bearing_rule_expression_without_exact_unit_is_rejected():
    with pytest.raises(ValidationError, match="exact unit_token"):
        _unit_bound_synthetic_pack(None)


def test_rule_expression_unit_must_be_in_required_input_allow_list():
    with pytest.raises(ValidationError, match="accepted_units"):
        _unit_bound_synthetic_pack("unit.fixture.gamma")


@pytest.mark.parametrize(
    ("operator", "expected_value", "actual", "value_type", "input_path"),
    [
        ("equals", "alpha", "alpha", "string", "context.category"),
        ("not_equals", "beta", "alpha", "string", "context.category"),
        ("one_of", ("alpha", "beta"), "alpha", "string", "context.category"),
        ("not_one_of", ("beta", "gamma"), "alpha", "string", "context.category"),
        ("greater_than", 10, 11, "number", "context.score"),
        ("greater_than_or_equal", 10, 10, "number", "context.score"),
        ("less_than", 10, 9, "number", "context.score"),
        ("less_than_or_equal", 10, 10, "number", "context.score"),
    ],
)
def test_all_declared_rule_expression_operators_execute_deterministically(
    operator, expected_value, actual, value_type, input_path
):
    rule = RuleDefinition(
        rule_id="synthetic.operator-matrix",
        description="Synthetic operator coverage; no clinical meaning",
        result_code="synthetic_operator_matched",
        applicability=(
            RuleExpression(
                expression_id=f"synthetic.{operator}",
                input_path=input_path,
                operator=operator,
                expected_value=expected_value,
            ),
        ),
    )
    pack = _approved_synthetic_pack(value_type=value_type, rule=rule)
    key = input_path.split(".")[-1]
    context = {
        "values": {"context": {key: actual}},
        "quality_flags": {},
    }
    result = evaluate_rule_conditions(pack, rule.rule_id, context, as_of=date(2026, 6, 1))
    assert result.status == "applicable"
    assert result.result_code == "synthetic_operator_matched"
    assert result.condition_expressions_evaluated is True


def _trusted_workflow_events(pack, tenant_id: str, pack_version_id: str):
    from types import SimpleNamespace

    from app.clinical_rules.engine import pack_manifest_sha256
    from app.clinical_rules.workflow import _hash_workflow_event, _workflow_event_payload

    manifest_sha256 = pack_manifest_sha256(pack)
    transitions = (
        ("submitted_for_review", "draft", "in_review", "pack-author", None),
        ("approved", "in_review", "approved", "trusted-reviewer", "sha256:" + "c" * 64),
        ("activated", "approved", "active", "trusted-reviewer", None),
    )
    events = []
    previous_hash = "0" * 64
    occurred_at = datetime(2026, 6, 1, tzinfo=timezone.utc)
    for sequence_no, (event_type, from_state, to_state, actor_sub, approval_reference) in enumerate(
        transitions, start=1
    ):
        event_id = f"synthetic-event-{sequence_no}"
        payload = _workflow_event_payload(
            event_id=event_id,
            tenant_id=tenant_id,
            pack_id=pack_version_id,
            sequence_no=sequence_no,
            event_type=event_type,
            from_state=from_state,
            to_state=to_state,
            manifest_sha256=manifest_sha256,
            actor_sub=actor_sub,
            approval_reference=approval_reference,
            reason=None,
            occurred_at=occurred_at,
            previous_event_sha256=previous_hash,
        )
        event_hash = _hash_workflow_event(payload)
        event = SimpleNamespace(**payload, event_sha256=event_hash)
        event.occurred_at = occurred_at
        events.append(event)
        previous_hash = event_hash
    return events


def test_trusted_evaluator_requires_manifest_bound_approval_and_exact_m7_source():
    source_pack = _approved_synthetic_pack()
    pack = source_pack.model_copy(update={"state": RulePackState.DRAFT, "approvals": ()})
    trusted_sources = tuple(
        item.model_copy(update={"rights_state": RightsState.CLEARED})
        for item in pack.evidence_sources
    )
    events = _trusted_workflow_events(pack, "tenant-trusted", "rule-version-001")
    context = {
        "values": {"context": {"category": "alpha"}},
        "quality_flags": {},
    }
    result = evaluate_rule_conditions(
        pack,
        "synthetic.category-check",
        context,
        as_of=date(2026, 6, 1),
        trusted_workflow_events=events,
        trusted_reviewer_subjects=frozenset({"trusted-reviewer"}),
        trusted_source_references=trusted_sources,
        pack_author="pack-author",
        tenant_id="tenant-trusted",
        pack_version_id="rule-version-001",
    )
    assert result.status == "applicable"
    assert result.approval_event_id == "synthetic-event-2"
    assert result.approval_event_sha256 == events[1].event_sha256
    assert result.evidence_sources == trusted_sources


def test_trusted_evaluator_rejects_tampered_approval_event():
    source_pack = _approved_synthetic_pack()
    pack = source_pack.model_copy(update={"state": RulePackState.DRAFT, "approvals": ()})
    trusted_sources = tuple(
        item.model_copy(update={"rights_state": RightsState.CLEARED})
        for item in pack.evidence_sources
    )
    events = _trusted_workflow_events(pack, "tenant-trusted", "rule-version-001")
    events[1].approval_reference = "sha256:" + "f" * 64
    result = evaluate_rule_conditions(
        pack,
        "synthetic.category-check",
        {"values": {"context": {"category": "alpha"}}, "quality_flags": {}},
        trusted_workflow_events=events,
        trusted_reviewer_subjects=frozenset({"trusted-reviewer"}),
        trusted_source_references=trusted_sources,
        pack_author="pack-author",
        tenant_id="tenant-trusted",
        pack_version_id="rule-version-001",
    )
    assert result.status == "blocked"
    assert "rule_pack_workflow_history_integrity_failed" in result.reason_codes


def test_trusted_evaluator_rejects_unreviewed_m7_rights_or_wrong_source_hash():
    source_pack = _approved_synthetic_pack()
    pack = source_pack.model_copy(update={"state": RulePackState.DRAFT, "approvals": ()})
    events = _trusted_workflow_events(pack, "tenant-trusted", "rule-version-001")
    unreviewed = tuple(
        item.model_copy(update={"rights_state": RightsState.UNREVIEWED})
        for item in pack.evidence_sources
    )
    context = {"values": {"context": {"category": "alpha"}}, "quality_flags": {}}
    result = evaluate_rule_conditions(
        pack,
        "synthetic.category-check",
        context,
        trusted_workflow_events=events,
        trusted_reviewer_subjects=frozenset({"trusted-reviewer"}),
        trusted_source_references=unreviewed,
        pack_author="pack-author",
        tenant_id="tenant-trusted",
        pack_version_id="rule-version-001",
    )
    assert result.status == "blocked"
    assert "m7_source_rights_not_cleared" in result.reason_codes

    wrong_hash = tuple(
        item.model_copy(update={"rights_state": RightsState.CLEARED, "document_sha256": "d" * 64})
        for item in pack.evidence_sources
    )
    mismatch = evaluate_rule_conditions(
        pack,
        "synthetic.category-check",
        context,
        trusted_workflow_events=events,
        trusted_reviewer_subjects=frozenset({"trusted-reviewer"}),
        trusted_source_references=wrong_hash,
        pack_author="pack-author",
        tenant_id="tenant-trusted",
        pack_version_id="rule-version-001",
    )
    assert mismatch.status == "blocked"
    assert "m7_source_reference_mismatch" in mismatch.reason_codes


def test_trusted_evaluator_rejects_reviewer_without_trusted_membership():
    source_pack = _approved_synthetic_pack()
    pack = source_pack.model_copy(update={"state": RulePackState.DRAFT, "approvals": ()})
    events = _trusted_workflow_events(pack, "tenant-trusted", "rule-version-001")
    trusted_sources = tuple(
        item.model_copy(update={"rights_state": RightsState.CLEARED})
        for item in pack.evidence_sources
    )
    result = evaluate_rule_conditions(
        pack,
        "synthetic.category-check",
        {"values": {"context": {"category": "alpha"}}, "quality_flags": {}},
        trusted_workflow_events=events,
        trusted_reviewer_subjects=frozenset(),
        trusted_source_references=trusted_sources,
        pack_author="pack-author",
        tenant_id="tenant-trusted",
        pack_version_id="rule-version-001",
    )
    assert result.status == "blocked"
    assert "rule_pack_approval_reviewer_not_trusted" in result.reason_codes
