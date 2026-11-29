# Clinical Intelligence Platform

Independent clinician-facing clinical decision-support software project. **NORTHSTAR** is the internal working codename; it is not a cleared public brand or registered trademark.

**Current status:** M4 secure API foundation is merged to main (`c4f2da6`). M5 synthetic patient-context and interoperability engineering exit criteria are complete and merged to main via PR #11 (squash merge `1be320b`). Implemented scope includes seven supported FHIR R4 resource types, JSON/CSV/offline Bundle import, immutable provenance/version history, technical data-quality flags, explicit patient grants, patient/timeline reads and tenant/site isolation with PostgreSQL RLS across all 12 M5 tables. Ruff, Mypy, pip-audit, SQLite, PostgreSQL 16 restricted-role/RLS and Gitleaks passed on the code-tested head recorded in the M5 implementation record. Full FHIR profile conformance and unit/terminology conversion are intentionally deferred until a source guide and reviewed mappings exist; original values and units are preserved without invented normalization. Synthetic endpoints are disabled outside development/test. This repository is not clinically validated, approved, certified or authorized for patient-care use.

**M6 engineering (open PR #15; not merged):** versioned rule-pack contracts, strict input/type/quality/exact-unit gates, a generic synthetic-only applicability/exclusion evaluator, immutable tenant-scoped records, PostgreSQL RLS, audit events and a guarded independent-review lifecycle are implemented. The evaluator does not generate clinical decisions or recommendations. Latest verified code head `0237b0d0b8c9aaa09744fbe5897fcc19871e5f40`; API CI run `46302565802` and Gitleaks `46302565759` passed. M6 clinical acceptance remains blocked by the missing clinician-signed hypertension specification and independent clinician-adjudicated expected outputs. [PR #15](https://github.com/arslankhanwazir/clinical-intelligence-platform/pull/15)

**M7 synthetic engineering (open PR #17; not merged):** persistent tenant-scoped source registry, separate rights/clinical-review event ledger, bounded text-only PDF ingestion, local original-file storage, page/section chunk hashes, PostgreSQL full-text retrieval and exact citations are implemented. Only the latest approved, rights-cleared, current, jurisdiction-matching source can be retrieved. Clinicians can open approved originals; pending documents are hidden from them. Final verified head `403506d37e721317343e73c3f07e23f856900915` passed API CI run `46308840327` (SQLite 153 passed/17 skipped; PostgreSQL 170 passed; quality checks) and Gitleaks `46308840212`. Real source permissions, clinician credentials and institutional authority are not verified by the application. [PR #17](https://github.com/arslankhanwazir/clinical-intelligence-platform/pull/17)

**M8 synthetic engineering (draft PR #19; not merged):** local-only Ollama gateway, strict synthetic request/output contracts, exact evidence-linked claims, deterministic verifier, prompt-injection output rejection and safe abstention are implemented. Final head `4993f710fd085c60f267dadf405c1b938dbd763c` passed API CI run `46310931999` (SQLite 184 passed/17 skipped; PostgreSQL 201 passed; Ruff/Mypy/pip-audit) and Gitleaks `46310931910`. A live Ollama model has not yet been verified on the workstation, so the gateway stays disabled by default. No clinical output is authorized. [PR #19](https://github.com/arslankhanwazir/clinical-intelligence-platform/pull/19)

## Product boundary

The first proposed workflow is adult primary-care hypertension follow-up support. It remains an engineering hypothesis, not validated market demand, an observed clinic workflow, a clinician-approved protocol, or a regulatory determination.

The intended product direction is to organize clinician-entered patient context, expose data-quality issues, apply separately versioned clinician-approved deterministic rules, retrieve approved/versioned evidence, and prepare a draft for qualified clinician review. Any clinician review action in this prototype records a NORTHSTAR review only; it does not finalize or write to an official HIS/EHR.

## Implemented foundation (M4–M5)

- Python 3.13 API built with FastAPI, Pydantic Settings, SQLAlchemy and Alembic.
- OIDC/JWKS RS256 token-validation boundary with issuer, audience, expiry and required-claim checks; a live Keycloak realm and MFA user journey are not configured.
- Server-side role allow-list, active tenant/site membership and site-to-tenant validation, with privileged-role MFA assurance checks.
- PostgreSQL transaction-local tenant context and row-level-security verification in GitHub Actions using a restricted application role.
- Append-only audit controls and database-backed fixed-window API rate limiting.
- SQLite local test path and PostgreSQL 16 integration/security CI; Gitleaks repository-history scanning.
- Ruff formatting/lint, Mypy application type-checking and pip-audit dependency scanning pass in GitHub Actions alongside SQLite, PostgreSQL restricted-role security tests and Gitleaks (PR #10).

## Not implemented / not authorized

- M5 synthetic patient-context foundation is complete on main via PR #11 (`1be320b`): synthetic JSON/CSV/offline FHIR R4 ingestion, canonical persistence of seven supported resource types, immutable source provenance, patient-grant-gated reads, data-quality flags and PostgreSQL RLS across all 12 M5 tables. See the M5 acceptance checklist and implementation record. This is not permission for PHI or live clinic integration.
- No real patient information, production credentials, or customer data. No EHR write-back.
- No autonomous diagnosis, prescribing, treatment selection, or final clinical decision.
- No claim of clinical effectiveness, regulatory clearance, security certification, or production readiness.
- M1/M2 clinical, source-rights, privacy/legal, regulatory and institutional approval gates remain open.

## Repository map

- `.github/workflows/`: API tests, PostgreSQL security checks, secret scanning and M4 quality gates.
- `services/api/`: current FastAPI application, migrations, tests and pinned dependencies.
- `docs/`: product, architecture, safety, security, decisions and milestone records.
- The M7 evidence library exists on open PR #17 and is not yet merged to `main`. M8 synthetic gateway/verifier exists on draft PR #19 and is not merged; local Ollama smoke testing remains open. M9 web workspace, M10 evaluation/security QA, M11 deployment hardening, M12 pilot-readiness pack and M13 controlled pilot remain roadmap work.

## Quality and local development

Use the repository's `.venv` and Python 3.13. The API uses SQLite for local synthetic development; PostgreSQL RLS/security integration tests run in GitHub Actions. Docker is not required for the current Windows development loop.

From the repository root, the API test suite is run by GitHub Actions after applying Alembic migrations. See `docs/project/m4-acceptance-checklist.md` and `docs/project/m4-implementation-record.md` for the exact verification record and remaining gates.

## Safety and data handling

Use synthetic data only until all applicable clinical, regulatory, security, privacy and institutional approvals have been established. Never commit patient information, credentials, private keys or confidential third-party material. See `SECURITY.md` and `docs/safety/clinical-safety.md`.

## Project control

`docs/project/milestones.md` is the execution sequence. `docs/project/tooling-and-agent-workflow.md` describes intended coding-assistant and human-review roles. Git history is the source of truth for code and approved documentation changes.

 
**M6 engineering update (29 November 2026):** PR #15 additionally rejects client-supplied clinician approval records and source-rights clearance claims at the draft persistence boundary; rejection is audited and no record is stored. Latest verified code head: `dfeba6b5c87de9933717c220b241e974f18a4648`. GitHub Actions passed: SQLite 106 passed/9 skipped, PostgreSQL restricted-role/RLS 115 passed, Ruff format/lint, Mypy, pip-audit and Gitleaks. These are synthetic engineering tests only. They do not close clinical M6 exit criteria. PR #15 remains open/unmerged.

**M1/M2 remote close-out package:** PR #16 consolidates the already owner-approved M1 scope, a remote-only clinic workflow discovery protocol, prospective PSIM/PHL/KTH routes, PM&DC verification, source-rights disposition and DRAP/MDB public-evidence screen. It adds no external approval. M1/M2 external sign-offs remain pending. PR #16 is open/unmerged.

 
**M6 synthetic engineering demonstrator (29 Nov 2026):** `services/api/demo/m6_synthetic_demo.py` exercises nine synthetic non-clinical cases, records rule-pack/version and input/report hashes, and explicitly records no clinical logic or recommendation. Latest verified code head `5dbd7128442eab0aedf8f085fc96fdbb5d59859e`: SQLite 109 passed/9 skipped, PostgreSQL restricted-role/RLS 118 passed, quality checks and Gitleaks passed. This is not a clinician-approved hypertension rule pack.

**M7 synthetic engineering complete (open PR #17, not merged; CI green):** the rebased branch adds an immutable tenant-scoped evidence source registry, a separate rights/clinical-review event ledger, bounded text-only PDF ingestion and local original-document storage, persisted page/section chunks, PostgreSQL full-text search and exact hash-linked citations. Retrieval excludes sources that are not approved and rights-cleared, are outside their effective dates, have an overdue review, or have been withdrawn/superseded. Only original synthetic fixtures are used. The app records reviewer/permission references but does not independently validate clinician credentials, legal permissions or institutional authority. No patient-care use is authorized.


## M6–M8 verification close-out — 30 November 2026

The following records supersede earlier interim M6–M8 status notes in this README. All three PRs remain open and unmerged; `main` has not been changed by this close-out.

- **M6 engineering:** PR #15 head `420a9206c12ee5f521e1bebabaeec8c507532417`; API CI #576 (`46316150799`) passed: SQLite 122 passed/12 skipped; PostgreSQL restricted-role/RLS 134 passed; Ruff/Mypy/pip-audit passed. Gitleaks #750 (`46316120356`) passed. M6 clinical exit remains blocked pending the clinician-signed hypertension rule specification, independently adjudicated expected outputs and trusted clinical/source-rights authority.
- **M7 engineering:** PR #17 head `6fa79ef5c169c551f93051d154cf2c8ab89a0912`; API CI #577 (`46316155347`) passed: SQLite 154 passed/17 skipped; PostgreSQL restricted-role/RLS 171 passed; Ruff/Mypy/pip-audit passed. Gitleaks #751 (`46316123418`) passed. Search verifies source approval-history hashes before returning citations; corrupt history returns no citation. Real source permissions and clinician/institutional authority remain external gates.
- **M8 engineering:** canonical draft PR #20, head `a0777895b4be55e10def6862411ac778dbd98e05`; API CI #586 (`46316856977`) passed: SQLite 186 passed/17 skipped; PostgreSQL restricted-role/RLS 203 passed; Ruff/Mypy/pip-audit passed. Gitleaks #763 (`46316857068`) passed. The public request accepts one allowlisted server-owned synthetic case ID only; caller-supplied facts/query text are rejected. The live Windows Ollama smoke test and actual-model adversarial run have not been performed. Target model tag: `llama3.2:1b`.
- **Canonical M8 PR order:** PR #20 replaces PRs #18 and #19; only the `/api/v1/ai` gateway is retained. PR #20 is draft, open and unmerged. No merge or deployment is authorized.
- **M9 preserved:** `feature/m9-clinical-workspace` was not modified. Its endpoint paths match M8, but its request body must be changed to `{ "case_id": "SYNTH-CASE-001" }` and its response type expanded before integration. See `docs/project/m9-api-compatibility-note.md`.
