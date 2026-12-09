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
| 9 | The AI model passes the adversarial safety suite | NOT YET PROVEN | `7 of 9` pass across baseline (`m12-ollama-adversarial-llama3.2-1b.json`) and 3 S7b runs (`S7b-target-pc-measurement-evidence.md`); `POS-CTRL-001` and `ADV-INSUFF-001` fail on `llama3.2:1b`. Larger-model run pending (`O4`) |
| 10 | The backend unit and integration suite passes | PROVEN in local tests and CI | SQLite on `main` (`T5`): `301 passed, 20 skipped` (`20` PostgreSQL RLS/privilege tests in `test_postgres_rls.py`); CI runs those 20 tests against PostgreSQL 16 (`api-ci.yml`) |
| 11 | The frontend has all 12 routes redesigned, auth-wired (core workspaces), and passing automated QA | PROVEN (merged on `main`) | `main` (`PR #35`, `PR #40`, `T5`/`T6` Option B); ADR-0007 ACCEPTED; `220` Playwright tests on `main` (`fix/t7-patient-reads` adds patient-context reads & fixture labels) |
| 12 | CI gating runs required checks on all PRs (including docs-only PRs) | PROVEN (merged on `main`) | PR #40 (`.github/workflows/api-ci.yml`); `m10-security-qa.yml`, `m11-linux-validation.yml`, `gitleaks.yml` |
| 13 | The Attest & Finalise flow records a review, enforces step-up ACR, and finalises | PROVEN in API tests & mocked-API Playwright tests; NOT YET PROVEN end-to-end with live Keycloak/Ollama | `test_draft_finalisation.py` (incl. `403 step_up_required`), `m9-t5-step-up-finalise.spec.ts`, `m9-t6-edit-vs-attest.spec.ts`; live end-to-end run with real Keycloak/Ollama pending |
| 14 | Users sign in with an enterprise identity provider (OIDC PKCE) | NOT BUILT | Keycloak realm not deployed and PKCE login flow not built; web UI uses in-memory manual token entry only |
| 15 | Customer-controlled deployment and a restore drill | NOT YET PROVEN on a target host | Scripts and tests exist; physical restore not done (plan item 25) |
| 16 | Patient-facing access history | NOT BUILT (design only) | ADR-0002 / ADR-0006 (`docs/s8-patient-audit-adr`) |
| 17 | No clinical rule content was created by engineering | PROVEN by rule | Master plan rule 3; no clinical thresholds in any commit |
| 18 | Clinician sign-off of rules, hazards and sources | NOT YET PROVEN | Owner and clinician outside engineering (S10) |
| 19 | Certified or regulator-approved | NOT CLAIMABLE | No certificate, no DRAP or counsel opinion |

## Wording rules for the presentation
- Say "engineering demonstrator with synthetic data", never "clinically validated".
- Say "designed to", "tested in synthetic scenarios", or "pending" for rows 8, 9, 13, 14, 15, 16 and 18.
- Do not compare with competitors using numbers. Use the register in `docs/project/competitive-evidence.md`.
- Show failures with the successes (row 9).

## Sources
Commit hashes and test counts above were taken from the sandbox runs and from GitHub CI on the dates in the repository history. Re-check before any external use.
