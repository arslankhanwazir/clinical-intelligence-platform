# SYNTELIO: Clinical Intelligence Platform

The product is named SYNTELIO. Some package, OIDC, environment, database and operational identifiers still use the legacy internal name `northstar`; these are technical identifiers, not product names. Keep them stable until a separately approved, compatibility-aware migration is justified.

A preclinical clinical-intelligence engineering foundation designed to complement an existing HIS/EHR. The repository contains a Next.js/TypeScript workspace and FastAPI/Python API with synthetic patient-context workflows, source/provenance interfaces, deterministic rule-pack governance, a fixed synthetic AI-draft path, decision lineage, tenant-aware access controls, audit and deployment tooling.

It is **not** an EHR replacement, approved clinical decision-support product, autonomous clinician or production hospital deployment. Clinical rule execution is blocked; the AI path remains fixed to `SYNTH-CASE-001` and `patient_link: not_linked`; no live production EHR feed, clinical validation, DRAP approval or patient-care use is claimed.

> **Safety status: synthetic data only.** No clinical rule pack is approved, no guideline source is
> clinician-approved, and no pilot is authorised. The product must not be used with real patient
> data or for patient care. Clinical, legal, security and regulatory validation are required first.

> **Verified acquisition evidence — 12 Dec 2026:** the immutable provisional source snapshot is `4867ca64ef67782cb96bd6c037ab092cba7a116a` (Git tree `a311ca40716f277d61647c24cc41b562e48fb036`; 423 tracked files, 70 directories, 4,417,372 bytes). Its downloaded archive SHA-256 is `9afdca3f16762fcb672899e7ae622e2953caffc1fd8706ff66a889568e2458ab`; exact manifest inventory and clean API/web installation, tests and builds passed on the owner's Windows workstation. The application-code validation baseline is `6856f7d245339901d207d561c6bfd2f9d05c724d`. PRs #100–#106 after that immutable snapshot are documentation/CI-workflow close-out changes; PR #106 adds a draft release procedure and counsel title/licence brief and corrects the M10 browser-count labels without changing application code, runtime dependencies, schemas or clinical logic. The latest main is `9ca84e13418ca2df44e0b03eacdd18b4ee0d71cf`. Its M10 workflow (run `48989624812`) and Gitleaks scan (run `48989624835`) passed; the latest Playwright result was 248 executions (236 M9, 4 M12 synthetic replay, 8 OIDC/PKCE). API CI passed on PR #106 head (run `48989120185`), and M11 last passed on the immediately prior main `5ff32fe` (run `48987158973`); they were not both re-run on the new documentation-only main SHA. The final release requires all four workflows to be re-run against one frozen SHA. See the [M14 acquisition register](docs/acquisition/2026-12-11-acquisition-readiness-and-due-diligence.md) and [workflow evidence note](docs/acquisition/evidence/SYNTELIO-main-9ca84e1-workflow-and-browser-reconciliation-2026-12-12.md). The verified archive remains a provisional snapshot, not a published acquisition tag or GitHub Release. The local SQLite suite reported 335 passed / 24 skipped (22 PostgreSQL tests were covered by separate passing PostgreSQL 16 restricted-role/RLS CI; two external FHIR tests require a configured test URL); the clean web install/typecheck/lint/Next.js 16.4.6 production build passed. The root repository and buyer package continue to state the synthetic-only, preclinical boundary; no approved clinical rules/guidelines, clinical validation, DRAP approval, production hospital use, customers or revenue are claimed. The buyer package contains a corrected 10-slide deck and 20 researched strategic target organisations; no buyer outreach or interest is established.

## What it is designed to do

