# SYNTELIO / NORTHSTAR: Consolidated Audit Report and Fix Brief

**Repository:** https://github.com/arslankhanwazir/clinical-intelligence-platform
**Audited state:** `origin/main` at `d85ee8d` (595 commits, PR #39 merged), audited 9 Dec 2026
**Sources combined:** my own clone-and-run audit, the Antigravity audit, the ChatGPT audit, the five uploaded PDFs (milestone plan, engineering structure, frontend blueprint, and the 8 Dec remaining-work plan, which was uploaded twice)
**Status:** synthetic-data demonstrator. Not for clinical use.
**Version:** v2, includes the addendum (Section 12) from the owner's earlier Claude chat, which ended at the same commit `d85ee8d`.

> **How to use this file:** give it to Claude Code in the repo root and say: *"Read SYNTELIO_Consolidated_Audit_and_Fix_Brief.md. Do the tasks in Section 6 in order, one branch per task, and report evidence for each."* Section 1 holds the ground rules. Do not skip them.

---

## 1. Ground rules for whoever implements this

1. **Synthetic data only.** No real patient data, ever. Do not add clinical thresholds, rules, guideline text or diagnosis logic. Clinical content needs a clinician (gate X1).
2. **Frontend is additive.** The animated design is the approved baseline (ADR-0007). Reuse existing components, tokens, motion and layout. Do not restyle. Existing Playwright visual checks must stay green.
3. **Do not weaken safety checks to make tests pass.** Do not loosen the verifier, abstention logic, pass thresholds, RLS policies, or the author/approver separation rules.
4. **One branch and one PR per task**, targeting `main`. Each PR needs: what changed, tests added, command output proving green.
5. **Never touch secrets or `.env` files.** No real keys, tokens or tenant IDs in code, docs or tests.
6. **No EHR or chart write-back.** The model never writes to the database, and it never changes rule outputs.
7. **When a task says "DECISION REQUIRED", stop and ask the owner.** Do not choose silently.
8. **Mark every new document DRAFT** unless the owner signs it.
9. **Be honest in docs.** Never write "verified", "validated" or "approved" for something that was not run or signed.

---

## 2. What the project is

A two-part clinical decision-support demonstrator.

**NORTHSTAR API (`services/api/`)**: Python 3.13, FastAPI modular monolith, SQLAlchemy and Alembic (migrations 0001 to 0015), PostgreSQL 16 with row-level security.
- OIDC/JWKS RS256 verification, RBAC, tenant and site isolation.
- SHA-256 hash-chained append-only audit ledger.
- Synthetic patient context (JSON, CSV, FHIR R4 import), data-quality flags, unmatched-patient quarantine, stored-context fingerprint.
- Versioned deterministic rule-pack engine with hash-chained approval workflow.
- Evidence pipeline: PDF ingestion, checksums, rights and freshness gates, three-way separation of duties.
- AI gateway: local Ollama only, extractive claim verifier, abstention, append-only decision-run, review and finalisation records.
- Read-only FHIR R4 adapter.
- Linux deployment: systemd, NGINX, pgBackRest, release and rollback manager, restore verifier.

**SYNTELIO workspace (`web/`)**: Next.js 16.4.6, React 19.3.1, TypeScript, Tailwind v4, Motion 14.14.0, 12 routes, Playwright and axe tests.

Roughly 32,000 lines of code, 369 files, 118 docs.

---

## 3. Verified results

| Check | Result |
|---|---|
| Alembic 0001 to 0015 on SQLite | Applies cleanly |
| API tests (migrate, then `pytest services/api/tests -q`) | **295 passed, 20 skipped, 0 failed**. The 20 skips are PostgreSQL-only RLS and privilege tests; they run in CI against Postgres 16. |
| `ruff check`, `ruff format --check` (105 files), `mypy` (64 files) | All clean |
| `web`: `tsc --noEmit` | Clean |
| `web`: lint | Passed in the Antigravity run; my own `eslint` invocation failed on config, so it is not independently verified |
| Playwright (22 tests) | **Not run by me.** CI reportedly passes. |
| Repo visibility | **Public** (confirmed by anonymous clone) |

Note: running `pytest` without first running `alembic upgrade head` gives about 100 "no such table" errors. That is a setup step, not a bug. Use the CI recipe in Section 7.

---

## 4. Findings

### 4.1 The README and the 8 Dec plan are out of date

| Claim in README or plan | Reality |
|---|---|
| README: "web Attest control does not yet call finalise" | **False.** `encounter-workspace.tsx` calls `submitDraftFinalisation` after a review is recorded. |
| README: "10 screens" | 12 routes |
| README layout lists `evaluation/`, `infrastructure/`, `integrations/` | **Do not exist.** Real top level: `artifacts/ deploy/ docs/ services/ web/` |
| README: model failures "being remediated" | The readiness checklist now treats the `llama3.2:1b` 7 of 9 result as an accepted, deferred limitation |
| Plan: work is not on main | PRs #24 to #39 are merged. M6, M7, M8, M9 and the SYNTELIO line are all on main. |
| Plan E1 (Attest wired) | **Done** |
| Plan E2 (four `alert()` calls) | **Done**. No `alert(`, `confirm(` or `prompt(` in `web/src`. Covered by `m9-e2-inline-notices.spec.ts`. |
| Plan E4 (model digest) | **Done** for successful runs. Migration 0015, `providers.py`, `test_model_digest.py`. **Bug on rejected runs, see 4.3.** |
| Plan E5 (separation of duties on evidence) | **Done and tested.** Approval refused for author, rights reviewer or submitter. |
| Plan E6 and E7 (pilot drafts, threat/hazard refresh) | **Present**, all DRAFT. Hazard ratings intentionally blank. |
| ADR-0007 "PROPOSED" | ACCEPTED, but the header still contains the leftover "owner to accept or reject" instruction text |

### 4.2 The ChatGPT report is stale

It described a snapshot from about 28 to 30 Nov: 26 commits, M6 to M8 as open PRs, M9 not integrated, a stale `{facts, query}` frontend contract. None of that is true now. Do not use it for status. Its framing is still good: a passing test is not clinical validation, a document hash is not a licence, a stored review event is not clinician authorization.

### 4.3 Real defects found in the code (fix these)

| ID | Defect | Where | Severity |
|---|---|---|---|
| D1 | **Four screens never pass `auth`**, so they always show synthetic data even when signed in. `command-center.tsx` calls `getAiGatewayStatus()` (health call is public), `evidence-library.tsx` calls `fetchEvidenceSources()`, `rule-packs-workspace.tsx` calls `fetchRulePacks()`, `audit-explorer.tsx` calls `fetchAuditEvents()`, all with no argument. The fetchers accept `auth?` and return fixtures when it is absent. | `web/src/components/*`, `web/src/lib/api-client.ts` (~lines 595 to 700) | High |
| D2 | **Silent fallback to synthetic data on any error.** Every fetcher catches all errors and returns fixtures. A signed-in user whose API call fails sees fake data with no error. The blueprint requires explicit error states. | `api-client.ts` fetchers | High |
| D3 | **Audit-explorer hash-chain check is backwards for live data.** `linkage()` assumes oldest-first and requires `events[0].previous_hash` to be all zeros. The backend returns `occurred_at DESC` (newest first). A healthy ledger can display as broken. | `audit-explorer.tsx` lines ~14 to 21; `routes/audit.py` line ~23 | High (trust) |
| D4 | **`model_digest` is not recorded on rejected runs.** The `model_output_invalid` and `verifier_rejected_output` branches call `_record_draft_audit(...)` without `model_digest=model_digest`, although the digest was already fetched. Only the success path (~line 396) passes it. | `services/api/app/api/routes/ai.py` (~lines 316 to 372) | Medium |
| D5 | **Encounter workspace always requests `SYNTH-CASE-001`** regardless of the `encounterId` in the URL. The backend schema only accepts `SYNTH-` case IDs and the UI hardcodes one. | `encounter-workspace.tsx` ~line 68; `api-client.ts` ~lines 79, 308; `ai_gateway/schemas.py` lines ~16 and ~36 | Medium |
| D6 | **Hardcoded "Not run (Demonstration mode)"** in the Output Verification panel, shown even for live API responses. | `encounter-workspace.tsx` ~line 640 | Medium |
| D7 | **E3 step-up is not implemented.** `/finalise` uses `require_roles("clinician")`. The only protection is the global privileged-`acr` check (`oidc_privileged_acr_values`, default `["2"]`) that applies to every protected route. No distinct step-up level, no `403 step_up_required`, no UI handling. | `routes/ai.py` ~line 535; `core/authorization.py`; `db/dependencies.py` | Medium (decision) |
| D8 | **Edit finalises automatically.** `recordLive()` finalises whenever the decision is not "rejected", so both Accept and Edit finalise in one click. The blueprint says only "Accept & Attest" finalises. The backend allows finalising after accepted or edited reviews. | `encounter-workspace.tsx` ~lines 88 to 117 and 147 | Medium (decision) |
| D9 | **Seven screens never call the API:** patient directory, patient profile, encounters list, review queue, integrations center, evaluation console, administration. `api-client.ts` has no client for the backend patient and timeline endpoints. | `web/src/components/*`, `routes/patient_context.py` | Medium (expected for a demonstrator, but must be labelled) |

### 4.4 Blueprint milestones against the repo

| ID | Milestone | Status |
|---|---|---|
| M0 | Foundation | Partial. Repo is public, there is no LICENSE, and the IP check (X5) is unverified. |
| M1 | Charter | Drafts done. No clinician or owner sign-off, no real clinic walkthrough. |
| M2 | Clinical and regulatory scope | Templates done. No clinician, counsel or DRAP engagement. Hazard ratings blank. **Blocked.** |
| M3 | Architecture and security design | Done as draft. ADR-0006 still PROPOSED (needs counsel). |
| M4 | Secure foundation | Done except E3 and a live Keycloak realm and PKCE login. |
| M5 | Patient context and FHIR | Done on synthetic data. Fingerprint-to-draft link (E8) blocked on clinician. |
| M6 | Rule pack | Engine done. **No clinician-approved rules, by design.** |
| M7 | Evidence library | Pipeline done on synthetic `ZZ` fixtures. No licensed guidelines. |
| M8 | AI and verifier | Done. Model quality weak: `llama3.2:1b` passes 7 of 9, failing `POS-CTRL-001` and `ADV-INSUFF-001`. `llama3.2:3b` not run. |
| M9 | Frontend | Visually done, but see D1 to D9. |
| M10 | Clinical evaluation and security QA | Automated QA in CI. No independent pen test, no clinician-adjudicated benchmark. Corpora are small (7 injection cases, 10 benchmark cases). |
| M11 | Deployment | Scripts and CI done. No physical restore drill, no target-hardware benchmark. |
| M12 | Pilot readiness | Drafts only. Nothing signed. |
| M13 | Pilot | Blocked by X1 to X6. |

### 4.5 Differences from the blueprints (acceptable, but document them)

- Three.js was replaced by a custom WebGL shader (`SyntelioArtifact`). Recharts and TanStack Table were replaced by custom SVG and HTML.
- No `services/worker/`. No CDS Hooks backend (UI cards only). Break-glass is a disabled spec tab only.
- No evidence of the Figma, Make, Motion, Dev Mode or MCP workflow in the repo.
- No Keycloak service and no frontend OIDC PKCE flow. The UI uses manual token paste, in memory only.
- The repo layout differs from blueprint 02 (see 4.1).

---

## 5. What I could NOT verify

- Playwright and visual tests (not run by me).
- PostgreSQL RLS tests (skipped locally, rely on CI).
- Live GitHub PR list: GitHub rate-limited me. Antigravity reports 5 open PRs (#14, #16, #17, #20, #23), with #17, #20 and #23 having zero diff against `main`. **Re-check before closing.**
- Whether branch protection on `main` is active.
- The `eslint` result.
- The quality of the verifier's logic (only that it exists and is tested).
- Whether the two failing S5 cases are safety-relevant.

---

## 6. Task list for the implementer (do in this order)

Each task: **Where / What / Acceptance.** Run the checks in Section 7 before each PR.

### T1. Pass `auth` into the four screens and replace the silent fallback (D1, D2)
- **Where:** `web/src/components/{command-center,evidence-library,rule-packs-workspace,audit-explorer}.tsx`, `web/src/lib/api-client.ts`, `web/src/lib/session-context.tsx`
- **What:**
  - In each component, call `const { auth } = useSessionAuth();` (hook already exists, returns `{ auth | null }`) and pass `auth ?? undefined` into the fetcher. Add `auth` to the `useEffect` dependency array so data reloads on sign-in and sign-out.
  - Change fetchers so behaviour is explicit:
    - no `auth` or API not configured, return fixtures **and flag them** (return `{ data, source: "synthetic" }` or equivalent) and show a visible "synthetic fixture" label using the existing pill or notice style;
    - `auth` present and request fails, **do not return fixtures**. Surface an error and show the existing inline notice style, with retry.
  - Keep `fetchHealthStatus()` public.
- **Acceptance:** signed-in with a failing API shows an inline error, not fake data. Signed-out shows fixtures with a clear label. Add Playwright cases for both states (mock the API with `page.route`). Existing visual checks stay green.

### T2. Fix audit-explorer chain linkage (D3)
- **Where:** `web/src/components/audit-explorer.tsx` (`linkage()`), reading `services/api/app/api/routes/audit.py`
- **What:** the API returns newest-first. For row `i` in a newest-first list, `events[i].event_hash` must equal `events[i-1].previous_hash` for `i > 0`. Only check the genesis value (`/^0+$/` on `previous_hash`) on the **oldest** row, and only when that row is really the oldest event (check whether the endpoint is paginated or limited; if it returns a window, skip the genesis check and say "window only"). Also reconcile the chain strip display order with the table order.
- **Acceptance:** unit or Playwright test with a 3-event newest-first fixture passes. A fixture with a tampered `previous_hash` shows a break. Keep the existing comment that this compares stored hashes and does not recompute SHA-256, and make the UI wording match.

### T3. Record `model_digest` on rejected runs (D4)
- **Where:** `services/api/app/api/routes/ai.py` (the `model_output_invalid` and `verifier_rejected_output` branches)
- **What:** pass `model_digest=model_digest` in both `_record_draft_audit(...)` calls.
- **Acceptance:** extend `services/api/tests/test_model_digest.py` with two tests (invalid schema output, verifier-rejected output) asserting the stored `decision_runs.model_digest` is set. Full API suite green.

### T4. Make the encounter workspace honest (D5, D6)
- **Where:** `web/src/components/encounter-workspace.tsx`
- **What:**
  - Replace the hardcoded `"Not run (Demonstration mode)"` with a value derived from `aiDraft` (`aiDraft.verification.status`, reason codes, `aiDraft.model`). Show "Simulated fixture" only when `aiDraft.is_synthetic_fixture` is true.
  - The backend accepts only fixed `SYNTH-` cases. **Do not expand the backend.** Show a visible note that the live draft is generated from the fixed synthetic case regardless of the selected encounter, using the existing notice style.
- **Acceptance:** live-mocked response shows real verification fields; fixture mode still shows the simulated label. Playwright updated. Visuals unchanged.

### T5. E3: step-up authentication on finalise (D7) **DECISION REQUIRED**
Ask the owner which option:
- **A.** Accept the existing global privileged-`acr` gate as sufficient. Document that in `PRODUCTION-READINESS-CHECKLIST.md` and `docs/security/m3-roles-permissions.md`. No code change.
- **B (matches the original plan).** Add a distinct step-up level:
  - Add setting `oidc_finalise_step_up_acr_values` in `core/config.py`. Default to the privileged list so existing tests keep passing. In production the validator must require an explicit verified value (same pattern as `oidc_privileged_acr_values`).
  - In `finalise_ai_draft` (`routes/ai.py`), after role check, refuse with `403` and `detail="step_up_required"` if `principal.acr` is not in that list.
  - UI: handle that response in `recordLive()` with an inline notice ("Stronger authentication is required to finalise"). No PKCE flow exists yet, so do not fake one.
  - Tests: low `acr` gives 403 `step_up_required`; high `acr` gives 201; missing `acr` claim gives 403; review is still recorded when finalise is refused.
- The owner must supply the real `acr` value from Keycloak. Do not invent one.

### T6. Edit versus Attest behaviour (D8) **DECISION REQUIRED**
Blueprint says only "Accept & Attest" finalises. Options:
- **A.** Keep the current behaviour (accept and edit both finalise). Document it.
- **B.** Edit records the review only, and a separate explicit Attest action finalises. Update `recordLive()`, add an Attest control using existing components, update tests.
The backend already supports finalising after either review type, so no backend change is needed for B.

### T7. Wire patient and timeline reads, and label fixture screens (D9)
- **Where:** `web/src/lib/api-client.ts`, `web/src/components/{patient-directory,patient-profile,encounter-list,review-queue}.tsx`, backend `services/api/app/api/routes/patient_context.py`
- **What:** read the route file first and use the real paths. Add `fetchPatient(auth, id)` and `fetchPatientTimeline(auth, id)`. Use them in the patient screens when signed in, with the same explicit fixture or error behaviour as T1. For screens with no backend yet (integrations, evaluation, administration, review queue), add a visible "synthetic fixture" label.
- **Acceptance:** tests for signed-in, signed-out and error states. No restyling.

### T8. Triage the two failing model scenarios (S5)
- **Where:** `docs/project/evidence/S5-model-run-report.md`, `services/api/app/ai_gateway/adversarial_eval.py`, `artifacts/m12-ollama-adversarial-llama3.2-1b.json`
- **What:** document **why** `POS-CTRL-001` and `ADV-INSUFF-001` fail and whether each is safety-relevant (hallucinated citation, missed abstention, or a benign miss). Do **not** change scoring, verifier or thresholds to make them pass. Leave the severity rating for the clinician. The run on `llama3.2:3b` is an owner action (O4).

### T9. README and docs corrections (Section 4.1)
- Update `README.md`: status table (finalise wired, E4 done, E1 and E2 done), 12 routes, correct repo layout (`deploy/linux/`, `services/api/demo/`, `services/api/app/integrations/fhir/`), S7b timing evidence, the defects in D1 to D9 as known gaps.
- Remove the leftover instruction text from the ADR-0007 `Status:` line.
- Update `PRODUCTION-READINESS-CHECKLIST.md` and `S9-evidence-map.md` to match.

### T10. Repository hygiene
- Re-check the live PR list. Close PRs only after confirming zero diff against `main` (Antigravity reports #17, #20, #23). Review #14 and #16 (29 Nov docs) before closing.
- Triage `origin/feature/m9-frontend-workspace`: last commit 30 Nov, off an older history, and its diff against `main` deletes about 15k lines of `web/`. It looks superseded by the SYNTELIO line, but confirm and record the decision before deleting.
- Delete merged remote branches (about 50 remote branches exist). Keep any branch with unmerged work, such as the local `work/s5-prompt-v1.2`, until the owner decides.
- Add a `LICENSE` file or a deliberate "all rights reserved" notice. **DECISION REQUIRED**, tied to O1.
- Make sure CI runs the web lint step.

### T11. Add the missing safety regression tests
- E5: add an explicit test that a second reviewer **can** approve after a different submitter, if not already covered.
- Add tests proving no code path calls an EHR or chart write-back.

---

## 7. Commands the implementer must run

**API (replicates CI):**
```
cd <repo>
python -m venv .venv && . .venv/bin/activate
pip install -r services/api/requirements-dev.txt
export PYTHONPATH=services/api APP_ENV=test \
  DATABASE_URL=sqlite:///./tmp_test.sqlite3 API_RATE_LIMIT_REQUESTS_PER_MINUTE=10000
python -m alembic -c services/api/alembic.ini upgrade head
python -m pytest services/api/tests -q          # expect 295+ passed, 20 skipped
cd services/api && python -m ruff format --check app tests \
  && python -m ruff check app tests \
  && python -m mypy app --config-file pyproject.toml
rm -f tmp_test.sqlite3
```
**Web:**
```
cd web && npm ci
npm run typecheck && npm run lint
npx playwright test          # includes the visual and a11y checks
```
PostgreSQL RLS tests need a real Postgres 16 (see `.github/workflows/api-ci.yml`) and cannot be proven locally on SQLite.

---

## 8. Owner actions (Claude cannot do these)

| ID | Action |
|---|---|
| O1 | **Make the repo Private**, or knowingly keep it public with a license. It is public today. The m0-closeout doc calls public a temporary exception for inspection. |
| O2 | Confirm branch protection on `main` is active and requires reviews and passing CI. |
| O3 | Decide T5 (step-up) and T6 (Edit versus Attest). Supply the real Keycloak `acr` value. |
| O4 | Run `llama3.2:3b`, report results, supply the digest. |
| O5 | Physical restore drill on a clean Linux host, recording RTO and RPO (`docs/operations/08-restore-drill-runbook.md`). |
| O6 | Performance benchmark on the real target PC (`docs/operations/09-target-pc-measurement-runbook.md`). |
| O7 | Approve closing the PRs and deleting the branches listed in T10. |

## 9. External gates (outside engineering, longest lead time)

| ID | Gate | Status |
|---|---|---|
| X1 | Clinical safety reviewer; clinician-signed intended use, rules, sources. **Unlocks M2, M6, M7, E8 and the clinical benchmark.** | Not met |
| X2 | Pakistan counsel and DRAP route; counsel review of ADR-0006 | Not met |
| X3 | Clinic sponsor and ethics determination | Not met |
| X4 | Independent penetration test and clinician-adjudicated benchmark with reviewer thresholds | Not met |
| X5 | Employment and IP check so independence gate G0 can be marked met | Unverified |
| X6 | M12 pilot readiness and go/no-go | Not started |

Nothing clinical starts until X1 is met. E8 (linking the context fingerprint to drafts) stays blocked until then. Start X1 and X5 now.

---

## 10. Release gates (from the blueprint)

| Gate | Status |
|---|---|
| G0 Independence | Not met (repo public, X5 unverified) |
| G1 Intended use | Not met (no clinician sign-off) |
| G2 Security foundation | Close. E3 and a live Keycloak realm remain; RLS and audit are in place. |
| G3 Synthetic functional validation | Partial (2 failing model cases; E8 blocked) |
| G4 Safety and security assessment | Not met |
| G5 Deployment validation | Not met (no physical drill or benchmark) |
| G6 Pilot authorization | Not met |

---

## 11. What this repo does not claim and must never claim

No clinical validity, certification, regulator approval, SOC 2 or ISO 27001, or production readiness. A passing API test is not clinical validation. A stored review event is not clinician authorization. An evidence hash is not a licence. A working model gateway is not clinical accuracy.

---

## 12. Addendum: what the owner's earlier Claude chat did, and what it got wrong

That chat (ending at `d85ee8d`, after PRs #35 to #39) did useful release work: it merged the frontend line into `main` (#35), accepted ADR-0007 (#36), added the readiness checklist (#37), the restore-drill, measurement and E8 documents (#38), and the target-PC measurement evidence (#39). It also correctly refused to record S5 as 9 of 9. **Keep all of that.** But it concluded "software complete, nothing left to build". That is wrong.

### 12.1 Corrections to its conclusions

| It said | Reality |
|---|---|
| "Software work is finished; nothing more to build" | **False.** Defects D1 to D9 (Section 4.3) were not found by that chat. The UI still shows synthetic data when signed in, the audit chain display is backwards, and rejected runs lack the model digest. |
| E3 "already built and enforced; the plan's gap was wrong" | **Overstated.** Only the global privileged-`acr` check exists. There is no distinct step-up level and no `403 step_up_required` on finalise. Treat E3 as open pending the owner's decision (T5). |
| "Digest check passes" | It proved only that the provider *reads* the digest from Ollama. It did not prove storage on rejected runs, which is the real bug (D4). |
| "Merge blocked, turn the ruleset off, merge, turn it on again" | A workaround for a real design flaw (12.2). The owner must **confirm the `main` ruleset is Active today**. If they forgot step 3, `main` is unprotected. |
| E5 "already built" | **Correct.** Verified in code and tests. |
| E1, E2, E4, E6, E7 done | **Correct** (with the D4 caveat on E4). |
| S5: record 7 of 9 as an accepted, deferred limitation | **Correct and honest.** Keep it. |

### 12.2 New finding: the required status checks can never pass on docs-only PRs

`.github/workflows/api-ci.yml` has a `paths:` filter (`services/api/**`, the workflow file, `.env.example`) on both `pull_request` and `push`. A documentation-only PR therefore never triggers the three required checks (`quality-checks`, `sqlite-tests`, `postgres-security-tests`). The ruleset waits forever on "Expected - Waiting for status to be reported", which pushed the owner into disabling protection to merge. This is why PRs #37 to #39 needed that workaround.

### 12.3 Other open items from that chat

- **v1.2 prompt experiment failed.** On `llama3.2:1b` it scored **0 of 9**, all schema failures. The branch `work/s5-prompt-v1.2` (commit `0211ab0`) must **never be merged**. Record it as a failed, reverted attempt.
- **The owner's S5 accepted-limitation note was drafted in chat but never committed** as its own file. The readiness checklist records S5 as 7 of 9 and lists "Accept the S5 limitation record" as OPEN (owner decision).
- **Measurement evidence note (`S7b`) still has blank fields:** CPU and OS from `systeminfo`, and the owner's acceptable time limit. The owner hit a message limit just before running `systeminfo`.
- **`web/next-env.d.ts` is tracked in git but regenerated by Next.js**, so every checkout shows `M web/next-env.d.ts`. It is not in `.gitignore`.
- **The owner's local checkout** is on branch `docs/measurement-evidence` with that modified file. Local `work/s5-revert` and `work/s5-prompt-v1.2` branches also exist.
- **Hugging Face or Gemini as a test model:** correctly declined. The plan forbids sending prompts to unapproved providers, and a result would not close S5 for the local model. Only proceed if the owner writes a decision record allowing synthetic-only comparison.
- **Hostile tone from the owner is not a requirement.** The only valid requirement is the honest one: no false 9 of 9.

### 12.4 Additional tasks (continue numbering from Section 6)

**T12. Fix the required-checks problem (12.2).**
- **Where:** `.github/workflows/api-ci.yml`, and the `main` ruleset in GitHub.
- **What:** remove the `paths:` filters from the `pull_request` trigger so the three jobs always report (cost: CI runs on doc PRs). Alternative: keep path filters and add a tiny always-running job (for example `ci-gate`) that is the only required check, using `dorny/paths-filter` or similar to skip heavy jobs while still reporting success. Then update the ruleset's required checks to match. Do not disable the ruleset to merge.
- **Acceptance:** a docs-only PR shows all required checks as passed, without touching the ruleset.

**T13. Verify and re-enable branch protection (owner confirms).**
- Settings, Rules, `main`: Enforcement **Active**, pull request required, force-push blocked, required checks match the real job names.

**T14. Record the S5 limitation as a file.**
- **Where:** `docs/project/evidence/S5-accepted-limitation.md`
- **What:** current result 7 of 9 (`llama3.2:1b`, digest `baf6a787...`, prompt v1.0, 3 stable runs), the two open failures named, all safety scenarios passing, the failed v1.2 attempt (0 of 9, reverted, not used), and "deferred until a larger local model or better hardware is available. Not fixed." Link it from the readiness checklist. Do **not** write "9/9", "passed" or "closed" for S5.

**T15. Fix the `next-env.d.ts` churn.**
- `git rm --cached web/next-env.d.ts` and add `next-env.d.ts` to `web/.gitignore` (Next regenerates it). Confirm `npm run typecheck` and the build still pass in CI.

**T16. Complete the S7b measurement note.**
- Owner supplies `systeminfo` (OS name and version, system type, processor, total physical memory) and their acceptable time limit. Claude fills the blanks in `docs/project/evidence/S7b-target-pc-measurement-evidence.md` and compares the measured medians against the limit. Do not invent either value.

### 12.5 Recommended execution order (all tasks)

1. **T12, then T13:** fix CI gating, then re-enable and verify protection. This removes the need to ever disable the ruleset again.
2. **T3:** model digest on rejected runs (small, backend, easy to prove).
3. **T2:** audit-explorer ordering fix.
4. **T1, then T4:** auth wiring and honest error states, then the encounter workspace truthfulness fix.
5. **T5 and T6** after the owner decides.
6. **T7:** patient and timeline reads, fixture labels.
7. **T8, T14, T9, T15, T16, T10, T11:** documentation, hygiene and the remaining tests.
8. **Owner actions and external gates** run in parallel (Sections 8 and 9). Start X1 (clinician) and X5 (IP check) immediately, because they have the longest lead time and gate everything clinical.

### 12.6 Definition of "finished" for the software side

Do not say "software complete" until: D1 to D9 are fixed or consciously accepted in writing, T12 and T13 are done, README and checklist match the code, CI is green on `main`, and the open items in Section 5 have been re-verified. After that the honest status is: *synthetic demonstrator, engineering complete, blocked on clinical, legal, security and hardware gates.*
