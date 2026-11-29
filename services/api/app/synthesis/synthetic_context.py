from datetime import date
from pathlib import Path

from app.clinical_rules.evaluator import evaluate_rule_conditions
from app.evidence.pipeline import ingest_markdown_document, search_evidence
from app.synthesis.context import build_synthetic_context, evidence_context_from_m7
from app.synthesis.schemas import SynthesisFact, SynthesisRuleResult
from app.evidence.schemas import EvidenceDocumentManifest, EvidenceReviewState, EvidenceRightsState
from demo.m6_synthetic_demo import build_synthetic_pack, load_cases
from demo.m7_synthetic_evidence_demo import build_demo_manifest

_FIXTURE = Path(__file__).resolve().parents[2] / "demo" / "m7_synthetic_evidence_fixture.md"


def build_m8_synthetic_context(case_id: str, *, as_of: date | None = None):
    """Build a fixed, non-clinical context from the existing M6/M7 fixtures only."""
    if case_id != "M8-SYN-001":
        raise ValueError("Only the fixed M8 synthetic case is available")
    evaluation_date = as_of or date.today()
    case = next(
        (item for item in load_cases() if item["case_id"] == "M6-SYN-001"),
        None,
    )
    if case is None:
        raise ValueError("The approved M6 synthetic case fixture is missing")

    pack = build_synthetic_pack()
    raw_context = case["context"]
    rule_ids = ("synthetic.category-route", "synthetic.unit-route")
    rule_results = [
        evaluate_rule_conditions(
            pack,
            rule_id,
            raw_context,
            as_of=evaluation_date,
        )
        for rule_id in rule_ids
    ]
    typed_rules = tuple(
        SynthesisRuleResult(
            pack_id=result.pack_id,
            pack_version=result.pack_version,
            pack_sha256=result.pack_sha256,
            rule_id=result.rule_id,
            status=result.status,
            reason_codes=result.reason_codes,
            evaluated_on=result.evaluated_on,
            clinical_rule_logic_executed=False,
            clinical_recommendation_generated=False,
        )
        for result in rule_results
    )

    values = raw_context["values"]
    facts = (
        SynthesisFact(
            fact_id="FACT-SYN-CATEGORY",
            label="Synthetic category",
            value=values["context"]["category"],
        ),
        SynthesisFact(
            fact_id="FACT-SYN-EXCLUSION",
            label="Synthetic exclusion switch",
            value=values["context"]["excluded"],
        ),
        SynthesisFact(
            fact_id="FACT-SYN-MEASUREMENT",
            label="Synthetic measurement",
            value=values["measurement"]["value"],
            unit=values["measurement"]["unit"],
        ),
    )

    manifest = build_demo_manifest()
    source_text = _FIXTURE.read_text(encoding="utf-8")
    document = ingest_markdown_document(
        manifest,
        source_text,
        ingested_at=evaluation_date,
    )
    search_result = search_evidence(
        document,
        "source version page number checksum",
        as_of=evaluation_date,
    )
    evidence = evidence_context_from_m7(
        search_result,
        manifest,
        as_of=evaluation_date,
    )
    return build_synthetic_context(
        case_id=case_id,
        as_of=evaluation_date,
        facts=facts,
        evidence=evidence,
        rule_results=typed_rules,
    )
