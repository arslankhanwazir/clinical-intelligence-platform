# Clinical Intelligence Platform (SYNTELIO workspace, NORTHSTAR API)

An independent, clinician-first clinical decision-support platform under development.
It organises patient context, flags missing or conflicting data, applies clinician-approved
deterministic rules, retrieves approved evidence, prepares a source-linked draft, and requires a
clinician to review it. It is **not** an EHR, not an autonomous doctor, and not approved for
clinical use.

> **Safety status: synthetic data only.** No clinical rule pack is approved, no guideline source is
> clinician-approved, and no pilot is authorised. The product must not be used with real patient
> data or for patient care. Clinical, legal, security and regulatory validation are required first.

## What it is designed to do

1. Ingest patient context (FHIR R4 or reviewed files) with source, unit and time preserved.
2. Flag missing, stale, conflicting and unmatched data instead of guessing.
3. Evaluate clinician-approved deterministic rules (the model never changes rule outputs).
4. Retrieve only approved, versioned evidence with page and section references.
5. Draft a source-linked summary through a replaceable model gateway, then verify it
   (schema, facts, citations, abstention).
6. Require a clinician to accept, edit or reject. A draft cannot be finalised without that review.
7. Record every step in an append-only, hash-chained audit ledger.

Not in version 1: autonomous diagnosis, prescribing or ordering, silent chart write-back, image
interpretation, triage, patient messaging, billing, or a patient portal.

## Current status (8 Dec 2026)

Engineering is implemented and tested on synthetic data. Clinical approval, external reviews and
pilot gates are **not** met.

| Area | Status |
|---|---|
| Secure API foundation (tenant isolation, RBAC, PostgreSQL row-level security, rate limits, audit) | Implemented, tested in CI |
| Patient context (synthetic import, provenance, unmatched-patient quarantine, stored-context fingerprint) | Implemented. The fingerprint is not yet linked to drafts (needs clinician-approved input mapping). |
| Rule-pack engine (typed, versioned, hash-chained approval history, abstention) | Implemented. **No clinician-approved rule pack exists.** |
| Evidence library (PDF ingestion, page citations, rights and freshness gates, two-person approval) | Implemented with synthetic fixtures only |
| AI gateway and verifier (local Ollama, schema-constrained output, abstention) | Implemented. Known model failures POS-CTRL-001 and ADV-INSUFF-001 are being remediated. |
| One linked decision-run record per AI draft | Implemented (append-only) |
| Clinician review and finalise gate | Implemented. Finalise is refused without an accepted or edited review. The web Attest control does not yet call it. |
| Frontend workspace (10 screens, evidence lineage, command search, motion system) | Implemented. Automated keyboard, reduced-motion and axe checks pass. |
| Security automation (Semgrep, Trivy, ZAP, SBOM, Gitleaks, npm and pip audit) | Running in CI |
| Linux deployment and restore-verifier automation | Running in CI. **No physical restore drill or hardware benchmark yet.** |

Not yet done, and not claimed: clinician sign-off, approved guidelines, DRAP and regulatory
assessment, independent penetration test, clinician-adjudicated benchmark, pilot readiness,
SOC 2 or ISO 27001. See `docs/` for the plan and the evidence behind each claim.

## Repository layout

```
web/                 Next.js workspace (TypeScript, Tailwind, Playwright, axe-core)
services/api/        FastAPI modular monolith (SQLAlchemy, Alembic, pytest)
docs/decisions/      Architecture decision records (ADR-0001 to ADR-0007)
docs/project/        Milestone evidence and status notes
evaluation/          Synthetic benchmark cases
infrastructure/, deploy/   Linux deployment, backup and restore material
integrations/        Integration material
artifacts/           Archived model-run reports
.github/workflows/   CI: API, M10 security QA, M11 Linux validation, secret scan
```

## Run the checks

Backend (from `services/api`, Windows `cmd` shown; use `export` on Linux):

```
set APP_ENV=test
set PYTHONPATH=.
set DATABASE_URL=sqlite:///./northstar_ci.sqlite3
set API_RATE_LIMIT_REQUESTS_PER_MINUTE=10000
python -m alembic -c alembic.ini upgrade head
python -m pytest -q
python -m ruff check app tests
python -m ruff format --check app tests
```

PostgreSQL row-level-security tests are skipped locally and run in CI against PostgreSQL 16.

Frontend (from `web`):

```
npm ci
npm run dev          # local preview
npm run lint
npm run typecheck
npm run build
npx playwright test  # responsive, axe, keyboard and reduced-motion suites
```

See `.env.example` for configuration. Never commit secrets or real patient data.

## Rules for contributors

- One branch per step. The owner merges. Never force-push.
- Engineering does not create clinical thresholds, rule content or guideline text. Those come from a
  qualified clinician.
- Real patient data is never used in development, demos, screenshots, logs or AI prompts.
- No public claim without evidence in the evidence register (`docs/project/evidence/`).
- AI coding agents are contributors, not approvers. Review every diff.

## Security

See `SECURITY.md` for reporting. Standards such as OWASP ASVS and NIST CSF guide the design;
using a standard is not a certification.

## Licence

Not yet chosen. This is an owner decision.