1. Represent synthetic patient context with source, unit and time metadata; a read-only FHIR R4 adapter exists, but no production EHR feed is connected.
2. Surface missing, stale, conflicting and unmatched data flags for review; no clinical interpretation is approved.
3. Expose deterministic rule-pack lifecycle and governance gates; clinical rule execution is blocked pending qualified clinician approval.
4. Represent source/version/citation/rights/freshness metadata; the demonstration evidence corpus is synthetic and no approved guideline corpus is included.
5. Provide a structured draft/verification interface on fixed synthetic case `SYNTH-CASE-001` (`patient_link: not_linked`); then verify it
   (schema, facts, citations, abstention).
6. Demonstrate human-review boundaries; in unauthenticated fallback mode review actions are browser-local and do not write to an EHR.
7. Record every step in an append-only, hash-chained audit ledger.

Not in version 1: autonomous diagnosis, prescribing or ordering, silent chart write-back, image
interpretation, triage, patient messaging, billing, or a patient portal.

## Current status (12 Dec 2026)

Engineering is implemented and tested on synthetic data. Clinical approval, external reviews and
pilot gates are **not** met.

| Area | Status |
|---|---|
| Secure API foundation and OIDC client | Tenant isolation, RBAC, PostgreSQL RLS, rate limits, audit and step-up ACR implemented. Browser Authorization Code + PKCE S256 client, signed callback validation, tenant-claim selector and remote sign-out implemented with mocked-provider CI coverage. **Live Keycloak realm, real MFA/ACR mapping and production end-to-end verification remain open.** |
| Patient context, replay and comparison | Multi-patient grant-scoped explorer and fingerprints (PR #61); immutable encounter snapshots (PR #62); comparison of baseline and current synthetic records (PR #69); audit-ledger persistence, SHA-256 verified readback and current-grant enforcement (PR #70); two-patient/three-encounter isolation regression in SQLite and PostgreSQL (PR #72); saved comparison history that survives replay/browser reload (PR #73). These are non-clinical context functions, not AI Decision Replay or clinical reasoning. E8 remains NOT APPROVED. |
| Rule-pack engine (typed, versioned, hash-chained approval history, abstention) | Implemented. **No clinician-approved rule pack exists.** |
| Evidence library (PDF ingestion, page citations, rights and freshness gates, two-person approval) | Implemented with synthetic fixtures only |
| AI gateway, verifier, and model digest (`E4`) | Implemented. `model_digest` is recorded on valid, schema-invalid, and verifier-rejected decision runs (`D4` fixed). Current local model `llama3.2:3b`: `8 of 9` adversarial scenarios pass; `POS-CTRL-001` (valid case should draft) fails. All safety scenarios pass. Earlier `llama3.2:1b`: `7 of 9`. Accepted limitation, deferred (see `docs/project/evidence/S5-accepted-limitation.md`). |
| One linked decision-run record per AI draft | Implemented (append-only); PR #88 exposes the stored draft body in read-only lineage and PR #90 verifies successful create-to-lineage body/hash readback with integrity marked `verified` while retaining `patient_link: not_linked`. |
| Clinician review and finalise gate (`E1`, `E2`, `T5`, `T6`) | Implemented in API and UI. Finalise requires an accepted or edited review and step-up ACR (`403 step_up_required` handled inline). `Accept & Attest` finalises immediately; `Edit draft` records the review until explicit `Attest & Finalise` (`T6` Option B). Inline notices replace browser pop-ups (`E2`). Live `/api/v1/ai/drafts` evaluates fixed synthetic case `SYNTH-CASE-001` (`D5`, disclosed in UI). |
| Frontend workspace (12 routes, evidence lineage, command search, motion system) | Implemented (`T1` auth wiring & error states, `T2` newest-first audit window linkage, `T4` verifier truthfulness). Automated keyboard, reduced-motion, and axe checks pass. Seven fixture-only screens carry explicit `Synthetic fixture` labels (`D9` / T7, PR #42). |
| Security automation (Semgrep, Trivy, ZAP, SBOM, Gitleaks, npm and pip audit) | Implemented as CI workflows and run within their documented scope; automated scans are not an independent penetration test or certification. |
| M11 deployment, benchmarking and restore verification | Linux deployment, package and PostgreSQL RLS checks pass. PR #77 adds an encrypted pgBackRest physical backup/restore CI drill into an isolated PostgreSQL data directory; restored-data verification passes with 2 tenants, 2 valid audit chains, 0 cross-tenant rows and verified evidence digests. The disposable runner completed in 19s. One owner-run target-PC benchmark v2 report is captured (20/20 requests, concurrency 2, p50 6.17 s, p95 7.01 s, 0.33 req/s, mean CPU 92.1%, minimum available RAM 511 MB); repeat runs/capacity assessment and target-host restore/RTO/RPO remain open. |

### Known defects & open engineering gaps (`D1`–`D9` tracking)

- **Resolved on `main`:** `D1`/`D2` (T1: auth wiring & fail-loud error banners on the 4 core screens), `D3` (T2: newest-first audit window linkage), `D4` (T3: `model_digest` persisted on rejected runs), `D6` (T4: Encounter Workspace displays actual verifier/model status), `D7` (T5 Option B: step-up ACR gate on `/finalise`), `D8` (T6 Option B: Edit records review only; explicit `Attest & Finalise` finalises).
- **Disclosed constraint:** `D5` — `/api/v1/ai/drafts` accepts only server-owned synthetic case `SYNTH-CASE-001`; the Encounter Workspace discloses this explicitly per route.
- **M12 synthetic engineering:** PRs #61–#73 now cover patient selection, encounter-scoped immutable context replay, record-level comparison, persisted comparison receipts, hash-verified history readback and multi-patient/multi-encounter isolation. These functions remain non-clinical. They are not linked to an AI draft, approved rule result or evidence decision. That clinical bridge remains blocked by E8 clinician approval.
- **Resolved on `main`:** `D9` — T7 (PR #42) wires live patient and timeline reads when signed in, and labels the seven fixture-only screens (`patients`, `patients/[patientId]`, `encounters`, `review-queue`, `integrations`, `evaluation`, `administration`) with `Synthetic fixture`.

Still open: target-laptop benchmark, physical target-host restore/RTO/RPO, live OIDC/PKCE/MFA integration, authorized live FHIR/HIS proof, independent penetration test, clinician sign-off, approved guidelines, DRAP and regulatory
assessment, independent penetration test, clinician-adjudicated benchmark, pilot readiness,
SOC 2 or ISO 27001. See `docs/` for the plan and the evidence behind each claim.

## Acquisition and competitive research

A dated, source-linked comparison of Ambience, Abridge, Suki and Nabla—plus independent 2026 clinical AI implementation evidence—is recorded in docs/competitive-research/2026-12-11-product-benchmark.md. Vendor descriptions are separated from independently verified evidence. Do not use it to claim clinical validation or competitive superiority.

The current repository asset and technical-diligence summary is in [docs/acquisition/2026-12-11-acquisition-readiness-and-due-diligence.md](docs/acquisition/2026-12-11-acquisition-readiness-and-due-diligence.md). The [confidential buyer package](docs/acquisition/buyer-package/README.md) contains the teaser, technical brief, asset schedule, risk register, FAQ and non-binding transaction outline; seller/counsel review is required before external circulation. The [strategic buyer research and outreach drafts](docs/acquisition/buyer-pipeline/README.md) add a sourced target shortlist and tailored first-contact messages; no outreach has been sent. Product naming and legacy technical-identifier policy is in [docs/project/product-name.md](docs/project/product-name.md). The [provisional source manifest](docs/acquisition/SYNTELIO-provisional-source-manifest-2026-12-12.json) and [source preparation runbook](docs/acquisition/SYNTELIO-provisional-source-runbook-2026-12-12.md) are internal preparation records, not an acquisition release. The [buyer demo runbook](docs/acquisition/SYNTELIO-buyer-demo-runbook-2026-12-12.md) documents the synthetic fallback and authenticated-only context replay/lineage boundaries.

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
