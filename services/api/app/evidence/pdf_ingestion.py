from datetime import date
from hashlib import sha256
from io import BytesIO

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.evidence.pipeline import _sha256_text, _split_bounded_text
from app.evidence.schemas import (
    EvidenceDocument,
    EvidenceDocumentManifest,
    EvidenceRightsState,
    EvidenceReviewState,
    EvidenceSection,
)


def ingest_pdf_document(
    manifest: EvidenceDocumentManifest,
    pdf_bytes: bytes,
    *,
    ingested_at: date,
    max_file_bytes: int = 25_000_000,
    max_pages: int = 1000,
    max_chunk_chars: int = 1200,
    allow_pending_review: bool = False,
) -> EvidenceDocument:
    """Extract embedded PDF text while retaining physical page numbers.

    This parser is intentionally text-only. It rejects encrypted PDFs and documents with any
    page that has no extractable text. It never performs OCR, guesses page numbers, or follows
    remote URLs. Callers must provide bytes obtained through an approved, permission-aware
    source workflow. This function does not itself verify a real licence or reviewer identity.
    """
    if manifest.rights_state != EvidenceRightsState.CLEARED:
        raise ValueError("PDF ingestion requires a rights-cleared source manifest")
    if manifest.review_state != EvidenceReviewState.APPROVED and not (
        allow_pending_review
        and manifest.review_state
        in {
            EvidenceReviewState.DRAFT,
            EvidenceReviewState.IN_REVIEW,
        }
    ):
        raise ValueError("PDF ingestion requires an approved source or an explicitly staged review")

    if not pdf_bytes:
        raise ValueError("PDF content is empty")
    if max_file_bytes < 1024 or len(pdf_bytes) > max_file_bytes:
        raise ValueError("PDF exceeds the configured file-size limit")
    if not pdf_bytes.startswith(b"%PDF-"):
        raise ValueError("input is not a PDF file")
    if max_pages < 1 or max_pages > 10000:
        raise ValueError("max_pages must be between 1 and 10000")
    if max_chunk_chars < 100 or max_chunk_chars > 20000:
        raise ValueError("max_chunk_chars must be between 100 and 20000")

    try:
        reader = PdfReader(BytesIO(pdf_bytes), strict=True)
    except (PdfReadError, ValueError, OSError) as exc:
        raise ValueError("PDF structure could not be parsed") from exc
    except Exception as exc:
        raise ValueError("PDF structure could not be parsed") from exc

    if reader.is_encrypted:
        raise ValueError("encrypted PDFs are not supported by the text-ingestion path")

    page_count = len(reader.pages)
    if page_count < 1:
        raise ValueError("PDF contains no pages")
    if page_count > max_pages:
        raise ValueError("PDF exceeds the configured page-count limit")

    sections: list[EvidenceSection] = []
    empty_pages: list[int] = []
    for page_number, page in enumerate(reader.pages, start=1):
        try:
            page_text = page.extract_text()
        except Exception as exc:
            raise ValueError(f"PDF text extraction failed on physical page {page_number}") from exc

        page_text = (page_text or "").strip()
        if not page_text:
            empty_pages.append(page_number)
            continue

        pieces = _split_bounded_text(page_text, max_chunk_chars)
        if not pieces:
            empty_pages.append(page_number)
            continue

        locator = f"p{page_number}#pdf-page"
        for chunk_index, piece in enumerate(pieces, start=1):
            sections.append(
                EvidenceSection(
                    page_number=page_number,
                    section_title=f"PDF page {page_number}",
                    section_locator=locator,
                    chunk_index=chunk_index,
                    text=piece,
                    chunk_sha256=_sha256_text(piece),
                )
            )

    if empty_pages:
        page_list = ", ".join(str(page) for page in empty_pages[:20])
        if len(empty_pages) > 20:
            page_list += ", ..."
        raise ValueError(
            "PDF contains pages without extractable text "
            f"({page_list}); OCR was not performed and no partial document was ingested"
        )

    return EvidenceDocument(
        manifest=manifest,
        document_sha256=sha256(pdf_bytes).hexdigest(),
        ingested_at=ingested_at,
        sections=tuple(sections),
    )
