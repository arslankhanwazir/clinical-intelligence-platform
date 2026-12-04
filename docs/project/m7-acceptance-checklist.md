# M7 acceptance checklist — evidence library and provenance

**Blueprint source:** PDF 01 M7 (Weeks 8–10), PDF 02 Evidence Service contract, PDF 03 Evidence Library and Evidence Ledger views.
**Status:** Synthetic engineering complete in open PR #17; CI is green on the current head. PR #17 is not merged. No clinical use is authorized.
**Data boundary:** Original project-authored synthetic fixtures only. No PHI, patient data, third-party guideline content or live clinic source.

## Approved M7 requirements

M7 provides a versioned evidence registry, ingestion, original-document and chunk checksums, publisher/jurisdiction/language/version/effective-date/licence metadata, page/section references, retrieval and freshness controls. Every result must point to the exact source version and location. Unapproved, rights-uncleared, wrong-jurisdiction, expired, not-yet-effective, overdue, withdrawn, superseded or unsupported items must not be returned as current. PostgreSQL full-text search is the first retrieval method; pgvector is deferred unless measured tests justify it.

## Implemented engineering

- [x] Immutable tenant-scoped source-version registry with publisher, title, jurisdiction, language, version, publication/effective/review dates, licence and source locator.
- [x] Source creation accepts metadata only and forces rights to unreviewed and review to draft; clients cannot self-assert approval, reviewer identity, rights clearance, document bytes or hashes.
- [x] Append-only rights/review event chain with sequence numbers, previous-event hash and event hash.
- [x] Separate rights reviewer and clinical reviewer; reviewer cannot be the author, rights reviewer or review submitter. Tenant membership and privileged MFA are enforced through the shared tenant-session dependency.
- [x] Bounded PDF request streaming, PDF signature validation, file/page/chunk limits and no remote URL fetching.
- [x] Text-only PDF extraction preserves physical one-based pages. Malformed, encrypted, blank or image-only/scanned pages are rejected without partial ingestion; no OCR.
- [x] Original PDF stored with tenant/source-confined storage keys, exclusive file creation and restrictive permissions. Download verifies the stored bytes against the recorded hash.
- [x] Immutable original-document and section/chunk records with original/chunk SHA-256, page number, section locator and chunk index.
- [x] PostgreSQL GIN full-text search and deterministic SQLite all-term fallback.
- [x] Search requires latest source workflow state to be approved and rights-cleared, jurisdiction match, active effective dates and current review date.
- [x] Citations contain exact source ID/title/version, publisher/licence, jurisdiction, page, section locator, chunk index, original hash and chunk hash.
- [x] Unsupported search returns `not_found` with no fabricated citations.
- [x] Withdrawal and supersession are append-only; expired, not-yet-effective, overdue, withdrawn and superseded sources are excluded.
- [x] Clinicians can download original documents only after approval and rights clearance; unauthorized or unapproved access is denied and audited. Evidence managers retain review access.
- [x] Synthetic integration tests cover lifecycle, independent review, upload gates, original integrity, tenant isolation, freshness, jurisdiction, withdrawal, clinician download permissions and exact/unsupported retrieval.

## Latest verification on the current code head

- **Branch head:** `ceb8c5f49235e5b03bbca8fea7513c706958c137`
- **NORTHSTAR API CI:** run #483 / `46308596850` — all jobs passed.
- **SQLite:** 153 passed, 17 skipped (PostgreSQL-only tests), 10 warnings.
- **PostgreSQL 16 restricted-role/RLS:** 170 passed, 10 warnings.
- **Ruff format:** 65 files already formatted.
- **Ruff lint:** all checks passed.
- **Mypy:** no issues in 40 source files.
- **pip-audit:** no known vulnerabilities found.
- **Gitleaks:** Secret scan run #545 / `46308596843` passed.

## External gates — not simulated

1. Rights/review API events store evidence-reference strings and digests. The API does not authenticate original permission documents, verify a rights holder's authority, check PM&DC registration, verify a clinician's qualified signature or establish institutional/regulatory approval. A trusted external verification process is required before any real source can be approved.
2. No external clinical guideline or third-party content is present. The current fixture is synthetic and must never be described as a clinical guideline.
3. OCR is not included; scanned/image-only PDFs are rejected.
4. Local filesystem storage is demonstrator infrastructure. Production object storage, malware scanning, backup/restore, retention/deletion policy, legal hold, monitoring and deployment controls remain M11 infrastructure work.
5. No clinical threshold, diagnosis, prescription, treatment, patient-care recommendation or automated action is implemented by M7.

## Required evidence before real-source use

