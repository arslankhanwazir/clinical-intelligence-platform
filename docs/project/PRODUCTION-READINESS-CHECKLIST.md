# Production readiness checklist (12 Dec 2026)

Status key: **DONE** = verified in the repository or CI. **OPEN** = engineering can still do it. **BLOCKED-OWNER** = needs the owner's machine, host or decision. **BLOCKED-EXTERNAL** = needs an outside person or authority. **NOT CLAIMED** = must not be stated as true.

This checklist does not authorise clinical use. Production with patients needs every gate in section 2 to pass with written approval.

## 1. Engineering status

| # | Item | Status | Evidence |
|---|---|---|---|
| 1.1 | Frontend, 12 routes, visuals approved by owner | DONE | `main`; ADR-0007 ACCEPTED; all 12 routes green |
| 1.2 | Decision record per AI run, append-only, tenant-scoped | DONE | PR #24, #25; `tests/test_decision_run.py`; `tests/test_postgres_rls.py` |
| 1.3 | Clinician review recorded per draft, one per run | DONE | PR #25; `tests/test_draft_review.py` |
| 1.4 | Finalise refused without clinician acceptance; Web `Attest & Finalise` separated from `Edit draft` (`E1`, `T6` Option B) | DONE | PR #29; `tests/test_draft_finalisation.py`; `m9-t6-edit-vs-attest.spec.ts` |
| 1.5 | Privileged clinical routes and finalise step-up ACR enforcement (`E3` / `T5` Option B) | DONE (code and tests). Live IdP OPEN. | `core/authorization.py`, `core/config.py` (`oidc_privileged_acr_values`, `oidc_finalise_step_up_acr_values`), `routes/ai.py` (`403 step_up_required`), `tests/test_draft_finalisation.py`, `m9-t5-step-up-finalise.spec.ts`. Keycloak `acr` config and PKCE flow pending. |
| 1.6 | Unmatched patient data quarantined and flagged | DONE | PR #25; `tests/test_patient_context.py` |
| 1.7 | Stored-context fingerprint | DONE (stored half only) | PR #25 |
| 1.8 | Fingerprint linked to AI drafts | BLOCKED-EXTERNAL | Needs a clinician to approve input mapping (gate X1) |
| 1.9 | Model digest recorded per run (`E4`, including rejected runs per `T3` / `D4`) | DONE (code and tests). Live Ollama check OPEN. | PR #32, PR #40; `tests/test_model_digest.py` |
| 1.10 | Evidence-source approval separated from author and submitter (`E5`) | DONE | `api/routes/evidence.py`, `tests/test_evidence_source_registry.py` |
| 1.11 | Browser pop-ups replaced with in-page notices (`E2`) | DONE | PR #31; `tests/m9-e2-inline-notices.spec.ts` |
| 1.12 | Keyboard and reduced-motion checks in CI (`S6`) | DONE | PR #28; `tests/m9-s6-keyboard-and-reduced-motion.spec.ts` |
| 1.13 | Backend tests, migrations, lint, types, Web QA in CI (`T12` removes paths filter on PRs) | DONE | PR #40 (`.github/workflows/api-ci.yml`); `m10-security-qa.yml` |
| 1.14 | Pilot documents, all marked DRAFT (`E6`) | DONE (drafts only) | PR #33; `docs/operations/` |
| 1.15 | Threat model and hazard register refreshed, no ratings assigned (`E7`) | DONE (refresh only) | PR #34. Ratings BLOCKED-EXTERNAL. |
| 1.16 | Local model passes the adversarial suite (`S5`) | NOT CLAIMED | Current model `llama3.2:3b`: `8 of 9` pass (prompt v1.1 and v1.3). `POS-CTRL-001` (valid case should draft) fails; all safety scenarios pass. Earlier `llama3.2:1b`: `7 of 9`. Accepted limitation, deferred; see [S5-accepted-limitation.md](evidence/S5-accepted-limitation.md). |
| 1.17 | Independent security review and penetration test | BLOCKED-EXTERNAL | Not commissioned |
| 1.18 | Core UI auth wiring (`T1`), newest-first audit window linkage (`T2`), Encounter live truthfulness and `SYNTH-CASE-001` disclosure (`T4`), patient and timeline reads with fixture labels (`T7`) | DONE | PR #40 (`m9-t1-auth-and-errors.spec.ts`, `m9-t2-audit-chain.spec.ts`, `m9-t4-encounter-truthfulness.spec.ts`); PR #42 (`m9-t7-patient-reads-and-labels.spec.ts`) |
| 1.19 | Grant-scoped multi-patient and encounter-specific synthetic context replay | DONE (synthetic-only) | PR #61–#62; PR #72 regression seeds two patients and three encounters, verifies replay scope, cross-patient/encounter denial and independent grant revocation in SQLite and PostgreSQL 16. |
| 1.20 | Compare immutable replay with current source records and persist the comparison in the tenant audit ledger | DONE (synthetic-only) | PR #69–#70; added/changed/missing/ambiguous/unchanged classifications, source version and SHA-256 descriptors, comparison payload digest, audit-chain hashes and grant-checked readback. |
| 1.21 | Discover and reopen saved comparison history after reopening a replay | DONE (synthetic-only) | PR #73; comparison-history API returns receipt/count metadata only, rechecks grant and replay hash, verifies saved payload digests; patient explorer reopens a selected saved comparison; API and Playwright/axe CI pass. |
| 1.22 | Browser OIDC Authorization Code + PKCE S256 client with state/nonce validation, in-memory tokens and signed callback verification | DONE (client implementation and mocked-provider test). Live Keycloak OPEN. | `oidc-client-ts` 3.5.0; `web/src/lib/session-context.tsx`; `web/tests/oidc-pkce.spec.ts`. Real realm registration, production HTTPS/CORS, live API token validation and exact MFA/ACR values remain BLOCKED-OWNER. |
| 1.23 | Encrypted pgBackRest physical restore into an isolated PostgreSQL 16 cluster and restored-data verification | DONE (disposable GitHub CI only). Target-host RTO/RPO OPEN. | PR #77; M11 `pgbackrest-physical-restore` job; latest run: 31.4 MB / 1,434 files; restore 0.582s; 47 FK constraints; two valid tenant audit chains; zero cross-tenant rows; evidence digests pass. Owner-run target-host drill remains required. |
| 1.24 | Owner-run M11 target-laptop benchmark using a fixed synthetic, non-clinical prompt | FIRST RUN CAPTURED; REPEATS OPEN | Raw v2 report `artifacts/m11-hardware-benchmark-v2-target-pc-2026-12-12.json`: 20/20 successful requests, concurrency 2, p50 6.17 s, p95 7.01 s, 0.33 requests/s, mean CPU 92.1%, minimum available RAM 511 MB. Hardware inventory and limitations are recorded in `docs/operations/09-m11-target-hardware-benchmark-runbook.md`. One run does not establish repeatability or production/multi-user capacity. |
| 1.25 | Successful synthetic AI draft is read back through decision lineage with stored body and verified hash | DONE (test/CI only; patient link remains not linked) | PR #90; existing M6/M7/M8 synthetic integration path calls `GET /api/v1/ai/drafts/{run_id}/lineage`, compares the stored body, recomputes SHA-256, verifies `integrity.status == verified` and asserts `patient_link: not_linked`; [API CI run 48964681386](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48964681386). |

