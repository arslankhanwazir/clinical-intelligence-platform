# M6 acceptance checklist — deterministic clinical rule pack

**Blueprint:** `01_clinical_intelligence_milestone_plan.pdf`, M6 (Weeks 7-9).  
**Current state:** Synthetic engineering workflow implemented in PR #15; the plan's clinician-signed rule-pack acceptance remains blocked.  
**Last updated:** 30 November 2026.  
**Data boundary:** Synthetic fixtures only. No PHI or live clinical use.

## M6 target from the approved plan

Build a deterministic, versioned rule pack for the proposed adult primary-care hypertension follow-up workflow. The eventual pack must encode only clinician-approved guideline logic, including applicability, exclusions, units and missing-data behaviour. Each result must record the rule version, source and effective date. The LLM must not create, edit or override deterministic rule outputs.

## Engineering implementation in PR #15

- [x] Versioned Pydantic metadata envelope and lifecycle states for draft, in-review, approved and retired packs.
- [x] Jurisdiction, pathway, evidence source/version/locator and rights-state metadata.
- [x] Effective-date validation and canonical SHA-256 manifest identity.
- [x] Approval metadata shape and pathway-scope check. This is not credential, signature or authority verification.
- [x] Required-input presence and declared value-type checks.
- [x] Quality-flag abstention for stale/conflicting/unusable required values.
- [x] Exact-unit contract with required unit path and explicit allow-list; no conversion or clinical interpretation.
- [x] Unit-bearing inputs must be finite numeric values; booleans, strings, NaN and infinity are rejected.
- [x] Generic typed applicability/exclusion evaluator supports equality, membership and numeric comparisons and returns `applicable`, `not_applicable`, `excluded`, `blocked` or `not_evaluable`; this is generic predicate machinery, not clinical logic.
- [x] Every expression over a unit-bearing input must bind one exact declared `unit_token`; missing, mismatched or quality-flagged units abstain and are never converted.
- [x] Evaluator result explicitly states `clinical_rule_logic_executed=false` and `clinical_recommendation_generated=false`.
- [x] Immutable `rule_pack_versions` persistence with tenant-scoped unique pack/version.
- [x] PostgreSQL ENABLE/FORCE RLS with tenant policy; restricted app role has SELECT/INSERT only.
- [x] Database triggers reject update/delete; version changes require a new immutable row.
- [x] Draft-only repository method writes the manifest and audit event in one transaction.
- [x] Secured registry API lists and registers drafts; tenant-level reviewer/admin role is required with existing privileged-role MFA assurance.
- [x] API rejects approved/non-draft submissions; duplicate version conflicts and denied actions are audited.
- [x] Workflow API supports submit, reviewer-only approve/reject, activation, replacement, rollback, retirement and ordered history; no clinical evaluation endpoint is exposed.
- [x] GitHub Actions passed on code head `46c076587ca185b88d6af10a8ac2959238478b7d`: Ruff format/lint, Mypy, pip-audit; SQLite (102 passed, 9 skipped); PostgreSQL restricted-role/RLS (111 passed); Gitleaks. API CI run: `46293596699`; secret scan run: `46293596691`.

## Still required before M6 can be accepted

### Clinical scope and authority

- [ ] M1 intended-use, population, setting, user roles, workflow and exclusions approved by a qualified clinical reviewer.
- [ ] M2 source set approved for the exact Pakistan-jurisdiction use and workflow.
- [ ] Each source's precise version, effective date, selected sections and commercial-use rights documented.
- [ ] Named clinical rule owner/reviewer and approval authority established.
- [ ] Approval evidence tied to the exact immutable rule-pack hash and verified using a trusted process; metadata fields alone are insufficient.

### Clinical rule specification

- [ ] Rule-by-rule specification written from approved sources, with exact source section/page references.
- [ ] Applicability and exclusion logic documented and approved.
- [ ] Required inputs, data types, units and allowable conversions documented and approved.
- [ ] Missing, stale, conflicting, implausible, unmapped and excluded-data behaviour documented and approved.
- [ ] Boundary values, exception cases and output wording specified by the clinical reviewer.
- [ ] No diagnosis, medication/titration, triage or treatment outputs outside the approved intended use.

### Deterministic implementation and verification

