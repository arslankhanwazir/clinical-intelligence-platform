# Clinical Intelligence Platform

Independent clinician-facing clinical decision-support software project. **NORTHSTAR** is the internal working codename; it is not a cleared public brand or registered trademark.

**Current status:** M4 secure API foundation and its four GitHub quality/security jobs are complete and merged to `main` (`c4f2da6`). M5 synthetic patient-context implementation is in progress on `feat/m5-patient-context-contract`: canonical models/migrations, immutable provenance snapshots, JSON/CSV/offline FHIR R4 imports, patient-grant-gated reads, freshness/conflict/unmapped flags and governed grant/policy APIs are implemented and CI-tested. M5 exit is not claimed; full unit/terminology normalization, complete failed-import/pre-route-denial audit coverage, full provenance assertions and broader resource-specific/cross-site security tests remain open. Synthetic endpoints are disabled outside development/test. This repository is not clinically validated, approved, certified, or authorized for patient-care use.

## Product boundary

The first proposed workflow is adult primary-care hypertension follow-up support. It remains an engineering hypothesis, not validated market demand, an observed clinic workflow, a clinician-approved protocol, or a regulatory determination.

The intended product direction is to organize clinician-entered patient context, expose data-quality issues, apply separately versioned clinician-approved deterministic rules, retrieve approved/versioned evidence, and prepare a draft for qualified clinician review. Any clinician review action in this prototype records a NORTHSTAR review only; it does not finalize or write to an official HIS/EHR.

## Implemented foundation (M4)

- Python 3.13 API built with FastAPI, Pydantic Settings, SQLAlchemy and Alembic.
- OIDC/JWKS RS256 token-validation boundary with issuer, audience, expiry and required-claim checks; a live Keycloak realm and MFA user journey are not configured.
- Server-side role allow-list, active tenant/site membership and site-to-tenant validation, with privileged-role MFA assurance checks.
- PostgreSQL transaction-local tenant context and row-level-security verification in GitHub Actions using a restricted application role.
- Append-only audit controls and database-backed fixed-window API rate limiting.
- SQLite local test path and PostgreSQL 16 integration/security CI; Gitleaks repository-history scanning.
- Ruff formatting/lint, Mypy application type-checking and pip-audit dependency scanning pass in GitHub Actions alongside SQLite, PostgreSQL restricted-role security tests and Gitleaks (PR #10).

## Not implemented / not authorized

- M5 patient-context foundation is implemented on the feature branch: synthetic JSON/CSV/offline FHIR R4 ingestion, canonical Patient/Encounter/Observation/Medication/MedicationStatement/AllergyIntolerance/Condition persistence, immutable provenance, patient-grant-gated reads and initial data-quality flags. M5 is not yet accepted or merged.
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
