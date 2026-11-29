# NORTHSTAR M7 synthetic evidence demonstration

This is a synthetic-only evidence ingestion and retrieval demonstration. It contains no clinical guideline or patient content.

## Run

From the API directory:

```cmd
python -m demo.m7_synthetic_evidence_demo
```

## Pipeline demonstrated

1. Read an original project-authored Markdown fixture with explicit page markers.
2. Compute the exact source-document SHA-256.
3. Parse headings into section locators and bounded chunks without inventing page numbers.
4. Compute a checksum for every chunk.
5. Apply source review, rights, effective-date and freshness gates before retrieval.
6. Search deterministically using all query terms and return exact source/version/page/section/checksum citations.
7. Return `not_found` when the fixture contains no supporting section.

The manifest's cleared-rights and approved-review fields are explicitly marked synthetic fixture metadata. They do not establish any third-party licence, clinician approval or legal permission.

## Deliberate limits

This first slice is a pure, deterministic pipeline, not the final M7 database/API implementation. It does not ingest PDF binaries, extract OCR, persist a shared source registry, perform PostgreSQL full-text search, or use embeddings. PostgreSQL full-text search remains the preferred first production retrieval option; pgvector is deferred until retrieval evaluation justifies it. Real source ingestion remains blocked until the exact source/version and commercial permissions are approved.

 
## Registry metadata API (current branch)

The application now has a persistent tenant-scoped source-version registry:
- `POST /api/v1/evidence/sources` creates a **draft + rights unreviewed** metadata row.
- `GET /api/v1/evidence/sources` lists source versions for the current tenant.
- Both routes require a tenant-level `clinical_safety_reviewer` or `tenant_admin` membership and the existing privileged MFA assurance.
- Source versions and extracted sections have immutable DB triggers and PostgreSQL forced RLS.
- The request schema forbids content, document hashes, rights state and review/approval fields. Those cannot be self-asserted by the caller.

The current registry is metadata-only. It does not fetch a URL, accept PDF uploads, store original document bytes, or create sections from third-party content. The pure synthetic pipeline above remains the only content ingestion/retrieval demonstration until an approved, rights-cleared source and trusted evidence workflow exist.

Latest verification (29 Nov 2026): SQLite 129 passed/13 skipped; PostgreSQL 142 passed; formatting/lint, Mypy, pip-audit and Gitleaks passed. Code head: `3e9322db6e31e64b3897ca5326e42a22a11971d3`.


## PDF text extraction

`app.evidence.pdf_ingestion.ingest_pdf_document` now provides a pure page-aware text parser for caller-supplied PDF bytes. It requires an already approved/rights-cleared manifest at the parser boundary, retains physical one-based page numbers, hashes the original PDF and each chunk, and enforces file/page/chunk bounds. It rejects encrypted, malformed and image-only/blank-page documents without OCR or partial results.

This is not an upload endpoint or original-file store. The authenticated registry API still creates draft/unreviewed metadata only; it cannot grant approval or rights clearance. No real third-party document has been processed.

Latest verified code head: `f76f0ab3a1ba11a183a17a89618bde69ef14f628`. API CI `46298877649` passed (SQLite 136 passed/13 skipped; PostgreSQL 149 passed; quality checks passed). Gitleaks `46298877651` passed.
