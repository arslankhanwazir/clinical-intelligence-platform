# NORTHSTAR M7 — evidence library and provenance

**Status:** Synthetic engineering implementation complete in open PR #17. This branch is not merged to `main`. It is not approved for clinical use.

## What M7 provides

- Tenant-scoped, immutable source-version records with publisher, title, jurisdiction, language, version, publication date, effective dates, review-due date, licence description and source locator.
- Separate rights-review and clinical-review steps with tenant membership, privileged MFA, independent actors and append-only SHA-256-linked workflow events.
- Bounded PDF upload, text-only extraction with physical one-based PDF page numbers, section/chunk records and hashes for the original document and each chunk.
- Tenant-confined local storage of the original PDF; download verifies the stored-byte SHA-256.
- PostgreSQL full-text search using a GIN index; deterministic all-term SQLite search for local development and tests. No pgvector is added without measured retrieval evidence.
- Search results cite the exact source ID, version, jurisdiction, publisher/licence metadata, page, section locator, chunk index, original document hash and chunk hash.
- Search returns only the latest approved and rights-cleared source state, with matching jurisdiction, active effective dates and a current review date. Withdrawn and superseded versions are excluded. Unsupported searches return `not_found` with no citations.
- A clinician can open an original PDF only after the source is approved and rights-cleared. Evidence managers can open staged files while reviewing them.

## API routes

- `POST /api/v1/evidence/sources` — create metadata-only draft (rights unreviewed).
- `GET /api/v1/evidence/sources` — list current tenant's versions and state.
- `POST /api/v1/evidence/sources/{id}/rights-review` — record a separate rights decision.
- `POST /api/v1/evidence/sources/{id}/document` — upload the original PDF after a rights decision.
- `GET /api/v1/evidence/sources/{id}/document` — verify and download the original, subject to role and approval state.
- `POST /api/v1/evidence/sources/{id}/submit-review` — submit the staged source for independent clinical review.
- `POST /api/v1/evidence/sources/{id}/review` — record an independent clinical review decision.
- `POST /api/v1/evidence/sources/{id}/withdraw` and `/supersede` — append lifecycle changes.
- `GET /api/v1/evidence/sources/{id}/history` — inspect the hash-linked source history.
- `GET /api/v1/evidence/search?q=...&jurisdiction=...` — search approved evidence and return exact citations.

All routes require authenticated identities, active tenant membership and the existing privileged-role MFA policy. Search/read access is role-checked. A clinician cannot read an unapproved original.

## Run the synthetic demonstration

From `services/api`:

```cmd
python -m demo.m7_synthetic_evidence_demo
```

The fixture is project-authored synthetic text. It demonstrates explicit page markers, deterministic section/chunk creation, source and chunk checksums, freshness/rights/review gates, exact citations and safe `not_found` behavior. It is not a clinical guideline.

## Safety and deployment limits

- No real clinical guideline, third-party content, PHI, patient record or clinic source has been ingested.
- Rights and reviewer workflows store evidence-reference text and SHA-256 references. The software does not authenticate a licence document, verify a rights-holder's authority, check PM&DC registration, verify a clinician's signature or establish institutional/regulatory approval. Those checks must happen independently.
- PDF ingestion is text-only. Encrypted, malformed, blank and image-only/scanned pages are rejected; OCR is not used.
- Local filesystem storage is for the demonstrator, not production. Malware scanning, production object storage, retention/deletion controls, backup/restore, operational monitoring and deployment hardening remain later work (M11).
- M7 is an evidence-management capability. It does not create clinical rules, diagnoses, treatment or recommendations, and does not authorize patient-care use.
