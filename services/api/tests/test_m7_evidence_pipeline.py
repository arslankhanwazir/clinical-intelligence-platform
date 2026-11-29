from datetime import date

import pytest
from pydantic import ValidationError

from app.evidence.pipeline import ingest_markdown_document, search_evidence
from app.evidence.schemas import (
    EvidenceDocumentManifest,
    EvidenceRightsState,
    EvidenceReviewState,
)
from demo.m7_synthetic_evidence_demo import run_demo

DEMO_DATE = date(2026, 11, 29)


def _source_manifest(**overrides):
    values = {
        "source_id": "demo.test-source",
        "publisher": "Project-authored synthetic fixture",
        "title": "Synthetic evidence test source",
        "jurisdiction": "ZZ",
        "language": "en",
        "version": "1.0",
        "publication_date": date(2026, 1, 1),
        "effective_from": date(2026, 1, 1),
        "effective_to": date(2027, 1, 1),
        "review_due_date": date(2027, 1, 1),
        "licence": "Project-authored test fixture",
        "rights_state": EvidenceRightsState.CLEARED,
        "rights_evidence_reference": "test-only-not-a-third-party-licence",
        "review_state": EvidenceReviewState.APPROVED,
        "reviewed_by": "synthetic-fixture",
        "reviewed_at": date(2026, 1, 1),
        "review_reference": "NOT-A-REAL-APPROVAL",
        "synthetic_fixture_only": True,
    }
    values.update(overrides)
    return EvidenceDocumentManifest(**values)


def _content():
    return """<!-- page: 1 -->
# Overview
This is a deterministic synthetic source for software tests.

## Provenance
Every section stores a document hash, section locator and page number.

<!-- page: 2 -->
# Freshness
Review dates determine whether a source can be retrieved.
"""


def test_ingestion_preserves_exact_page_section_and_document_hash():
    document = ingest_markdown_document(
        _source_manifest(),
        _content(),
        ingested_at=DEMO_DATE,
    )

    assert document.document_sha256
    assert len(document.document_sha256) == 64
    assert {item.page_number for item in document.sections} == {1, 2}
    assert {item.section_locator for item in document.sections} == {
        "p1#overview",
        "p1#provenance",
        "p2#freshness",
    }
    assert all(len(item.chunk_sha256) == 64 for item in document.sections)


def test_ingestion_rejects_content_without_explicit_page_reference():
    with pytest.raises(ValueError, match="page marker"):
        ingest_markdown_document(
            _source_manifest(),
            "# Heading\nA section with no page reference.",
            ingested_at=DEMO_DATE,
        )


def test_unapproved_source_is_blocked_from_retrieval():
    document = ingest_markdown_document(
        _source_manifest(review_state=EvidenceReviewState.DRAFT),
        _content(),
        ingested_at=DEMO_DATE,
    )

    result = search_evidence(document, "document hash", as_of=DEMO_DATE)
    assert result.status == "blocked"
    assert "source_not_approved" in result.reason_codes
    assert result.citations == ()


def test_uncleared_source_rights_block_retrieval():
    document = ingest_markdown_document(
        _source_manifest(rights_state=EvidenceRightsState.PERMISSION_REQUIRED),
        _content(),
        ingested_at=DEMO_DATE,
    )

    result = search_evidence(document, "document hash", as_of=DEMO_DATE)
    assert result.status == "blocked"
    assert "source_rights_not_cleared" in result.reason_codes


def test_expired_or_overdue_source_is_blocked():
    document = ingest_markdown_document(
        _source_manifest(
            effective_to=date(2026, 11, 1),
            review_due_date=date(2026, 11, 1),
        ),
        _content(),
        ingested_at=DEMO_DATE,
    )

    result = search_evidence(document, "document hash", as_of=DEMO_DATE)
    assert result.status == "blocked"
    assert "source_expired" in result.reason_codes
    assert "source_review_overdue" in result.reason_codes


def test_unsupported_query_returns_no_citation():
    document = ingest_markdown_document(
        _source_manifest(),
        _content(),
        ingested_at=DEMO_DATE,
    )

    result = search_evidence(document, "medication dosage diagnosis", as_of=DEMO_DATE)
    assert result.status == "not_found"
    assert result.reason_codes == ("no_supported_evidence_match",)
    assert result.citations == ()


def test_retrieval_returns_exact_source_version_page_section_and_hash():
    document = ingest_markdown_document(
        _source_manifest(),
        _content(),
        ingested_at=DEMO_DATE,
    )

    result = search_evidence(document, "document hash", as_of=DEMO_DATE)

    assert result.status == "available"
    assert len(result.citations) == 1
    citation = result.citations[0]
    assert citation.source_id == "demo.test-source"
    assert citation.version == "1.0"
    assert citation.page_number == 1
    assert citation.section_locator == "p1#provenance"
    assert citation.document_sha256 == document.document_sha256
    assert citation.chunk_sha256 == document.sections[1].chunk_sha256


def test_retrieval_respects_source_effective_start_date():
    document = ingest_markdown_document(
        _source_manifest(effective_from=date(2026, 12, 1)),
        _content(),
        ingested_at=DEMO_DATE,
    )
    result = search_evidence(document, "document hash", as_of=DEMO_DATE)

    assert result.status == "blocked"
    assert "source_not_yet_effective" in result.reason_codes


def test_manifest_requires_rights_and_review_evidence_for_approved_fixture():
    with pytest.raises(ValidationError, match="cleared rights require"):
        _source_manifest(rights_evidence_reference=None)
    with pytest.raises(ValidationError, match="reviewer identity"):
        _source_manifest(review_reference=None)


def test_m7_synthetic_demo_runs_expected_queries_without_clinical_material():
    report = run_demo()

    assert report["clinical_source_material_present"] is False
    assert report["clinical_use_authorized"] is False
    assert report["manifest"]["section_count"] == 6
    statuses = {item["case_id"]: item["status"] for item in report["query_results"]}
    assert statuses == {
        "lineage": "available",
        "freshness": "available",
        "rights": "available",
        "unsupported": "not_found",
    }