- [ ] Only the signed specification translated into executable typed deterministic Python rules.
- [x] Generic rule-condition results carry the exact rule-pack ID/version/manifest hash, effective date window and evaluation date.
- [x] Result provenance includes the exact source versions/locators, rule-pack hash and canonical input-snapshot fingerprint; raw values are not echoed.
- [ ] Unit handling and any approved conversions tested against clinician-approved mappings; no implicit conversions.
- [ ] Unit, boundary, exclusion, missing-data and conflict cases have independent expected outputs signed off by the clinical reviewer.
- [ ] LLM is technically unable to alter the deterministic rule result.
- [x] Software transitions for submission, independent review, activation, replacement, rollback and retirement are tested with immutable history and audit. **External clinician credential/signature verification and source-rights proof remain open.**
- [ ] No unresolved M6 acceptance defects.

## Current release decision

**M6 is not yet clinically complete and no clinical rule pack is active.** PR #15 now provides the technical registry, neutral input gate, generic synthetic evaluator, result/source lineage and governed reviewer lifecycle. The workflow records approval evidence references but does not verify clinician credentials, signatures or source licences. No hypertension thresholds or patient-care decisions exist. The PR is open and unmerged; `main` remains unchanged. M6 acceptance still requires M1/M2 intended-use, licensed sources, qualified clinical approval and independently adjudicated expected outputs.

Do not convert pending checklist items into inferred approvals. If source rights, intended-use authority, rule meaning, units or expected outputs are unknown, retain the blocked/not-evaluable state.

 
## Additional fail-closed hardening — 2026-11-29

- [x] Draft persistence rejects client-supplied approval records. An authenticated caller cannot self-assert that a clinician has signed off through this registration API.
- [x] Draft persistence rejects client-supplied `rights_state=cleared`; new source metadata remains `unreviewed` until a separate trusted review/verification process exists.
- [x] API tests verify both rejected attempts create no draft row and produce a denial audit event.
- [x] Repository unit tests cover the same restrictions.

**Latest verified code head:** `dfeba6b5c87de9933717c220b241e974f18a4648` (29 November 2026).  
**Latest CI:** API run `46295398056` passed; SQLite 106 passed / 9 skipped; PostgreSQL restricted-role/RLS 115 passed; Ruff format/lint, Mypy and pip-audit passed. Gitleaks run `46295398070` passed.

This closes an important trust gap in the metadata-only draft registry. It does not implement external identity/credential verification, a clinician approval signature workflow or a source licence validation service. Those remain blocked pending M1/M2 external approvals. All M6 clinical exit items above remain required.

 
## Reproducible synthetic engineering demonstration — 2026-11-29

- [x] Added a separate demo-only runner at `services/api/demo/m6_synthetic_demo.py`.
- [x] Added nine declared non-clinical scenarios: match, non-match, exclusion, missing required field, quality-flag abstention, exact unit-token match, different allowed unit token, missing unit and wrong numeric type.
- [x] Runner records pack ID/version/hash, per-case input fingerprint, expected and actual neutral status, result digest and explicit no-clinical-logic/no-recommendation flags.
- [x] Report omits submitted values; repeat runs are deterministic.
- [x] Pytest verifies all nine declared synthetic cases and the non-echo/determinism contract.
- [x] Demo metadata is in-memory only and is never submitted to or persisted by the draft registry.

**Latest verified code head:** `5dbd7128442eab0aedf8f085fc96fdbb5d59859e`.  
**Latest CI:** run `46296768231` passed; SQLite 109 passed / 9 skipped; PostgreSQL restricted-role/RLS 118 passed; Ruff format/lint, Mypy and pip-audit passed. Gitleaks run `46296768110` passed.

This completes the current generic, synthetic M6 engineering demonstration slice only. The clinical M6 exit criteria remain outstanding: no actual hypertension rules, clinical expected outputs, reviewer-signed unit conversions, verified approval workflow or clinical acceptance.

## Reproducible result lineage hardening - 30 November 2026

- [x] Neutral rule-condition results now include the exact pack ID, version and SHA-256 manifest digest.
- [x] Results include the pack effective-from/effective-to window and the evaluation date.
- [x] Results carry source ID, exact source version, jurisdiction, locator and rights-state metadata.
- [x] Results include a SHA-256 fingerprint of the exact canonical JSON input snapshot; raw input values are not returned by the result.
- [x] Non-object or non-canonicalizable contexts abstain as `not_evaluable`; no `repr()`/string fallback is used.
- [x] The synthetic M6 report reuses the evaluator-owned fingerprint and verifies result/source/date lineage for all nine cases.
- [x] Added tests for source/version/effective-date lineage, stable and changed input fingerprints, and malformed-context abstention.

