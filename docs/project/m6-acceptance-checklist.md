# M6 acceptance checklist — deterministic clinical rule pack

**Blueprint:** `01_clinical_intelligence_milestone_plan.pdf`, M6 (Weeks 7-9).  
**Current state:** Technical foundation implemented in PR #15; clinical-rule acceptance remains blocked.  
**Last updated:** 29 November 2026.  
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
- [x] Secured API routes list and register draft metadata only; tenant-level clinical safety reviewer or administrator role is required, including the existing MFA policy.
- [x] API rejects approved/non-draft submissions; duplicate version conflicts and denied actions are audited.
- [x] No clinical evaluation endpoint or approval/activation route is exposed.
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
- [ ] Rule versions and effective dates recorded with each rule result.
- [ ] Input snapshot, source versions and rule-pack hash can be reproduced for a result.
- [ ] Unit handling and any approved conversions tested against clinician-approved mappings; no implicit conversions.
- [ ] Unit, boundary, exclusion, missing-data and conflict cases have independent expected outputs signed off by the clinical reviewer.
- [ ] LLM is technically unable to alter the deterministic rule result.
- [ ] Rule approval, activation, rollback and retirement controls are tested through a trusted workflow.
- [ ] No unresolved M6 acceptance defects.

## Current release decision

**M6 is not complete and no clinical rule pack is active.** PR #15 provides the technical registry, neutral input gate and generic synthetic-only applicability/exclusion evaluator. The API can create and list drafts, not approve, activate or evaluate clinical rules. The PR is open and unmerged; `main` remains unchanged. M6 clinical logic remains blocked by M1/M2 intended-use, source-rights and qualified clinical approval requirements.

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
