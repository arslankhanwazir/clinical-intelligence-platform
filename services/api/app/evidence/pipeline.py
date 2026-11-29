import hashlib
import re
from datetime import date
from typing import Any

from app.evidence.schemas import (
    EvidenceCitation,
    EvidenceDocument,
    EvidenceDocumentManifest,
    EvidenceRightsState,
    EvidenceReviewState,
    EvidenceSearchResult,
    EvidenceSection,
)

_PAGE_MARKER = re.compile(r"^\s*<!--\s*page:\s*(\d+)\s*-->\s*$", re.IGNORECASE)
_HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.+?)\s*$")
_TOKEN = re.compile(r"[a-z0-9]+")


def _sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _slugify(value: str) -> str:
    parts = _TOKEN.findall(value.casefold())
    return "-".join(parts) or "section"


def _split_bounded_text(text: str, max_chars: int) -> list[str]:
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        remaining = paragraph
        while len(remaining) > max_chars:
            split_at = remaining.rfind(" ", 0, max_chars + 1)
            if split_at <= 0:
                split_at = max_chars
            piece = remaining[:split_at].strip()
            if piece:
                if current:
                    chunks.append(current)
                    current = ""
                chunks.append(piece)
            remaining = remaining[split_at:].strip()
        if not remaining:
            continue
        candidate = f"{current}\n\n{remaining}".strip() if current else remaining
        if len(candidate) <= max_chars:
            current = candidate
        else:
            if current:
                chunks.append(current)
            current = remaining
    if current:
        chunks.append(current)
    return chunks


def ingest_markdown_document(
    manifest: EvidenceDocumentManifest,
    source_text: str,
    *,
    ingested_at: date,
    max_chunk_chars: int = 1200,
) -> EvidenceDocument:
    """Parse a page-marked Markdown source without inventing page numbers.

    The input is the exact UTF-8 document body used for the document checksum. Page boundaries
    must be explicit via <!-- page: N --> markers. Each heading becomes a section; long sections
    are split deterministically while retaining the same page/section locator.
    """
    if not source_text.strip():
        raise ValueError("source document cannot be empty")
    if max_chunk_chars < 100 or max_chunk_chars > 20000:
        raise ValueError("max_chunk_chars must be between 100 and 20000")

    current_page: int | None = None
    current_title: str | None = None
    current_lines: list[str] = []
    raw_sections: list[tuple[int, str, str]] = []

    def flush_section() -> None:
        nonlocal current_title, current_lines
        body = "\n".join(current_lines).strip()
        if current_title is not None and body:
            if current_page is None:
                raise ValueError("every evidence section must have an explicit page marker")
            raw_sections.append((current_page, current_title, body))
        current_title = None
        current_lines = []

    for line in source_text.splitlines():
        page_match = _PAGE_MARKER.match(line)
        if page_match:
            flush_section()
            current_page = int(page_match.group(1))
            if current_page < 1:
                raise ValueError("page markers must be positive integers")
            continue

        heading_match = _HEADING.match(line)
        if heading_match:
            flush_section()
            if current_page is None:
                raise ValueError("page marker must appear before the first section heading")
            current_title = heading_match.group(2).strip()
            continue

        if current_title is None:
            if line.strip():
                raise ValueError("document content before the first page heading is unsupported")
            continue
        current_lines.append(line)

    flush_section()
    if not raw_sections:
        raise ValueError("source document contains no page-marked sections")

    sections: list[EvidenceSection] = []
    for page_number, title, body in raw_sections:
        locator = f"p{page_number}#{_slugify(title)}"
        pieces = _split_bounded_text(body, max_chunk_chars)
        for chunk_index, piece in enumerate(pieces, start=1):
            sections.append(
                EvidenceSection(
                    page_number=page_number,
                    section_title=title,
                    section_locator=locator,
                    chunk_index=chunk_index,
                    text=piece,
                    chunk_sha256=_sha256_text(piece),
                )
            )

    return EvidenceDocument(
        manifest=manifest,
        document_sha256=_sha256_text(source_text),
        ingested_at=ingested_at,
        sections=tuple(sections),
    )


