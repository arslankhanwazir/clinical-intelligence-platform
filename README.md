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

## Current status (11 Dec 2026)

Engineering is implemented and tested on synthetic data. Clinical approval, external reviews and
pilot gates are **not** met.

| Area | Status |
|---|---|
| Secure API foundation (tenant isolation, RBAC, PostgreSQL row-level security, rate limits, audit, step-up ACR on finalise) | Implemented, tested in CI (`oidc_privileged_acr_values` + `oidc_finalise_step_up_acr_values`; real Keycloak `acr` config and PKCE flow pending) |
| Patient context (synthetic import, provenance, unmatched-patient quarantine, stored-context fingerprint) | Multi-patient synthetic explorer and patient fingerprint (PR #61); immutable encounter-scoped synthetic context replay with SHA-256, provenance, grant re-checks and audit (PR #62). These are non-clinical context features, not patient-specific AI drafts or full AI Decision Replay. Linking patient context to clinical drafts remains blocked on signed E8 input mapping. |
| Rule-pack engine (typed, versioned, hash-chained approval history, abstention) | Implemented. **No clinician-approved rule pack exists.** |
| Evidence library (PDF ingestion, page citations, rights and freshness gates, two-person approval) | Implemented with synthetic fixtures only |
| AI gateway, verifier, and model digest (`E4`) | Implemented. `model_digest` is recorded on valid, schema-invalid, and verifier-rejected decision runs (`D4` fixed). Current local model `llama3.2:3b`: `8 of 9` adversarial scenarios pass; `POS-CTRL-001` (valid case should draft) fails. All safety scenarios pass. Earlier `llama3.2:1b`: `7 of 9`. Accepted limitation, deferred (see `docs/project/evidence/S5-accepted-limitation.md`). |
| One linked decision-run record per AI draft | Implemented (append-only) |
| Clinician review and finalise gate (`E1`, `E2`, `T5`, `T6`) | Implemented in API and UI. Finalise requires an accepted or edited review and step-up ACR (`403 step_up_required` handled inline). `Accept & Attest` finalises immediately; `Edit draft` records the review until explicit `Attest & Finalise` (`T6` Option B). Inline notices replace browser pop-ups (`E2`). Live `/api/v1/ai/drafts` evaluates fixed synthetic case `SYNTH-CASE-001` (`D5`, disclosed in UI). |
| Frontend workspace (12 routes, evidence lineage, command search, motion system) | Implemented (`T1` auth wiring & error states, `T2` newest-first audit window linkage, `T4` verifier truthfulness). Automated keyboard, reduced-motion, and axe checks pass. Seven fixture-only screens carry explicit `Synthetic fixture` labels (`D9` / T7, PR #42). |
| Security automation (Semgrep, Trivy, ZAP, SBOM, Gitleaks, npm and pip audit) | Running in CI |
| Linux deployment, CI gates, and restore-verifier automation | PR #64 adds a two-tenant PostgreSQL restore-integrity verifier run as the restricted application role in CI; API CI, M10, M11 and secret scan passed on the PR. PR #63 adds controlled-concurrency and CPU/memory measurement to the local hardware benchmark script. These do not constitute a physical restore drill or target-PC benchmark; both remain open. Three historical `llama3.2:1b` timing runs are recorded in `docs/project/evidence/S7b-target-pc-measurement-evidence.md` (not a target-clinic SLA). |

### Known defects & open engineering gaps (`D1`–`D9` tracking)

- **Resolved on `main`:** `D1`/`D2` (T1: auth wiring & fail-loud error banners on the 4 core screens), `D3` (T2: newest-first audit window linkage), `D4` (T3: `model_digest` persisted on rejected runs), `D6` (T4: Encounter Workspace displays actual verifier/model status), `D7` (T5 Option B: step-up ACR gate on `/finalise`), `D8` (T6 Option B: Edit records review only; explicit `Attest & Finalise` finalises).
- **Disclosed constraint:** `D5` — `/api/v1/ai/drafts` accepts only server-owned synthetic case `SYNTH-CASE-001`; the Encounter Workspace discloses this explicitly per route.
- **Resolved on `main`:** `D9` — T7 (PR #42) wires live patient and timeline reads when signed in, and labels the seven fixture-only screens (`patients`, `patients/[patientId]`, `encounters`, `review-queue`, `integrations`, `evaluation`, `administration`) with `Synthetic fixture`.

Not yet done, and not claimed: clinician sign-off, approved guidelines, DRAP and regulatory
assessment, independent penetration test, clinician-adjudicated benchmark, pilot readiness,
SOC 2 or ISO 27001. See `docs/` for the plan and the evidence behind each claim.


## Acquisition-readiness documents (11 Dec 2026)

- [Competitive benchmark: ChironAI and leading clinical-AI platforms](docs/competitive-research/2026-12-11-chiron-and-clinical-ai-benchmark.md)
- [Acquisition readiness and technical due diligence](docs/acquisition/2026-12-11-acquisition-readiness-and-due-diligence.md)

The owner's USD 39,000 figure is an asking-price target, not an independent valuation. The repository remains a synthetic-only preclinical engineering demonstrator; it is not approved for clinical use.

## Repository layout

```
web/                                      Next.js workspace (12 routes, TypeScript, Tailwind, Playwright, axe-core)
services/api/                             FastAPI modular monolith (SQLAlchemy, Alembic, pytest)
  services/api/demo/                      Synthetic benchmark, evidence, rule, and prompt-injection fixtures
  services/api/app/integrations/fhir/     Read-only FHIR R4 adapter
docs/decisions/                           Architecture decision records (ADR-0001 to ADR-0007)
docs/project/                             Milestone evidence (including S7b timing), checklists, status notes
deploy/linux/                             Linux deployment (systemd, NGINX, backup/release scripts)
artifacts/                                Archived local model-run reports
.github/workflows/                        CI: API, M10 security QA, M11 Linux validation, secret scan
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

Proprietary. All rights reserved by Arslan Khan. See `LICENSE`. No use, copying or modification is permitted without written permission. This is a synthetic demonstrator with no clinical or regulatory approval.
