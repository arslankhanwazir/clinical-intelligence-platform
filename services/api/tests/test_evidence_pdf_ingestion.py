from datetime import date

import pytest

from app.evidence.pdf_ingestion import ingest_pdf_document
from app.evidence.schemas import (
    EvidenceDocumentManifest,
    EvidenceRightsState,
    EvidenceReviewState,
)


def _approved_manifest(**overrides):
    values = {
        "source_id": "synthetic.pdf-fixture",
        "publisher": "NORTHSTAR project-authored test",
        "title": "Synthetic PDF text fixture",
        "jurisdiction": "ZZ",
        "language": "en",
        "version": "1.0",
        "publication_date": date(2026, 11, 29),
        "effective_from": date(2026, 11, 29),
        "effective_to": date(2027, 11, 28),
        "review_due_date": date(2027, 1, 31),
        "licence": "Original synthetic fixture",
        "rights_state": EvidenceRightsState.CLEARED,
        "rights_evidence_reference": "TEST-FIXTURE-NOT-A-REAL-LICENCE",
        "review_state": EvidenceReviewState.APPROVED,
        "reviewed_by": "synthetic-test-fixture",
        "reviewed_at": date(2026, 11, 29),
        "review_reference": "NOT-A-REAL-CLINICAL-APPROVAL",
        "synthetic_fixture_only": True,
    }
    values.update(overrides)
    return EvidenceDocumentManifest(**values)


def _make_pdf(pages: list[str]) -> bytes:
    """Build a tiny valid PDF containing extractable Helvetica text, without extra test packages."""
    objects: list[bytes] = []
    kids = " ".join(f"{3 + (2 * index)} 0 R" for index in range(len(pages)))
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode())
    font_object_id = 3 + (2 * len(pages))

    for index, page_text in enumerate(pages):
        page_object_id = 3 + (2 * index)
        stream_object_id = page_object_id + 1
        objects.append(
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 300] "
                f"/Resources << /Font << /F1 {font_object_id} 0 R >> >> "
                f"/Contents {stream_object_id} 0 R >>"
            ).encode()
        )
        escaped = page_text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        stream = f"BT /F1 12 Tf 20 220 Td ({escaped}) Tj ET".encode("ascii")
        objects.append(
            b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream"
        )

    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    payload = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for object_id, body in enumerate(objects, start=1):
        offsets.append(len(payload))
        payload.extend(f"{object_id} 0 obj\n".encode())
        payload.extend(body)
        payload.extend(b"\nendobj\n")

    xref_offset = len(payload)
    payload.extend(f"xref\n0 {len(offsets)}\n".encode())
    payload.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        payload.extend(f"{offset:010d} 00000 n \n".encode())
    payload.extend(
        (
            f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n"
        ).encode()
    )
    return bytes(payload)


def test_pdf_ingestion_preserves_physical_pages_and_hashes():
    pdf_bytes = _make_pdf(
        [
            "NORTHSTAR synthetic evidence first physical page",
            "NORTHSTAR synthetic evidence second physical page",
        ]
    )
    document = ingest_pdf_document(
        _approved_manifest(),
        pdf_bytes,
        ingested_at=date(2026, 11, 29),
    )

    assert document.document_sha256
    assert len(document.document_sha256) == 64
    assert {section.page_number for section in document.sections} == {1, 2}
    assert document.sections[0].text.startswith("NORTHSTAR synthetic evidence first")
    assert document.sections[1].text.startswith("NORTHSTAR synthetic evidence second")
    assert all(len(section.chunk_sha256) == 64 for section in document.sections)


def test_pdf_ingestion_rejects_unapproved_or_uncleared_manifest():
    pdf_bytes = _make_pdf(["Synthetic document content"])

    with pytest.raises(ValueError, match="rights-cleared"):
        ingest_pdf_document(
            _approved_manifest(rights_state=EvidenceRightsState.PERMISSION_REQUIRED),
            pdf_bytes,
            ingested_at=date(2026, 11, 29),
        )

    with pytest.raises(ValueError, match="approved source"):
        ingest_pdf_document(
            _approved_manifest(review_state=EvidenceReviewState.DRAFT),
            pdf_bytes,
            ingested_at=date(2026, 11, 29),
        )


def test_pdf_ingestion_rejects_image_only_or_blank_pages_without_partial_results():
    pdf_bytes = _make_pdf(
        [
            "Synthetic page with extractable text",
            "",
        ]
    )
    with pytest.raises(ValueError, match="without extractable text"):
        ingest_pdf_document(
            _approved_manifest(),
            pdf_bytes,
            ingested_at=date(2026, 11, 29),
        )


@pytest.mark.parametrize(
    ("pdf_bytes", "error"),
    [
        (b"", "empty"),
        (b"not-a-pdf", "not a PDF"),
        (b"%PDF-1.4 malformed", "could not be parsed"),
    ],
)
def test_pdf_ingestion_rejects_empty_non_pdf_and_malformed_inputs(pdf_bytes, error):
    with pytest.raises(ValueError, match=error):
        ingest_pdf_document(
            _approved_manifest(),
            pdf_bytes,
            ingested_at=date(2026, 11, 29),
        )


def test_pdf_ingestion_enforces_file_page_and_chunk_limits():
    pdf_bytes = _make_pdf(["Synthetic first page " * 100, "Synthetic second page"])
    with pytest.raises(ValueError, match="file-size"):
        ingest_pdf_document(
            _approved_manifest(),
            pdf_bytes,
            ingested_at=date(2026, 11, 29),
            max_file_bytes=1024,
        )

    with pytest.raises(ValueError, match="page-count"):
        ingest_pdf_document(
            _approved_manifest(),
            pdf_bytes,
            ingested_at=date(2026, 11, 29),
            max_pages=1,
        )

    with pytest.raises(ValueError, match="max_chunk_chars"):
        ingest_pdf_document(
            _approved_manifest(),
            pdf_bytes,
            ingested_at=date(2026, 11, 29),
            max_chunk_chars=50,
        )
