# M6 acceptance checklist — deterministic clinical rule pack

**Blueprint:** `01_clinical_intelligence_milestone_plan.pdf`, M6 (Weeks 7-9).  
**Current state:** Technical preparation in progress; clinical-rule acceptance is blocked.  
**Last updated:** 29 November 2026.  
**Data boundary:** Synthetic test fixtures only. No PHI or live clinical use.

## M6 target from the approved plan

Build a deterministic, versioned rule pack for the proposed adult primary-care hypertension follow-up workflow. The eventual pack must encode only clinician-approved guideline logic, including applicability, exclusions, units and missing-data behaviour. Each result must record the rule version, source and effective date. The LLM must not create, edit or override deterministic rule outputs.

## Engineering work present in PR #15

- [x] Versioned Pydantic metadata envelope for a rule pack.
- [x] Explicit draft, in-review, approved and retired lifecycle states.
- [x] Jurisdiction, care pathway, evidence source/version/locator and rights-state metadata.
- [x] Effective-date validation and canonical SHA-256 manifest identity.
- [x] Approval metadata shape and pathway-scope check. This is not credential, signature or authority verification.
- [x] Required-input presence gate; missing fields do not pass.
- [x] Declared value-type checks for required input fields.
- [x] Quality-flag abstention for stale/conflicting/unusable required values.
- [x] Optional exact-unit contract with a required unit path and explicit allow-list.
- [x] Unit-bearing inputs must be finite numeric values; booleans, strings, NaN and infinity are rejected.
- [x] Missing, unlisted and quality-flagged unit fields cause a not-evaluable result.
- [x] Exact unit-token matching only; no conversion, normalization, range interpretation or clinical scoring.
- [x] Result explicitly states `clinical_rule_logic_executed=false`.
- [x] Synthetic tests cover metadata gates, missing data, quality flags, exact units, value types, schema validation and non-echo of submitted values.
- [x] GitHub API CI passed on commit `af2e79604453c9a876df43decd94ad2ea68cf275`: quality checks, SQLite (68 passed, 6 skipped), PostgreSQL restricted-role/RLS (74 passed) and Gitleaks. A later follow-on code commit adds finite numeric measurement validation; its CI run must pass before that follow-on is considered verified.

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

### Implementation and verification

- [ ] Only the signed specification translated into typed deterministic Python modules.
- [ ] Rule versions and effective dates recorded with each result.
- [ ] Input snapshot, source versions and rule-pack hash can be reproduced for a result.
- [ ] Unit handling and any approved conversions tested against clinician-approved mappings; no implicit conversions.
- [ ] Unit, boundary, exclusion, missing-data and conflict cases have independent expected outputs signed off by the clinical reviewer.
- [ ] LLM is technically unable to alter the deterministic rule result.
- [ ] Rule activation, rollback and retirement controls are tested.
- [ ] No unresolved M6 acceptance defects.

## Current release decision

**M6 is not complete and no clinical rule pack is active.** PR #15 only supplies reusable technical gates. The current main branch remains unchanged until the project owner reviews and merges the PR. Clinical logic remains disabled until the M1/M2 dependencies and M6 clinical acceptance evidence exist.

Do not convert the checklist's pending items into inferred approvals. If source rights, intended-use authority, rule meaning, units or expected outputs are unknown, retain the blocked/not-evaluable state.