**Important scope boundary:** these remain generic synthetic condition results. There is no clinical rule execution, no patient-value persistence, no clinical evaluation API and no real clinician/source approval. The fingerprint is a development reproducibility digest, not a privacy control for future PHI.

**Verification note - 30 November 2026:** the result-lineage evaluator and its new tests were committed after the last recorded passing Actions run. A new Actions result for these latest commits has not been confirmed in the current check view. The earlier 29 November passing counts do not validate these later changes. Do not mark the new change as CI-passed until the latest commit has a green run.


## Additional M6 workflow and lineage engineering — 30 November 2026

- [x] Result lineage includes immutable pack ID/version/hash, effective window, evaluation date and exact source-version locators.
- [x] Canonical input-snapshot SHA-256 is returned without echoing submitted values; malformed/non-canonicalizable contexts abstain.
- [x] Immutable `rule_pack_workflow_events` table and migration `0008_m6_rule_pack_workflow`.
- [x] Submit, independent reviewer approve/reject, activate, replacement, rollback, retire and workflow-history endpoints.
- [x] Approval guard requires author != reviewer, matching manifest hash, SHA-256 reference to the signed-review artifact, complete effective window, source records marked cleared with jurisdiction match, and a non-empty rule/input contract.
- [x] Activate/rollback checks source metadata and current effective window; replacement/rollback are paired lifecycle events.
- [x] Per-version sequence and event hash chain; verifier tests changed content and broken sequence.
- [x] PostgreSQL forced RLS and update/delete triggers; SQLite update/delete triggers; restricted app role SELECT/INSERT only.
- [x] Tests cover lifecycle, rights/effective-window failure, second-person API gate, terminal rejection, audit chain, tenant isolation and immutability.

**Trust boundary:** the hash reference does not verify the signer's identity or the signature itself. The reviewer role must be issued by a verified institutional identity process; the code does not validate PM&DC registration. Source `cleared` metadata must come from a trusted permission review, not user input. The current API deliberately rejects client-asserted clearance.

**Final verified code head:** `0237b0d0b8c9aaa09744fbe5897fcc19871e5f40`. API CI `46302565802`: all jobs passed — Ruff format/lint, Mypy, pip-audit, SQLite 122 passed / 12 skipped, PostgreSQL restricted-role/RLS 134 passed / 7 warnings. Gitleaks `46302565759` passed. The earlier `SELECT FOR UPDATE` privilege and formatting/type-check errors were fixed before this final green run.


## Final engineering verification — 30 November 2026

**Engineering checks passed.**

- [x] Current M6 branch head `0237b0d0b8c9aaa09744fbe5897fcc19871e5f40` verified.
- [x] API CI `46302565802`: all three jobs passed.
- [x] Ruff format, Ruff lint, Mypy and pip-audit passed.
- [x] SQLite: 122 passed / 12 PostgreSQL-only skips.
- [x] PostgreSQL restricted-role/RLS: 134 passed.
- [x] Gitleaks `46302565759`: passed.
- [x] PR #15 is still open/unmerged; main is unchanged.

**Final decision:** software engineering for the M6 synthetic rule-pack framework is complete and verified. The whole M6 milestone is **not accepted** until a qualified clinician signs the hypertension rule specification and expected cases, the source set and commercial rights are approved for the intended Pakistan workflow, and the external reviewer identity/signature authority is verified. No clinical rule pack is active; no patient-care use is permitted.

## Verification close-out — 30 November 2026

**Final PR head:** `aae1353fd848580ba3c287e67b0c678d1cbc149d` (M6 application/test code was last verified on `0237b0d0b8c9aaa09744fbe5897fcc19871e5f40`; subsequent commits through the PR head are documentation/roadmap only).

- [x] NORTHSTAR API CI run #364 / `46302818789` on the PR head: all jobs passed.
- [x] SQLite: 122 passed, 12 PostgreSQL-only skips.
- [x] PostgreSQL 16 restricted-role/RLS: 134 passed, 7 warnings.
- [x] Ruff format: 53 files already formatted.
- [x] Ruff lint: passed.
- [x] Mypy: no issues in 33 source files.
- [x] pip-audit: no known vulnerabilities.
- [x] Gitleaks history scan #409 / `46302796488`: passed.

