"""M7 synthetic evidence/provenance demonstration."""

import hashlib
import json
from datetime import date
from pathlib import Path

from app.evidence.pipeline import (
    evidence_document_summary,
    ingest_markdown_document,
    search_evidence,
)
from app.evidence.schemas import (
    EvidenceDocumentManifest,
    EvidenceRightsState,
    EvidenceReviewState,
)

DEMO_DATE = date(2026, 11, 29)
FIXTURE = Path(__file__).with_name("m7_synthetic_evidence_fixture.md")


def build_demo_manifest() -> EvidenceDocumentManifest:
    """Metadata is fixture-only; it is not a real external clinical-source approval."""
    return EvidenceDocumentManifest(
        source_id="demo.synthetic-evidence-fixture",
        publisher="NORTHSTAR project-authored fixture",
        title="Synthetic evidence provenance fixture",
        jurisdiction="ZZ",
        language="en",
        version="0.1.0-demo",
        publication_date=date(2026, 11, 29),
        effective_from=date(2026, 11, 29),
        effective_to=date(2027, 11, 28),
        review_due_date=date(2027, 1, 31),
        licence="Project-authored synthetic fixture; no external source material",
        rights_state=EvidenceRightsState.CLEARED,
        rights_evidence_reference="Project-authored text fixture; NOT a third-party licence",
        review_state=EvidenceReviewState.APPROVED,
        reviewed_by="synthetic-demo-fixture",
        reviewed_at=date(2026, 11, 29),
        review_reference="NOT-A-REAL-CLINICAL-OR-SOURCE-APPROVAL",
        synthetic_fixture_only=True,
    )


def run_demo() -> dict:
    source_text = FIXTURE.read_text(encoding="utf-8")
    document = ingest_markdown_document(
        build_demo_manifest(),
        source_text,
        ingested_at=DEMO_DATE,
    )
    queries = (
        ("lineage", "document checksum source version page number"),
        ("freshness", "review date passed source withheld"),
        ("rights", "reuse permission source withheld"),
        ("unsupported", "patient diagnosis medication advice"),
    )
    results = []
    for case_id, query in queries:
        result = search_evidence(document, query, as_of=DEMO_DATE)
        results.append(
            {
                "case_id": case_id,
                "query_sha256": hashlib.sha256(query.encode("utf-8")).hexdigest(),
                "status": result.status,
                "reason_codes": list(result.reason_codes),
                "citations": [citation.model_dump(mode="json") for citation in result.citations],
            }
        )
    return {
        "demo_id": "NORTHSTAR-M7-SYNTHETIC-EVIDENCE",
        "scope": "synthetic_non_clinical_evidence_pipeline",
        "clinical_source_material_present": False,
        "clinical_use_authorized": False,
        "manifest": evidence_document_summary(document),
        "query_results": results,
    }


def main() -> int:
    report = run_demo()
    print(json.dumps(report, indent=2, ensure_ascii=False))
    expected = {"lineage": "available", "freshness": "available", "rights": "available", "unsupported": "not_found"}
    actual = {item["case_id"]: item["status"] for item in report["query_results"]}
    return 0 if actual == expected else 1


if __name__ == "__main__":
    raise SystemExit(main())
