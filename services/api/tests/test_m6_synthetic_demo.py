from demo.m6_synthetic_demo import run_demo


def test_m6_synthetic_demo_matches_every_declared_case():
    report = run_demo()

    assert report["scope"] == "synthetic_non_clinical_engineering_demonstration"
    assert report["clinical_use_authorized"] is False
    assert report["clinical_rule_logic_executed"] is False
    assert report["clinical_recommendation_generated"] is False
    assert report["summary"] == {"case_count": 9, "passed": 9, "failed": 0}
    assert all(case["passed"] for case in report["cases"])
    assert all(case["result"]["clinical_rule_logic_executed"] is False for case in report["cases"])
    assert all(
        case["result"]["clinical_recommendation_generated"] is False for case in report["cases"]
    )


def test_m6_synthetic_demo_is_deterministic_and_value_free():
    first = run_demo()
    second = run_demo()

    assert first == second
    report_json = str(first)
    assert "alpha" not in report_json
    assert "beta" not in report_json
    assert "11.5" not in report_json
    assert len(first["report_sha256"]) == 64
    assert all(len(case["input_sha256"]) == 64 for case in first["cases"])


def test_m6_synthetic_demo_records_pack_and_case_lineage():
    report = run_demo()

    assert report["rule_pack"]["pack_id"] == "synthetic.nonclinical-workflow-demo"
    assert len(report["rule_pack"]["manifest_sha256"]) == 64
    assert set(report["rule_pack"]["rule_ids"]) == {
        "synthetic.category-route",
        "synthetic.unit-route",
    }
    assert {case["case_id"] for case in report["cases"]} == {
        f"M6-SYN-{index:03d}" for index in range(1, 10)
    }
    for case in report["cases"]:
        result = case["result"]
        assert case["input_sha256"] == result["input_snapshot_sha256"]
        assert result["pack_version"] == report["rule_pack"]["version"]
        assert result["effective_from"] == "2026-01-01"
        assert result["effective_to"] == "2027-01-01"
        assert result["evaluated_on"] == report["as_of"]
        assert result["evidence_sources"][0]["version"] == "fixture-1"
        assert result["evidence_sources"][0]["locator"] == "fixture:m6-synthetic-routing"
