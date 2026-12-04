import json
from datetime import date

from app.clinical_rules.evaluator import evaluate_rule_conditions
from demo.m6_synthetic_demo import build_synthetic_pack


def _context(value: float = 11.5) -> dict:
    return {
        "values": {
            "context": {"category": "alpha", "excluded": False},
            "measurement": {"value": value, "unit": "unit.fixture.alpha"},
        },
        "quality_flags": {},
    }


def test_rule_result_records_exact_pack_source_and_effective_date_lineage():
    pack = build_synthetic_pack()
    context = _context()
    result = evaluate_rule_conditions(
        pack,
        "synthetic.unit-route",
        context,
        as_of=date(2026, 11, 29),
    )

    assert result.status == "applicable"
    assert result.pack_id == pack.pack_id
    assert result.pack_version == pack.version
    assert len(result.pack_sha256) == 64
    assert result.effective_from == date(2026, 1, 1)
    assert result.effective_to == date(2027, 1, 1)
    assert result.evaluated_on == date(2026, 11, 29)
    assert len(result.evidence_sources) == 1
    assert result.evidence_sources[0].source_id == "demo.synthetic-fixture"
    assert result.evidence_sources[0].version == "fixture-1"
    assert result.evidence_sources[0].locator == "fixture:m6-synthetic-routing"
    assert len(result.input_snapshot_sha256 or "") == 64

    # The result carries only the input digest, never the synthetic input values.
    encoded_result = json.dumps(result.model_dump(mode="json"), sort_keys=True)
    assert "11.5" not in encoded_result
    assert '"alpha"' not in encoded_result
    assert result.clinical_rule_logic_executed is False
    assert result.clinical_recommendation_generated is False


def test_rule_result_input_fingerprint_is_stable_and_changes_with_input():
    pack = build_synthetic_pack()
    first = evaluate_rule_conditions(
        pack, "synthetic.unit-route", _context(11.5), as_of=date(2026, 11, 29)
    )
    repeated = evaluate_rule_conditions(
        pack, "synthetic.unit-route", _context(11.5), as_of=date(2026, 11, 29)
    )
    changed = evaluate_rule_conditions(
        pack, "synthetic.unit-route", _context(12.5), as_of=date(2026, 11, 29)
    )

    assert first.input_snapshot_sha256 == repeated.input_snapshot_sha256
    assert first.input_snapshot_sha256 != changed.input_snapshot_sha256


def test_non_canonicalizable_input_snapshot_abstains_without_string_fallback():
    pack = build_synthetic_pack()
    context = _context()
    context["values"]["unexpected_non_json_value"] = {1, 2, 3}

    result = evaluate_rule_conditions(
        pack,
        "synthetic.unit-route",
        context,
        as_of=date(2026, 11, 29),
    )

    assert result.status == "not_evaluable"
    assert result.reason_codes == ("input_snapshot_not_canonicalizable",)
    assert result.input_snapshot_sha256 is None
    assert result.condition_expressions_evaluated is False
    assert result.clinical_rule_logic_executed is False
    assert result.clinical_recommendation_generated is False


def test_non_object_context_abstains_without_raising():
    pack = build_synthetic_pack()

    result = evaluate_rule_conditions(
        pack,
        "synthetic.unit-route",
        ["not", "an", "object"],
        as_of=date(2026, 11, 29),
    )

    assert result.status == "not_evaluable"
    assert result.reason_codes == ("input_context_schema_invalid",)
    assert result.pack_sha256
    assert result.input_snapshot_sha256 is None
    assert result.clinical_rule_logic_executed is False
