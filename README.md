# Clinical Intelligence Platform

Independent clinician-facing clinical decision-support software project. **NORTHSTAR** is the internal working codename; it is not a cleared public brand or registered trademark.

**Current status:** M4 secure API foundation is merged to main (`c4f2da6`). M5 synthetic patient-context and interoperability engineering exit criteria are complete and merged to main via PR #11 (squash merge `1be320b`). Implemented scope includes seven supported FHIR R4 resource types, JSON/CSV/offline Bundle import, immutable provenance/version history, technical data-quality flags, explicit patient grants, patient/timeline reads and tenant/site isolation with PostgreSQL RLS across all 12 M5 tables. Ruff, Mypy, pip-audit, SQLite, PostgreSQL 16 restricted-role/RLS and Gitleaks passed on the code-tested head recorded in the M5 implementation record. Full FHIR profile conformance and unit/terminology conversion are intentionally deferred until a source guide and reviewed mappings exist; original values and units are preserved without invented normalization. Synthetic endpoints are disabled outside development/test. This repository is not clinically validated, approved, certified or authorized for patient-care use.

**M6 work under review (not merged to `main`):** Open PR #15 adds an inactive rule-pack input gate, exact-unit/type checks, immutable tenant-scoped draft rule-pack storage, PostgreSQL RLS, audit events and restricted API routes for tenant-level clinical safety reviewers/administrators. CI passed on code commit `b3d1e1f5d4175a5d0f5f63d005b54f0c25bcef7c` (SQLite: 83 passed, 9 skipped; PostgreSQL: 92 passed; quality checks and Gitleaks passed). This is engineering infrastructure only: the API can create/list draft metadata but cannot approve, activate or evaluate a clinical rule pack. No hypertension thresholds or treatment logic are implemented. M1/M2 intended-use, source-rights and qualified clinical approval gates remain open. [PR #15](https://github.com/arslankhanwazir/clinical-intelligence-platform/pull/15)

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
