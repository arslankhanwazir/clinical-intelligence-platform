# Production readiness checklist (8 Dec 2026)

Status key: **DONE** = verified in the repository or CI. **OPEN** = engineering can still do it. **BLOCKED-OWNER** = needs the owner's machine, host or decision. **BLOCKED-EXTERNAL** = needs an outside person or authority. **NOT CLAIMED** = must not be stated as true.

This checklist does not authorise clinical use. Production with patients needs every gate in section 2 to pass with written approval.

## 1. Engineering status

| # | Item | Status | Evidence |
|---|---|---|---|
| 1.1 | Frontend, 12 routes, visuals approved by owner | DONE | `main` at d02dc9c; visual markers present |
| 1.2 | Decision record per AI run, append-only, tenant-scoped | DONE | PR #24, #25; `tests/test_decision_run.py`; `tests/test_postgres_rls.py` |
| 1.3 | Clinician review recorded per draft, one per run | DONE | PR #25; `tests/test_draft_review.py` |
| 1.4 | Finalise refused without clinician acceptance | DONE | PR #29; `tests/test_draft_finalisation.py` |
| 1.5 | Privileged clinical routes require approved MFA level | DONE (code and tests) | `db/dependencies.py`; `tests/test_authorization.py`. Live identity provider not tested. |
| 1.6 | Unmatched patient data quarantined and flagged | DONE | PR #25; `tests/test_patient_context.py` |
| 1.7 | Stored-context fingerprint | DONE (stored half only) | PR #25 |
| 1.8 | Fingerprint linked to AI drafts | BLOCKED-EXTERNAL | Needs a clinician to approve input mapping |
| 1.9 | Model digest recorded per run | DONE (code). Live check OPEN. | PR #32; `tests/test_model_digest.py`. Owner must run one draft to confirm. |
| 1.10 | Evidence-source approval separated from author and submitter | DONE | `api/routes/evidence.py` |
| 1.11 | Browser pop-ups replaced with in-page notices | DONE | PR #31; `tests/m9-e2-inline-notices.spec.ts` |
| 1.12 | Keyboard and reduced-motion checks in CI | DONE | PR #28 |
| 1.13 | Backend tests, migrations, lint, types in CI | DONE | Last CI run on PR #35: 16 of 16 checks passed |
| 1.14 | Pilot documents, all marked DRAFT | DONE (drafts only) | PR #33; `docs/operations/` |
| 1.15 | Threat model and hazard register refreshed, no ratings assigned | DONE (refresh only) | PR #34. Ratings BLOCKED-EXTERNAL. |
| 1.16 | Local model passes the adversarial suite | NOT CLAIMED | 7 of 9 on llama3.2:1b. Accepted limitation, deferred; see [S5-accepted-limitation.md](evidence/S5-accepted-limitation.md). |
| 1.17 | Independent security review and penetration test | BLOCKED-EXTERNAL | Not commissioned |

## 2. Release gates (from the milestone plan)

| Gate | Requirement | Status |
|---|---|---|
| G0 Independence | IP, employment and contributor checks; private repository | BLOCKED-OWNER (repository still public; IP check not seen) |
| G1 Intended use | Clinician-approved use case, exclusions, sources, safety reviewer | BLOCKED-EXTERNAL |
| G2 Security foundation | OIDC and MFA live, least privilege, tenant isolation, audit, backups | Partly DONE in code. Live identity provider and backups on target host: BLOCKED-OWNER |
| G3 Synthetic functional validation | Reproducible synthetic cases through the full path | DONE for synthetic data (CI) |
| G4 Safety and security assessment | Clinician benchmark, hazard analysis, pen test, accessibility review | BLOCKED-EXTERNAL; model suite 7 of 9 (see 1.16) |
| G5 Deployment validation | Target hardware benchmark, restore drill, incident response, SOPs | BLOCKED-OWNER (no physical restore drill; no hardware benchmark) |
| G6 Pilot authorisation | Written clinical, institutional, legal and regulatory permission | BLOCKED-EXTERNAL |

## 3. Owner actions

| # | Action | Status |
|---|---|---|
| O1 | Make the repository private | OPEN (postponed by owner) |
| O2 | Confirm branch protection on `main` | Rule created; owner to confirm it is active |
| O3 | Live digest check: one draft against local Ollama | OPEN |
| O4 | Restore drill on a clean Linux host, with RTO and RPO recorded | OPEN |
| O5 | Performance benchmark on target hardware | OPEN |
| O6 | Re-run the adversarial suite on a larger local model | OPEN (needs better hardware) |
| O7 | Accept the S5 limitation record | OPEN (owner decision) — see [S5-accepted-limitation.md](evidence/S5-accepted-limitation.md) |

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