def _availability_reasons(manifest: EvidenceDocumentManifest, as_of: date) -> tuple[str, ...]:
    reasons: list[str] = []
    if manifest.review_state != EvidenceReviewState.APPROVED:
        reasons.append("source_not_approved")
    if manifest.rights_state != EvidenceRightsState.CLEARED:
        reasons.append("source_rights_not_cleared")
    if manifest.effective_from is not None and as_of < manifest.effective_from:
        reasons.append("source_not_yet_effective")
    if manifest.effective_to is not None and as_of > manifest.effective_to:
        reasons.append("source_expired")
    if as_of > manifest.review_due_date:
        reasons.append("source_review_overdue")
    if manifest.review_state in {EvidenceReviewState.EXPIRED, EvidenceReviewState.WITHDRAWN}:
        reasons.append(f"source_{manifest.review_state.value}")
    return tuple(dict.fromkeys(reasons))


def search_evidence(
    document: EvidenceDocument,
    query: str,
    *,
    as_of: date,
    limit: int = 5,
) -> EvidenceSearchResult:
    """Deterministic all-terms lexical retrieval with approval/rights/freshness gates."""
    if limit < 1 or limit > 20:
        raise ValueError("limit must be between 1 and 20")

    manifest = document.manifest
    blockers = _availability_reasons(manifest, as_of)
    if blockers:
        return EvidenceSearchResult(
            status="blocked",
            reason_codes=blockers,
            source_id=manifest.source_id,
            version=manifest.version,
            document_sha256=document.document_sha256,
        )

    query_terms = tuple(sorted(set(_TOKEN.findall(query.casefold()))))
    if not query_terms:
        return EvidenceSearchResult(
            status="not_found",
            reason_codes=("query_has_no_searchable_terms",),
            source_id=manifest.source_id,
            version=manifest.version,
            document_sha256=document.document_sha256,
        )

    ranked: list[tuple[int, int, str, int, EvidenceCitation]] = []
    for section in document.sections:
        text_terms = set(_TOKEN.findall(section.text.casefold()))
        matches = tuple(term for term in query_terms if term in text_terms)
        if len(matches) != len(query_terms):
            continue
        citation = EvidenceCitation(
            source_id=manifest.source_id,
            title=manifest.title,
            version=manifest.version,
            jurisdiction=manifest.jurisdiction,
            document_sha256=document.document_sha256,
            page_number=section.page_number,
            section_title=section.section_title,
            section_locator=section.section_locator,
            chunk_index=section.chunk_index,
            chunk_sha256=section.chunk_sha256,
            snippet=section.text,
            matched_terms=matches,
        )
        ranked.append(
            (
                -len(matches),
                section.page_number,
                section.section_locator,
                section.chunk_index,
                citation,
            )
        )

    ranked.sort(key=lambda item: item[:4])
    citations = tuple(item[4] for item in ranked[:limit])
    if not citations:
        return EvidenceSearchResult(
            status="not_found",
            reason_codes=("no_supported_evidence_match",),
            source_id=manifest.source_id,
            version=manifest.version,
            document_sha256=document.document_sha256,
        )

    return EvidenceSearchResult(
        status="available",
        source_id=manifest.source_id,
        version=manifest.version,
        document_sha256=document.document_sha256,
        citations=citations,
    )


def evidence_document_summary(document: EvidenceDocument) -> dict[str, Any]:
    """Return non-content inventory metadata for an evidence ingestion record."""
    return {
        "source_id": document.manifest.source_id,
        "version": document.manifest.version,
        "title": document.manifest.title,
        "jurisdiction": document.manifest.jurisdiction,
        "language": document.manifest.language,
        "review_state": document.manifest.review_state.value,
        "rights_state": document.manifest.rights_state.value,
        "document_sha256": document.document_sha256,
        "section_count": len(document.sections),
        "page_numbers": sorted({section.page_number for section in document.sections}),
        "section_locators": sorted({section.section_locator for section in document.sections}),
    }
