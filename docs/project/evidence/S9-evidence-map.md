# S9 evidence map: what we can say in a presentation, and the proof for each claim

Rule: a claim goes in a presentation only if its status below is PROVEN. Anything marked NOT YET PROVEN is described as a plan, never as a result.

| # | Claim we may make | Status | Proof (commit / test / file) |
|---|---|---|---|
| 1 | The system stores each AI draft attempt as one linked, permanent record | PROVEN (merged) | PR #24, migration 0012 & 0015 (`model_digest` on all runs in PR #40), `tests/test_decision_run.py`, `tests/test_model_digest.py` |
| 2 | Records cannot be changed or deleted | PROVEN (SQLite and PostgreSQL) | `test_decision_run.py`, `test_draft_review.py::test_reviews_cannot_be_changed_or_deleted`, `test_draft_finalisation.py` |
| 3 | Each tenant sees only its own records | PROVEN on PostgreSQL 16 as a restricted role | `tests/test_postgres_rls.py` (cross-tenant checks for runs, reviews, finalisations) |
| 4 | A clinician's accept, reject or edit is stored against the exact draft it reviewed | PROVEN (merged) | `main` (`PR #25`, `test_draft_review.py`) |
| 5 | A review cannot be made on an abstained draft or twice | PROVEN in tests | `test_draft_review.py` |
| 6 | Unmatched patient data is kept out of the record and flagged | PROVEN (merged) | `main` (`PR #25`, `test_patient_context.py` quarantine test) |
| 7 | The stored patient context has a reproducible fingerprint | PROVEN (merged) | `main` (`PR #25`, `test_stored_context_fingerprint.py`) |
| 8 | The AI draft is linked to the patient context fingerprint | NOT YET PROVEN | Blocked: needs a clinician to approve how stored data becomes rule inputs |
| 9 | The AI model passes the adversarial safety suite | NOT YET PROVEN | Current `llama3.2:3b`: `8 of 9` pass (`POS-CTRL-001` fails; all safety scenarios pass). Earlier `llama3.2:1b`: `7 of 9`. Recorded in `docs/project/evidence/S5-accepted-limitation.md`. |
| 10 | The backend unit and integration suite passes | PROVEN in CI | Latest M12 CI (PR #73): SQLite `322 passed, 24 skipped`; PostgreSQL 16 restricted-role suite `344 passed, 2 skipped`; API formatting, lint and mypy pass. |
| 11 | The frontend has all 12 routes redesigned, auth-wired (core workspaces), and passing automated QA | PROVEN (merged on `main`) | `origin/main` (`PR #35`, `PR #40`, `PR #41`, `PR #42`, `PR #49`); ADR-0007 ACCEPTED; `232` Playwright tests passing on `origin/main` |
| 12 | CI gating runs required checks on all PRs (including docs-only PRs) | PROVEN (merged on `main`) | PR #40 (`.github/workflows/api-ci.yml`); `m10-security-qa.yml`, `m11-linux-validation.yml`, `gitleaks.yml` |
| 13 | The Attest & Finalise flow records a review, enforces step-up ACR, and finalises | PROVEN in API tests & mocked-API Playwright tests; NOT YET PROVEN end-to-end with live Keycloak/Ollama | `test_draft_finalisation.py` (incl. `403 step_up_required`), `m9-t5-step-up-finalise.spec.ts`, `m9-t6-edit-vs-attest.spec.ts`; live end-to-end run with real Keycloak/Ollama pending |
| 14 | Users can sign in through an enterprise identity provider using OIDC Authorization Code + PKCE S256 | CLIENT IMPLEMENTATION PROVEN IN MOCKED CI; LIVE PROVIDER NOT VERIFIED | `oidc-client-ts` browser client; state/nonce/PKCE transaction in temporary sessionStorage; access/user tokens in memory only; signed ID-token callback validation; tenant claims sourced from the access token; `web/tests/oidc-pkce.spec.ts`. A real Keycloak realm, MFA/ACR mapping, live API call and deployment CORS/TLS verification remain open. |
| 15 | Customer-controlled deployment and a restore drill | CI physical backup/restore PROVEN; target-host RTO/RPO OPEN | PR #77 exercises encrypted pgBackRest backup and the actual restore_drill.sh into a separate PostgreSQL 16 data directory on port 5433. Restored-data verifier passes: 47 FK constraints, 2 tenants, 2 valid audit chains, 0 cross-tenant rows and evidence manifest/blob digests. Disposable runner only; target-host operational proof remains OPEN. |
| 16 | Patient-facing access history | NOT BUILT (design only) | ADR-0002 / ADR-0006 (`docs/s8-patient-audit-adr`) |
| 17 | No clinical rule content was created by engineering | PROVEN by rule | Master plan rule 3; no clinical thresholds in any commit |
| 18 | Clinician sign-off of rules, hazards and sources | NOT YET PROVEN | Owner and clinician outside engineering (S10) |
| 19 | Certified or regulator-approved | NOT CLAIMABLE | No certificate, no DRAP or counsel opinion |

| 20 | A clinician can capture and reopen an immutable encounter-scoped synthetic context snapshot with SHA-256 integrity verification | PROVEN (merged, synthetic-only) | PR #62; migration 0016_m12_patient_context_replays; test_patient_context.py; web/tests/m12-synthetic-context-replay.spec.ts; tenant grant rechecked on replay read. This is context replay, not a complete AI Decision Replay. |
| 21 | The restore integrity verifier checks two-tenant RLS, both audit chains and evidence file/blob hashes | PROVEN in M11 PostgreSQL 16 CI; physical restore still OPEN | PR #64; m11-linux-validation.yml; verifier output: status passed, 47 FK constraints, 2 tenants, 0 cross-tenant leaked rows, 2 audit chains valid and 2 evidence files verified. This is not a physical pgBackRest restore or target-host RTO/RPO measurement. |
| 22 | M11 benchmark tooling measures concurrent synthetic local model workload and host resource utilisation | TOOLING PROVEN; target-PC measurements OPEN | PR #63; run_m11_hardware_benchmark.py; test_m11_hardware_benchmark.py; first-request model residency explicitly unknown; no new target-PC report yet. |
| 23 | Encrypted physical pgBackRest backup/restore plus restricted-role post-restore verification | PROVEN IN DISPOSABLE GITHUB CI; TARGET-HOST RTO/RPO OPEN | PR #77; `pgbackrest-physical-restore` M11 job. PostgreSQL 16 full backup/restoration into separate PGDATA/port 5433; latest run 31.4 MB, 1,434 files, 0.582s restore, 19s total CI drill; verifier: 47 FK constraints, two tenant audit chains valid, zero cross-tenant rows and evidence digest match. Not a target-site SLA measurement. |
| 23 | The platform compares an immutable synthetic encounter snapshot with current source records and identifies added, changed, missing, ambiguous and unchanged records without clinical interpretation | PROVEN (synthetic-only) | PR #69; `test_patient_context.py::test_synthetic_context_replay_compare_current_reports_added_changed_missing_and_audit`; source identity, source version and SHA-256 descriptors only. |
| 24 | A comparison result is persisted as an append-only tenant audit event and can be reopened with a verified payload digest after rechecking the active patient grant | PROVEN (synthetic-only) | PR #70; `patient_context.decision_replay.comparison.created`; compare-current POST; comparison detail GET; API and Playwright tests. The audit event includes the comparison payload hash and audit-chain hashes. |
| 25 | Patient and encounter replays/comparisons are isolated across multiple patients and encounters, including after one patient's access is revoked | PROVEN in SQLite and PostgreSQL 16 CI | PR #72; `test_multi_patient_multi_encounter_replay_and_comparison_are_isolated`; two synthetic patients, three encounters, wrong-patient/wrong-encounter denial and independent grant revocation. |
| 26 | A clinician can list and reopen saved comparison artifacts after reopening a context replay, without retaining an ID from the original browser session | PROVEN (synthetic-only) | PR #73; saved-comparison list endpoint rechecks patient grant and replay digest, verifies each comparison payload digest, returns receipt/count metadata only, and the patient explorer reloads history after replay reopen. API and Playwright/axe tests pass. |

## Wording rules for the presentation
- Say "engineering demonstrator with synthetic data", never "clinically validated".
- Say "designed to", "tested in synthetic scenarios", or "pending" for rows 8, 9, 13, 14, 15, 16 and 18. Row 14 proves the browser client code in a mocked identity-provider test only; it does not prove a live enterprise identity deployment. Rows 20 and 23–26 are synthetic-only engineering proofs, not clinical decision validation.
- Do not compare with competitors using numbers. Use the register in `docs/competitive-research/README.md`.
- Show failures with the successes (row 9).

## Sources
Commit hashes and test counts above were taken from the sandbox runs and from GitHub CI on the dates in the repository history. Re-check before any external use.
