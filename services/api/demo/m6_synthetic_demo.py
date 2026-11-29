"""Reproducible, non-clinical M6 engineering demonstration.

This module is not connected to the application API, rule-pack registry, patient records,
or any clinical workflow. Its synthetic approval/source metadata exists only to exercise
the neutral M6 evaluator's lifecycle gates in an isolated demonstration.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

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

DEMO_DATE = date(2026, 11, 29)
DEMO_VERSION = "m6-synthetic-demo/1.0"
FIXTURE_PATH = Path(__file__).with_name("m6_synthetic_cases.json")


def _canonical_json(value: Any) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _sha256(value: Any) -> str:
    return hashlib.sha256(_canonical_json(value)).hexdigest()


def build_synthetic_pack() -> RulePackManifest:
    """Build a fixture-only pack; metadata is not a real approval or source licence."""
    return RulePackManifest(
        pack_id="synthetic.nonclinical-workflow-demo",
        version="0.1.0-demo",
        jurisdiction="ZZ",
        care_pathway="synthetic-routing-demonstration-only",
        state=RulePackState.APPROVED,
        effective_from=date(2026, 1, 1),
        effective_to=date(2027, 1, 1),
        evidence_sources=(
            EvidenceSourceReference(
                source_id="demo.synthetic-fixture",
                source_version_id="00000000-0000-4000-8000-000000000006",
                document_sha256=hashlib.sha256(
                    b"synthetic M6 fixture only; not a real guideline"
                ).hexdigest(),
                title="Original synthetic test fixture; contains no clinical guidance",
                version="fixture-1",
                jurisdiction="ZZ",
                locator="fixture:m6-synthetic-routing",
                rights_state=RightsState.CLEARED,
            ),
        ),
        approvals=(
            ApprovalRecord(
                approver_subject="synthetic-fixture-only",
                approver_role="qualified_clinician",
                approval_scope="synthetic-routing-demonstration-only",
                approved_at=datetime(2026, 11, 29, tzinfo=timezone.utc),
                approval_reference="NOT-A-REAL-CLINICIAN-APPROVAL",
            ),
        ),
        required_inputs=(
            RequiredInput(
                requirement_id="synthetic-category",
                input_path="context.category",
                description="Synthetic category label; no clinical meaning",
                value_type="string",
            ),
            RequiredInput(
                requirement_id="synthetic-exclusion-switch",
                input_path="context.excluded",
                description="Synthetic exclusion toggle; no clinical meaning",
                value_type="boolean",
            ),
            RequiredInput(
                requirement_id="synthetic-measurement",
                input_path="measurement.value",
                description="Synthetic numeric value; no physical or clinical unit",
                value_type="number",
                unit_path="measurement.unit",
                accepted_units=("unit.fixture.alpha", "unit.fixture.beta"),
            ),
        ),
        rules=(
            RuleDefinition(
                rule_id="synthetic.category-route",
                description="Synthetic category predicate; not clinical logic",
                result_code="synthetic_category_route_matched",
                applicability=(
                    RuleExpression(
                        expression_id="synthetic.category-is-alpha",
                        input_path="context.category",
                        operator="equals",
                        expected_value="alpha",
                    ),
                ),
                exclusions=(
                    RuleExpression(
                        expression_id="synthetic.explicit-exclusion",
                        input_path="context.excluded",
                        operator="equals",
                        expected_value=True,
                    ),
                ),
            ),
            RuleDefinition(
                rule_id="synthetic.unit-route",
                description="Synthetic exact-unit predicate; not clinical logic",
                result_code="synthetic_unit_route_matched",
                applicability=(
                    RuleExpression(
                        expression_id="synthetic.numeric-comparison",
                        input_path="measurement.value",
                        operator="greater_than",
                        expected_value=10,
                        unit_token="unit.fixture.alpha",
                    ),
                ),
            ),
        ),
    )


def load_cases() -> list[dict[str, Any]]:
    with FIXTURE_PATH.open("r", encoding="utf-8") as fixture_file:
        parsed = json.load(fixture_file)
    if not isinstance(parsed, list) or not parsed:
        raise ValueError("M6 demo fixture must be a non-empty JSON array")
    return parsed


def run_demo() -> dict[str, Any]:
    """Run fixed synthetic cases and return a deterministic, value-free report."""
    pack = build_synthetic_pack()
    pack_hash = _sha256(pack.model_dump(mode="json"))
    case_results: list[dict[str, Any]] = []
    seen_case_ids: set[str] = set()

    for case in load_cases():
        case_id = case["case_id"]
        rule_id = case["rule_id"]
        if case_id in seen_case_ids:
            raise ValueError(f"Duplicate synthetic case_id: {case_id}")
        seen_case_ids.add(case_id)

        context = case["context"]
        result = evaluate_rule_conditions(
            pack,
            rule_id,
            context,
            as_of=DEMO_DATE,
        )
        actual = result.status
        expected = case["expected_status"]
        if result.input_snapshot_sha256 is None:
            raise ValueError(f"Non-canonical synthetic context in case {case_id}")
        case_results.append(
            {
                "case_id": case_id,
                "description": case["description"],
                "rule_id": rule_id,
                "expected_status": expected,
                "actual_status": actual,
                "passed": actual == expected,
                "input_sha256": result.input_snapshot_sha256,
                "result": result.model_dump(mode="json"),
            }
        )

    failed = sum(not item["passed"] for item in case_results)
    report: dict[str, Any] = {
        "demo_id": "NORTHSTAR-M6-SYNTHETIC-RULES",
        "demo_version": DEMO_VERSION,
        "as_of": DEMO_DATE.isoformat(),
        "scope": "synthetic_non_clinical_engineering_demonstration",
        "clinical_use_authorized": False,
        "clinical_rule_logic_executed": False,
        "clinical_recommendation_generated": False,
        "source_and_approval_metadata": "synthetic_fixture_only_not_real_clearance_or_approval",
        "rule_pack": {
            "pack_id": pack.pack_id,
            "version": pack.version,
            "manifest_sha256": pack_hash,
            "rule_ids": [rule.rule_id for rule in pack.rules],
        },
        "summary": {
            "case_count": len(case_results),
            "passed": len(case_results) - failed,
            "failed": failed,
        },
        "cases": case_results,
    }
    report["report_sha256"] = _sha256(report)
    return report


def main() -> int:
    report = run_demo()
    print(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False))
    return 0 if report["summary"]["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
