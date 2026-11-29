import hashlib
from datetime import date
from collections.abc import Sequence

from app.evidence.schemas import EvidenceDocumentManifest, EvidenceSearchResult
from app.synthesis.schemas import (
    SynthesisContext,
    SynthesisEvidence,
    SynthesisFact,
    SynthesisRuleResult,
)


def _evidence_ref_id(
    *,
    source_id: str,
    version: str,
    page_number: int,
    section_locator: str,
    chunk_sha256: str,
) -> str:
    identity = "|".join(
        (source_id, version, str(page_number), section_locator, chunk_sha256)
    )
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()


def evidence_context_from_m7(
    search_result: EvidenceSearchResult,
    manifest: EvidenceDocumentManifest,
    *,
    as_of: date,
) -> tuple[SynthesisEvidence, ...]:
    """Convert only an M7 available search result plus its exact manifest into M8 context."""
    if (
        search_result.status != "available"
        or not search_result.citations
        or manifest.rights_state.value != "cleared"
        or manifest.review_state.value != "approved"
        or (manifest.effective_from is not None and as_of < manifest.effective_from)
        or (manifest.effective_to is not None and as_of > manifest.effective_to)
        or as_of > manifest.review_due_date
    ):
        return ()
    if search_result.source_id != manifest.source_id or search_result.version != manifest.version:
        raise ValueError("M7 citation result does not match the supplied source manifest")
    if search_result.document_sha256 != search_result.citations[0].document_sha256:
        raise ValueError("M7 document checksum does not match its citation")

    items: list[SynthesisEvidence] = []
    for citation in search_result.citations:
        if citation.document_sha256 != search_result.document_sha256:
            raise ValueError("M7 result contains a citation from another document version")
        calculated_chunk_hash = hashlib.sha256(citation.snippet.encode("utf-8")).hexdigest()
        if calculated_chunk_hash != citation.chunk_sha256:
            raise ValueError("M7 citation text does not match its chunk checksum")
        if citation.source_id != manifest.source_id or citation.version != manifest.version:
            raise ValueError("M7 result contains a citation from another source version")
        items.append(
            SynthesisEvidence(
                evidence_ref_id=_evidence_ref_id(
                    source_id=citation.source_id,
                    version=citation.version,
                    page_number=citation.page_number,
                    section_locator=citation.section_locator,
                    chunk_sha256=citation.chunk_sha256,
                ),
                source_id=citation.source_id,
                title=citation.title,
                publisher=manifest.publisher,
                version=citation.version,
                jurisdiction=citation.jurisdiction,
                licence=manifest.licence,
                document_sha256=citation.document_sha256,
                page_number=citation.page_number,
                section_title=citation.section_title,
                section_locator=citation.section_locator,
                chunk_index=citation.chunk_index,
                chunk_sha256=citation.chunk_sha256,
                snippet=citation.snippet,
                rights_state=manifest.rights_state.value,
                review_state=manifest.review_state.value,
                effective_from=manifest.effective_from,
                effective_to=manifest.effective_to,
                review_due_date=manifest.review_due_date,
            )
        )
    if any(as_of > item.review_due_date for item in items):
        raise ValueError("M7 result contains overdue evidence")
    return tuple(items)


def build_synthetic_context(
    *,
    case_id: str,
    as_of: date,
    facts: Sequence[SynthesisFact],
    evidence: tuple[SynthesisEvidence, ...],
    rule_results: Sequence[SynthesisRuleResult],
    missing_information_codes: tuple[str, ...] = (),
    conflict_codes: tuple[str, ...] = (),
) -> SynthesisContext:
    """Central constructor for a synthetic-only M8 context."""
    return SynthesisContext(
        case_id=case_id,
        data_classification="synthetic",
        jurisdiction="ZZ",
        as_of=as_of,
        facts=tuple(facts),
        evidence=evidence,
        rule_results=tuple(rule_results),
        missing_information_codes=missing_information_codes,
        conflict_codes=conflict_codes,
    )
