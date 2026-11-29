# Clinical Intelligence Platform

Independent clinician-facing clinical decision-support software project. **NORTHSTAR** is the internal working codename; it is not a cleared public brand or registered trademark.

**Current status:** M4 secure API foundation is merged to main (`c4f2da6`). M5 synthetic patient-context and interoperability engineering exit criteria are complete and merged to main via PR #11 (squash merge `1be320b`). Implemented scope includes seven supported FHIR R4 resource types, JSON/CSV/offline Bundle import, immutable provenance/version history, technical data-quality flags, explicit patient grants, patient/timeline reads and tenant/site isolation with PostgreSQL RLS across all 12 M5 tables. Ruff, Mypy, pip-audit, SQLite, PostgreSQL 16 restricted-role/RLS and Gitleaks passed on the code-tested head recorded in the M5 implementation record. Full FHIR profile conformance and unit/terminology conversion are intentionally deferred until a source guide and reviewed mappings exist; original values and units are preserved without invented normalization. Synthetic endpoints are disabled outside development/test. This repository is not clinically validated, approved, certified or authorized for patient-care use.

**M6 work under review (not merged to `main`):** Open PR #15 adds versioned rule-pack contracts, neutral missing/type/quality gates, exact per-expression unit binding (mismatch abstains; no unit conversion), a generic synthetic-only applicability/exclusion evaluator, immutable tenant-scoped draft storage, PostgreSQL RLS, audit events and tenant-level reviewer/admin draft-registry API routes. Evaluator outputs explicitly state that no clinical rule logic or recommendation was generated. Latest verified commit: `46c076587ca185b88d6af10a8ac2959238478b7d` (SQLite: 102 passed, 9 skipped; PostgreSQL restricted-role/RLS: 111 passed; quality checks and Gitleaks passed). The API can create/list draft metadata but cannot approve, activate or expose clinical rule evaluation. No hypertension thresholds or treatment logic are implemented. M1/M2 intended-use, source-rights and qualified-clinician approval gates remain open. [PR #15](https://github.com/arslankhanwazir/clinical-intelligence-platform/pull/15)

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
- Future web, interoperability, clinical-knowledge, evaluation and deployment modules are roadmap items; they must not be read as implemented directories or features.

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

**M8 synthetic engineering complete (open PR #18, not merged; CI green):** `services/api/app/synthesis/` contains the local-only Ollama adapter, versioned prompt, strict selection schema and deterministic verifier. The model can select only existing synthetic fact IDs and exact M7 source excerpts; server code renders the draft. Unknown/tampered evidence, missing or conflicting facts, unapproved/stale evidence, non-applicable M6 rules and provider failures cause abstention. The fixed demo endpoint is development/test-only and purpose-gated. No clinical prose, diagnosis, treatment or chart write-back is produced. CI run #477 passed (SQLite 170, PostgreSQL 187, Ruff/Mypy/pip-audit; Gitleaks #536). The live workstation Ollama smoke test remains pending; see `docs/project/m8-ollama-smoke-test.md`.