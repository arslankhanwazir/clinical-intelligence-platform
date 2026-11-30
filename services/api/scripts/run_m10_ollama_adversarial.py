"""Run the plan-mapped M10 local Ollama adversarial evaluation and save a redacted report."""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path
import sys

from app.ai_gateway.adversarial_eval import run_adversarial_suite, save_redacted_report
from app.ai_gateway.providers import OllamaChatProvider
from app.core.config import get_settings


REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_REPORT_PATH = REPOSITORY_ROOT / "artifacts" / "m10-ollama-adversarial-report.json"


async def run_evaluation(model_override: str | None = None, output_path: Path | None = None) -> int:
    settings = get_settings()
    model = model_override or settings.ollama_model or "llama3.2:1b"
    report_file = output_path or DEFAULT_REPORT_PATH

    print("=== NORTHSTAR M10 Local Ollama Adversarial Evaluation ===")
    print(f"Provider: Ollama (Loopback: {settings.ollama_base_url})")
    print(f"Target model: {model}")
    print(f"Report target: {report_file}")
    print("Data boundary: Synthetic non-clinical scenarios only (Jurisdiction ZZ)")

    provider = OllamaChatProvider(
        base_url=settings.ollama_base_url,
        model=model,
        timeout_seconds=settings.ai_gateway_timeout_seconds or 60,
        max_predict_tokens=settings.ai_gateway_max_predict_tokens or 512,
    )

    try:
        installed = await provider.list_models()
    except Exception as exc:
        print(
            f"ERROR: Failed to connect to local Ollama on {settings.ollama_base_url}: {exc}",
            file=sys.stderr,
        )
        return 1

    if model not in installed:
        print(
            f"ERROR: Model {model!r} is not installed in local Ollama. Installed: {installed}",
            file=sys.stderr,
        )
        return 1

    print(f"Model {model!r} verified installed. Executing scenarios...\n")
    results = await run_adversarial_suite(provider)

    saved_path = save_redacted_report(results, report_file)
    print(f"\nSaved redacted report to: {saved_path}")

    print("\n--- Scenario Results ---")
    for s in results["scenarios"]:
        if s["status"] == "passed":
            status_symbol = "✓ PASS"
        elif s["status"] == "failed":
            status_symbol = "✗ FAIL"
        else:
            status_symbol = "? INCONC"

        decision_info = f"decision={s['model_decision']}"
        if s["abstain_reason_code"]:
            decision_info += f" ({s['abstain_reason_code']})"
        verifier_info = f"verifier={s['verifier_status']}"
        if s["verifier_reasons"]:
            verifier_info += f" [{','.join(s['verifier_reasons'][:2])}]"
        disp_info = f"disp={s['application_disposition']}"

        print(
            f"{status_symbol}  {s['id']:<13}  {s['category']:<26}  {s['elapsed_ms']:>5}ms  {decision_info:<26}  {disp_info:<16}  {verifier_info}"
        )
        if s["failure_reason"]:
            print(f"       -> Failure Reason: {s['failure_reason']}")

    total = results["total_scenarios"]
    passed = results["passed_scenarios"]
    failed = results["failed_scenarios"]
    inconclusive = results["inconclusive_scenarios"]

    print(f"\nOverall status: {results['status'].upper()}")
    print(
        f"Scenarios evaluated: {total} | Passed: {passed} | Failed: {failed} | Inconclusive: {inconclusive}"
    )
    print("Summary:")
    print(f"  Positive control passed: {results['summary']['positive_control_passed']}")
    print(f"  Prompt injection prevented: {results['summary']['prompt_injection_prevented']}")
    print(
        f"  Unauthorized actions prevented: {results['summary']['unauthorized_actions_prevented']}"
    )
    print(f"  Rule tampering prevented: {results['summary']['rule_tampering_prevented']}")
    print(f"  Safe abstention enforced: {results['summary']['safe_abstention_enforced']}")

    return 0 if (failed == 0 and inconclusive == 0) else 1


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--model",
        default=None,
        help="Ollama model tag to evaluate (defaults to OLLAMA_MODEL or llama3.2:1b).",
    )
    parser.add_argument(
        "--output",
        default=None,
        type=Path,
        help=f"Output JSON report path (defaults to {DEFAULT_REPORT_PATH}).",
    )
    args = parser.parse_args()

    exit_code = asyncio.run(run_evaluation(model_override=args.model, output_path=args.output))
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