**Historical failure resolved:** API CI #142 on `6a57594abe65730d99bdea8be552175fa4366588` failed Ruff formatting and two PostgreSQL rule-pack persistence tests (audit row visibility and restricted-role RLS insert). Later M6 changes fixed the code and database-context handling; #364 verifies the final PR head. SQLite had passed at #142.

**Remaining M6 gate:** Engineering framework is verified, but no clinician-signed hypertension rule specification, independently adjudicated expected outputs, trusted clinician credential/signature verification or real source-rights evidence exists. No active clinical rule pack and no patient-care use are authorized.


## Trusted M7 source binding and evaluator boundary — 30 November 2026

- [x] Rule-pack schema 1.1 requires an exact M7 source-version ID and document SHA-256 for every evidence reference.
- [x] Rule-pack approval is a separate append-only event bound to the immutable manifest digest; the reviewer identity comes from the authenticated tenant-level reviewer membership, not caller metadata.
- [x] Workflow transition and state reads verify the complete event hash chain and reject a manifest-hash mismatch.
- [x] The manifest cannot assert that M7 rights are cleared. Its initial rights state remains unreviewed; trusted evaluation requires server-resolved M7 source versions with cleared rights and exact matching source/version/hash/jurisdiction/locator.
- [x] The trusted evaluator requires an active rule-pack lifecycle, an intact approval event for the exact manifest digest, an authorised second-person reviewer, and exact trusted M7 source bindings.
- [x] All eight generic operators declared by the schema have deterministic test coverage. Applicability and exclusion predicates remain non-clinical.
- [ ] A real M7 source and credentialed, clinician-signed rule specification are still external prerequisites. Synthetic fixture metadata is not a real approval, licence or hypertension rule.


## Final M6–M8 close-out record — 30 November 2026

**Verified M6 code head:** `730adbc37c8ada927bca4576ea19c71225270f84` on `feature/m6-rule-gating-kernel`.

- [x] NORTHSTAR API CI [run 46321487605](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46321487605) passed on the exact code head.
- [x] SQLite: 134 passed, 12 PostgreSQL-only skips.
- [x] PostgreSQL 16 restricted-role/RLS: 146 passed.
- [x] Ruff format: 53 files already formatted; Ruff lint passed.
- [x] Mypy: no issues in 33 source files.
- [x] pip-audit: no known vulnerabilities.
- [x] Gitleaks [run 46321487627](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46321487627) passed on the same head.
- [x] Rule-pack approval event is hash-linked to the exact immutable manifest SHA-256; reviewer role comes from tenant membership and must be separate from the author.
- [x] Evaluation verifies the complete workflow chain, active state, exact M7 source-version ID/document SHA-256, jurisdiction and locator using server-resolved rights clearance.
- [x] Applicability and exclusion predicates execute the eight generic schema operators deterministically; no hypertension thresholds or clinical recommendations were introduced.

**Superseding trust clarification:** earlier checklist entries that describe manifest rights-state metadata as an approval prerequisite are historical. The manifest cannot grant itself rights. M6 accepts an immutable M7 identity/hash pointer; the M8 server-side resolver obtains and verifies trusted M7 rights/review records before a pack can participate in integrated evaluation.

**External acceptance remains open:** no clinician-signed hypertension specification, independently adjudicated clinical expected outputs, PM&DC credential/signature verification, real source permission evidence or institutional/legal/regulatory sign-off is present. No clinical rule pack is activated for patient care. M6 is engineering-verified only, not clinically approved.


## Final PR #15 branch-head acceptance record — 30 November 2026

- **Final PR #15 branch head:** `5904f236d965bc74bb0925bd344baff7d98894d7` (documentation-only close-out commit above code-bearing head `730adbc37c8ada927bca4576ea19c71225270f84`).
- **API CI:** [run 46323767342](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46323767342) passed on the exact branch head.
- **SQLite:** 134 passed, 12 PostgreSQL-only skips.
- **PostgreSQL 16 restricted-role/RLS:** 146 passed.
- **Quality:** Ruff formatting/lint passed; Mypy reported no issues in 33 source files; pip-audit found no known vulnerabilities.
- **Gitleaks:** [run 46323767298](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46323767298) passed on the same branch head.
- **PR state:** #15 remains open/unmerged, based on unchanged `main`.