- [ ] Qualified clinician identifies the exact source, version and applicable sections for an approved intended use.
- [ ] Written commercial permission covers storage, indexing, retrieval, excerpts, summaries and derivative software rules, or the source is excluded.
- [ ] Source-rights reviewer and clinician credentials/authority are independently verified outside this API.
- [ ] Approval evidence is bound to the exact source version and document hash.
- [ ] M1 intended-use, M2 regulatory/legal and institutional gates are closed before patient-facing use.

**M7 engineering completion is not M6 clinical acceptance, a regulatory determination, security certification or authorization to use real patient data.**

## Verification close-out — 30 November 2026

**Final PR head:** `4c1598595c076fa21b659c5b73bc2724e4cc3379`.

- [x] M7 search now verifies the complete append-only source approval-history hash chain before returning citations. A source with invalid history is excluded and the search is audited as an integrity failure.
- [x] Integration test corrupts the approval event digest and confirms search returns `not_found` with no citations.
- [x] Review managers/admins can access a rights-cleared staged original for review; clinician access still requires latest approved + rights-cleared state.
- [x] Exact all-term retrieval and unsupported-search tests confirm no fabricated citation is returned.
- [x] NORTHSTAR API CI run #558 / `46313564755`: all three jobs passed.
- [x] SQLite: 154 passed, 17 PostgreSQL-only skips.
- [x] PostgreSQL 16 restricted-role/RLS: 171 passed.
- [x] Ruff format: 65 files already formatted; Ruff lint passed.
- [x] Mypy: no issues in 40 source files.
- [x] pip-audit: no known vulnerabilities.
- [x] Gitleaks history scan #723 / `46313564698`: passed.

**Remaining M7 gates:** The event ledger stores permission/reviewer references and digests; it does not independently authenticate licences, rights-holder authority, clinician credentials/signatures or institutional/regulatory authorization. No real guideline, PHI or patient record is included. OCR, production object storage, malware scanning, retention and backup/restore remain outside M7.


## Exact source-version citation identity — 30 November 2026

- [x] Every server-produced evidence citation includes the immutable M7 `source_version_id` in addition to publisher source ID, version, jurisdiction, document SHA-256, page, section and chunk hash.
- [x] Citation objects remain server-produced; clients cannot supply source-version IDs or citation hashes.
- [x] Canonical M8 binds citation identifiers to the M7 source-version UUID as well as the original-document and evidence-chunk hashes.


## Final M7 engineering verification — 30 November 2026

**Verified final PR #17 branch head:** `dd811d355f8a21cd34e0e8d5dc4d3712d149dbe0`.

- [x] API CI [run 46324033072](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46324033072) passed all jobs on the exact head.
- [x] SQLite: 173 passed, 17 PostgreSQL-only skips.
- [x] PostgreSQL 16 restricted-role/RLS: 190 passed.
- [x] Ruff format: 65 files already formatted; Ruff lint passed.
- [x] Mypy: no issues in 40 source files.
- [x] pip-audit: no known vulnerabilities.
- [x] Gitleaks [run 46324033089](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46324033089) passed on the same head.
- [x] Clinician can download exact PDF bytes only after valid approval and rights clearance.
- [x] An authorised tenant administrator/reviewer can download the rights-cleared staged PDF for review before clinical approval.
- [x] Historical event-hash tampering, broken previous-event hash, altered latest approval event, rights-uncleared source and cross-tenant access all fail closed; no PDF bytes are returned.
- [x] Search citations return the exact M7 immutable source-version ID, document SHA-256, page, section and chunk hash.
- [x] The M6 final head is incorporated through a forward-only two-parent merge; no history rewrite or force-push.

**External gates remain open:** real source permissions/licensing, rights-holder authority, clinician credentials/signatures and institutional/legal/regulatory approval require independent external verification. No PHI, third-party source or clinical guidance was introduced.


## Final PR #17 branch-head acceptance record — 30 November 2026

- **Final PR #17 branch head:** `dd811d355f8a21cd34e0e8d5dc4d3712d149dbe0`; its base is the final M6 PR #15 branch head `5904f236d965bc74bb0925bd344baff7d98894d7`.
- **API CI:** [run 46324033072](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46324033072) passed on the exact branch head.
- **SQLite:** 173 passed, 17 PostgreSQL-only skips.
- **PostgreSQL 16 restricted-role/RLS:** 190 passed.
- **Quality:** Ruff formatting/lint passed; Mypy reported no issues in 40 source files; pip-audit found no known vulnerabilities.
- **Gitleaks:** [run 46324033089](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46324033089) passed on the same branch head.
- **PDF integrity:** full approval-event chain is checked before bytes are read/returned; authorised staged reviewer/admin access is retained; all tested integrity, rights and cross-tenant failures return no PDF bytes.
- **PR state:** #17 remains open/unmerged. Its M6 dependency is forward-merged; no history rewrite or force-push occurred.
