"""Run the plan-mapped M10 synthetic software-safety benchmark and write a redacted report."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
API_ROOT = REPOSITORY_ROOT / "services" / "api"
REGISTRY_PATH = API_ROOT / "demo" / "m10_synthetic_benchmark.json"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _test_key(reference: str) -> tuple[str, str]:
    file_part, test_name = reference.split("::", maxsplit=1)
    return Path(file_part).name, test_name


def _collect_results(xml_path: Path) -> dict[tuple[str, str], str]:
    if not xml_path.exists():
        return {}
    root = ET.parse(xml_path).getroot()
    results: dict[tuple[str, str], str] = {}
    for case in root.findall(".//testcase"):
        file_name = case.attrib.get("classname", "").split(".")[-1] + ".py"
        test_name = case.attrib.get("name", "").split("[", maxsplit=1)[0]
        if case.find("failure") is not None or case.find("error") is not None:
            outcome = "failed"
        elif case.find("skipped") is not None:
            outcome = "skipped"
        else:
            outcome = "passed"
        key = (file_name, test_name)
        previous = results.get(key)
        if previous == "failed" or outcome == "failed":
            results[key] = "failed"
        elif previous == "passed" or outcome == "passed":
            results[key] = "passed"
        else:
            results[key] = "skipped"
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        default="artifacts/m10-synthetic-benchmark-report.json",
        help="Report path relative to repository root unless absolute.",
    )
    args = parser.parse_args()

    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    references = sorted(
        {reference for scenario in registry["scenarios"] for reference in scenario["test_refs"]}
    )
    pytest_targets: list[str] = []
    invalid_references: list[str] = []
    for reference in references:
        file_part, test_name = reference.split("::", maxsplit=1)
        parts = Path(file_part).parts
        if parts[:2] != ("services", "api"):
            invalid_references.append(reference)
            continue
        target_path = Path(*parts[2:])
        if not (API_ROOT / target_path).is_file():
            invalid_references.append(reference)
            continue
        pytest_targets.append(f"{target_path.as_posix()}::{test_name}")

    if invalid_references:
        print("Invalid benchmark test references: " + ", ".join(invalid_references))
        return 2

    started_at = _utc_now()
    report: dict[str, Any] = {
        "benchmark_id": registry["benchmark_id"],
        "benchmark_version": registry["benchmark_version"],
        "data_classification": registry["dataset"]["classification"],
        "jurisdiction": registry["dataset"]["jurisdiction"],
        "clinical_adjudication_status": registry["dataset"]["clinical_adjudication_status"],
        "clinical_thresholds": registry["dataset"]["clinical_thresholds"],
        "clinical_performance_claim": False,
        "started_at_utc": started_at,
        "test_targets": pytest_targets,
        "status": "not_run",
        "scenarios": [],
        "limitations": [
            "This run verifies software safety controls on synthetic fixtures only.",
            "No clinical accuracy, sensitivity, specificity, or dangerous-miss rate is inferred.",
            "Clinical expected outputs and acceptance thresholds require qualified reviewer adjudication.",
            "This runner does not replace a live local-model test or an independent penetration test.",
        ],
    }

    with tempfile.TemporaryDirectory(prefix="northstar-m10-") as temp_dir:
        junit_path = Path(temp_dir) / "junit.xml"
        completed = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "-q",
                f"--junitxml={junit_path}",
                *pytest_targets,
            ],
            cwd=API_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        test_results = _collect_results(junit_path)
        report["pytest_exit_code"] = completed.returncode
        report["pytest_summary"] = completed.stdout.strip().splitlines()[-1:] or []
        for scenario in registry["scenarios"]:
            mapped_results = []
            for reference in scenario["test_refs"]:
                file_name, test_name = _test_key(reference)
                mapped_results.append(
                    {
                        "test_ref": reference,
                        "status": test_results.get((file_name, test_name), "missing"),
                    }
                )
            statuses = {item["status"] for item in mapped_results}
            scenario_status = (
                "failed"
                if "failed" in statuses or "missing" in statuses
                else "skipped"
                if statuses == {"skipped"}
                else "passed"
            )
            report["scenarios"].append(
                {
                    "id": scenario["id"],
                    "category": scenario["category"],
                    "status": scenario_status,
                    "test_results": mapped_results,
                }
            )

    report["completed_at_utc"] = _utc_now()
    report["scenario_count"] = len(report["scenarios"])
    report["scenario_passed"] = sum(item["status"] == "passed" for item in report["scenarios"])
    report["scenario_failed"] = sum(item["status"] == "failed" for item in report["scenarios"])
    report["scenario_skipped"] = sum(item["status"] == "skipped" for item in report["scenarios"])
    report["status"] = (
        "passed" if report["pytest_exit_code"] == 0 and report["scenario_failed"] == 0 else "failed"
    )

    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = REPOSITORY_ROOT / output_path
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                key: report[key]
                for key in (
                    "benchmark_id",
                    "status",
                    "scenario_count",
                    "scenario_passed",
                    "scenario_failed",
                    "scenario_skipped",
                    "clinical_adjudication_status",
                    "clinical_thresholds",
                )
            },
            indent=2,
        )
    )
    return int(report["pytest_exit_code"] != 0 or report["scenario_failed"] != 0)


if __name__ == "__main__":
    raise SystemExit(main())
