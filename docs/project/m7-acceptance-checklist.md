# M7 acceptance checklist — evidence library and provenance

**Blueprint source:** PDF 01 M7 (Weeks 8–10), PDF 02 Evidence Service contract, PDF 03 Evidence Library and Evidence Ledger views.
**Current status:** M7 synthetic engineering is complete in open PR #17; final CI is green. The PR is not merged. M7 does not authorize clinical use.
**Data boundary:** Original project-authored synthetic fixtures only; no PHI, real patient data, third-party guideline text or real clinic source is stored.

## Approved M7 requirements

M7 builds a versioned evidence registry, ingestion, document checksums, publisher/jurisdiction/language/version/effective dates/licence metadata, page/section references, retrieval and source freshness. Every result must point to its exact source version and source location. Unapproved, rights-uncleared, wrong-jurisdiction, expired, withdrawn, superseded or overdue sources must not be returned as current. PostgreSQL full-text search is the first retrieval method; pgvector is not added without measured evidence that it is needed.

## Implemented engineering in PR #17

- [x] Immutable tenant-scoped source-version registry with publisher, title, jurisdiction, language, version, publication/effective/review dates, licence and source locator.
- [x] New source requests are metadata-only. Client requests cannot provide document bytes, hashes, reviewer identity, rights clearance or approval state.
- [x] Append-only rights/review workflow events with sequence numbers, previous-event hash and event hash; source-version rows remain immutable.
- [x] Separate source-rights and clinical-review roles. Rights reviewer must differ from source author; clinical reviewer must differ from author, rights reviewer and review submitter.
- [x] Tenant-level membership and privileged MFA checks on rights/clinical manager operations.
- [x] Original PDF upload uses bounded request streaming, application/pdf content type, parser signature validation, file/page/chunk limits and no URL fetching.
- [x] Text-only PDF extraction preserves physical one-based pages. Blank/image-only pages, encrypted and malformed PDFs fail without partial ingestion; no OCR.
- [x] Original PDF is stored under a tenant/source-confined local storage key using exclusive file creation and restricted file permissions; overwrite is prevented.
- [x] Original document SHA-256 and each section/chunk SHA-256 are stored; page/section locator and chunk index are persisted.
- [x] Original PDF download is role-protected and verifies the stored bytes against the original document hash.
- [x] PostgreSQL GIN full-text index and plainto_tsquery/ts_rank retrieval; SQLite all-term search fallback for local tests.
- [x] Search is limited to latest approved and rights-cleared state, matching jurisdiction, effective date window and review-due date.
- [x] Results include source ID/title/version, publisher/licence, jurisdiction, page, section locator, chunk index, original hash and chunk hash.
- [x] No-match queries return not_found and an empty citation list.
- [x] Withdrawn and superseded states are append-only; expired, not-yet-effective and overdue versions are filtered out.
- [x] SQLite and PostgreSQL RLS/immutability test coverage is included. The Alembic chain is sequential after M6: 0008 M6 workflow → 0009 M7 evidence registry → 0010 M7 document blobs → 0011 M7 workflow.

## Verification status

- [x] Initial SQLite migration run succeeded through M7 migration 0011.
- [x] GitHub API CI run #411 passed on code head `b0f8e97821a78703afb1a1227f1e5f9175b00f54` (run #412 also passed).
- [x] SQLite: 152 passed, 17 skipped (PostgreSQL-only tests), 10 warnings.
- [x] PostgreSQL 16 restricted-role/RLS: 169 passed, 10 warnings.
- [x] Ruff formatting/lint: all checks passed.
- [x] Mypy: no issues in 40 source files.
- [x] pip-audit: no known vulnerabilities found.
- [x] Gitleaks secret scan passed on the verified code head.

## Known limitations and external gates — not simulated

1. Rights and review API records reference strings and SHA-256 digests. It does not authenticate the original permission document, verify a rights holder's legal authority, check a clinician's PM&DC registration, validate institutional approval, or cryptographically verify a qualified clinician's signature. A trusted external authority and documented verification process are required before any real source can be approved.
2. No external clinical guideline or third-party content has been ingested. The current demo source is synthetic and must never be described as a clinical guideline.
3. PDF ingestion is text-only. Image-only/scanned PDFs are rejected. OCR is intentionally absent until the plan's need and accuracy are assessed.
4. Local filesystem storage is an engineering path for the demonstrator. Production storage, malware scanning, backups/restore, retention schedule, secure deletion/legal hold, monitoring and deployment controls remain M11/infrastructure acceptance work.
5. The endpoint records source review events, but it is not an independent clinical/legal approval authority. No source is promoted using a synthetic fixture in production.
6. No clinical threshold, diagnosis, prescription, treatment or automated patient-care action is implemented by M7.

## Required external evidence before real source use

- [ ] Qualified clinician identifies the exact source and applicable sections for the approved intended use.
- [ ] Written commercial permission covers storage, indexing, retrieval, excerpts, summaries and derivative software rules, or the source is excluded.
- [ ] Source-rights reviewer and clinician credentials/authority are checked independently outside this API.
- [ ] Approval evidence is bound to the exact source version and document hash.
- [ ] M1 intended-use, M2 regulatory/legal and institutional gates are closed before patient-facing use.

**M7 engineering completion is not M6 clinical acceptance, a regulatory determination, security certification or authorization to use real patient data.**

## Final M7 engineering verification

Verified code head: b0f8e97821a78703afb1a1227f1e5f9175b00f54  
CI runs: NORTHSTAR API CI #411 and #412 passed; Secret scan #457 passed.

The M7 software milestone is complete for the synthetic demonstrator. The following are intentionally not claimed complete: real-source rights validation, legal review, clinician registration/authority verification, institutional approval, scanned-PDF OCR, production object storage, malware scanning, deployment operations, backup/restore and real clinical-source population. Those remain external or later-milestone work.