## 2. Release gates (from the milestone plan)

| Gate | Requirement | Status |
|---|---|---|
| G0 Independence | IP, employment and contributor checks; private repository | BLOCKED-OWNER (repository still public; IP check not seen) |
| G1 Intended use | Clinician-approved use case, exclusions, sources, safety reviewer | BLOCKED-EXTERNAL |
| G2 Security foundation | OIDC and MFA live, least privilege, tenant isolation, audit, backups | Partly DONE in code. Live identity provider and backups on target host: BLOCKED-OWNER |
| G3 Synthetic functional validation | Reproducible synthetic cases through the full path | DONE for synthetic data (CI) |
| G4 Safety and security assessment | Clinician benchmark, hazard analysis, pen test, accessibility review | BLOCKED-EXTERNAL; model suite llama3.2:3b 8 of 9, POS-CTRL-001 failing (see 1.16) |
| G5 Deployment validation | Target hardware benchmark, restore drill, incident response, SOPs | BLOCKED-OWNER (first target-laptop benchmark captured; repeat runs and physical target-host restore/RTO/RPO remain open) |
| G6 Pilot authorisation | Written clinical, institutional, legal and regulatory permission | BLOCKED-EXTERNAL |

## 3. Owner actions

| # | Action | Status |
|---|---|---|
| O1 | Make the repository private | OPEN (postponed by owner) |
| O2 | Confirm branch protection on `main` | Rule created; owner to confirm it is active |
| O3 | Live digest check: one draft against local Ollama | OPEN |
| O4 | Restore drill on a clean Linux host, with RTO and RPO recorded | OPEN |
| O5 | Performance benchmark on target hardware | IN PROGRESS (first owner run captured; repeat same-configuration runs and capacity assessment remain open) |
| O6 | Re-run the adversarial suite on a larger local model | OPEN (needs better hardware) |
| O7 | Accept the S5 limitation record | OPEN (owner decision); see [S5-accepted-limitation.md](evidence/S5-accepted-limitation.md) |

## 4. External actions

| # | Action | Status |
|---|---|---|
| X1 | Clinical safety reviewer engaged; signed scope, rules, sources | BLOCKED-EXTERNAL |
| X2 | Pakistan counsel and DRAP route; counsel review of ADR-0006 | BLOCKED-EXTERNAL |
| X3 | Clinic sponsor and ethics determination | BLOCKED-EXTERNAL |
| X4 | Independent penetration test | BLOCKED-EXTERNAL |
| X5 | Clinician-adjudicated benchmark with reviewer-set thresholds | BLOCKED-EXTERNAL |
| X6 | Pilot readiness: SOPs, training, consent, data-processing terms, go/no-go | BLOCKED-EXTERNAL |

## 5. Not claimed

- Clinical validity or accuracy.
- Certification, regulator clearance or DRAP registration.
- A passing result on the full adversarial suite.
- Production readiness for use with patients.
- Any figure not shown by a test result in this repository.