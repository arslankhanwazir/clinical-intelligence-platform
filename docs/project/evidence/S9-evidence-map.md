# S9 evidence map: what we can say in a presentation, and the proof for each claim

Rule: a claim goes in a presentation only if its status below is PROVEN. Anything marked NOT YET PROVEN is described as a plan, never as a result.

| # | Claim we may make | Status | Proof (commit / test / file) |
|---|---|---|---|
| 1 | The system stores each AI draft attempt as one linked, permanent record | PROVEN (merged) | PR #24, migration 0012, `tests/test_decision_run.py` |
| 2 | Records cannot be changed or deleted | PROVEN (SQLite and PostgreSQL) | `test_decision_run.py`, `test_draft_review.py::test_reviews_cannot_be_changed_or_deleted` |
| 3 | Each tenant sees only its own records | PROVEN on PostgreSQL 16 as a restricted role | `tests/test_postgres_rls.py` (cross-tenant checks for runs and reviews) |
| 4 | A clinician's accept, reject or edit is stored against the exact draft it reviewed | PROVEN in tests (pushed, not merged) | `feature/m12-review-event` `2ca6ffd`; `test_draft_review.py` |
| 5 | A review cannot be made on an abstained draft or twice | PROVEN in tests | `test_draft_review.py` |
| 6 | Unmatched patient data is kept out of the record and flagged | PROVEN in tests (pushed, not merged) | `feature/m12-context-flags` `cd78eb9`; `test_patient_context.py` quarantine test |
| 7 | The stored patient context has a reproducible fingerprint | PROVEN in tests (pushed) | `feature/m12-stored-context-fingerprint` `27be4d3`; `test_stored_context_fingerprint.py` |
| 8 | The AI draft is linked to the patient context fingerprint | NOT YET PROVEN | Blocked: needs a clinician to approve how stored data becomes rule inputs |
| 9 | The AI model passes the adversarial safety suite | NOT YET PROVEN | 7 of 9 pass; POS-CTRL-001 and ADV-INSUFF-001 fail with `llama3.2:1b` (`f52cda1`). Larger-model run pending |
| 10 | The backend unit and integration suite passes | PROVEN in sandbox | SQLite: 282 passed, 20 skipped (review branch). PostgreSQL restricted role: 51 passed |
| 11 | The frontend has all 12 routes redesigned | PROVEN in sandbox; owner acceptance pending | `feature/syntelio-v2-command-center` `a4b57eb`; Playwright 84/84 |
| 12 | The frontend CI passes on the current head | PROVEN on GitHub | CI green on `70b3be0` (secret scan, M11 validation, M10 QA) |
| 13 | The Attest button records a real review | NOT YET PROVEN in a live run | Code pushed (`70b3be0`). Needs a sign-in token and a running API |
| 14 | Users sign in with an enterprise identity provider (OIDC) | NOT BUILT | Keycloak not set up; the web app has manual token entry only |
| 15 | Customer-controlled deployment and a restore drill | NOT YET PROVEN on a target host | Scripts and tests exist; physical restore not done (plan item 25) |
| 16 | Patient-facing access history | NOT BUILT (design only) | ADR-0002, `docs/s8-patient-audit-adr` |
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
