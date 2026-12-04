# M6 technical preparation — versioned rule-pack registry and governed lifecycle

**Status:** The synthetic M6 engineering slice is implemented in open PR #15; the clinical acceptance gate remains blocked. No clinician-approved hypertension rule pack exists.  
**Data:** Synthetic fixtures only.  
**Latest verified code head:** `0237b0d0b8c9aaa09744fbe5897fcc19871e5f40` (30 November 2026). Latest full CI verification: API CI run `46302565802`; Gitleaks run `46302565759`.

## What this implementation provides

### Rule-pack contract and inactive input gate

- Strict Pydantic metadata contracts for a future versioned rule-pack manifest.
- Explicit lifecycle states: draft, in review, approved and retired.
- Jurisdiction, care pathway, source/version/locator and rights-state metadata.
- Approval metadata shape with reviewer subject, role, scope, timestamp and reference.
- Effective-date checks and canonical SHA-256 manifest identity.
- Required-field presence and declared value-type checks.
- Abstention for missing, invalid, stale, conflicting or otherwise quality-flagged required inputs.
- Optional exact-unit contracts: a required measurement value can name its unit field and an explicit allow-list of unit tokens. Matching is exact and case-sensitive.
- Unit-bearing inputs must be declared numeric; booleans, strings, NaN and infinity are rejected.
- No conversion, normalization, dimensional analysis, range interpretation or clinical scoring.
- Generic typed applicability/exclusion predicates support equality, membership and numeric comparisons over declared inputs. Outcomes are `applicable`, `not_applicable`, `excluded` or `not_evaluable`; these are neutral condition statuses only, not diagnoses, risk labels or treatment outputs.
- Expressions against unit-bearing inputs must bind one exact unit token from the required input allow-list. If the runtime unit differs, is missing or has a quality flag, the evaluator abstains; it never converts units.
- Evaluator output explicitly records `clinical_rule_logic_executed=false` and `clinical_recommendation_generated=false`.

### Versioned, tenant-scoped storage

- Alembic migration `0007_m6_rule_pack_versions` creates the `rule_pack_versions` table; `0008_m6_rule_pack_workflow` creates append-only lifecycle history.
- A tenant can store a pack identifier and version only once; the persisted row includes the canonical manifest JSON, its SHA-256 digest, jurisdiction, pathway, state, effective dates, creator and timestamp.
- Rows are immutable: a new version is a new row; database triggers reject update/delete.
- PostgreSQL RLS is enabled and forced with the `app.tenant_id` policy.
- The restricted API database role is granted SELECT/INSERT only on the immutable version and workflow-event tables; it cannot update or delete either table.
- The draft repository method writes the version and its append-only audit event in the same transaction. It accepts draft state only.

### Secured registry and review lifecycle API

- `GET /api/v1/clinical-rules/rule-packs` lists tenant-scoped rule-pack version metadata.
- `POST /api/v1/clinical-rules/rule-packs` registers a new draft version. Draft creation rejects client-supplied approvals and client-asserted `rights_state=cleared`.
- `GET /api/v1/clinical-rules/rule-packs/{version_id}/history` returns the derived workflow state and ordered immutable events.
- `POST /api/v1/clinical-rules/rule-packs/{version_id}/submit` submits a draft for review.
- Reviewer-only endpoints record approve/reject/activate/rollback/retire transitions. Submission is available to the tenant-level registry manager role; approval and operational transitions require the tenant-level `clinical_safety_reviewer` role and the existing privileged-role MFA assurance policy.
- Approval requires a different actor from the pack author, a matching immutable manifest hash, an approval-artifact SHA-256 reference, complete effective dates, jurisdiction-matched source references marked cleared, and non-empty required-input/rule definitions. Activation/rollback recheck effective dates and source metadata.
- Only one active version is allowed per tenant, jurisdiction and pathway. Replacement and rollback are recorded as explicit events. A new immutable version is required for content changes.
- Duplicate tenant/pack/version registrations, rejected actions and authorization failures are audited.
- Workflow rows are tenant-scoped, forced-RLS protected and append-only. Each per-version sequence is hash-linked; a verifier checks sequence, previous hash and event digest.

## What this does NOT provide

- No hypertension threshold, diagnostic criterion, treatment target, medication, dose, triage or urgency rule.
- No diagnosis or clinical decision-support result. The generic condition evaluator is a pure, synthetic-testable library function only; there is no persisted rule-evaluation record or clinical evaluation API.
- No evidence ingestion or retrieval service; source references in a manifest are metadata only.
- No automatic verification of source licences/permissions, clinician credentials, signatures or institutional authority. The workflow stores an approval-artifact digest reference; it does not validate the document or the signer's identity.
- No clinical evaluation API and no persisted patient-level rule evaluation. The neutral evaluator remains a pure library function for synthetic testing only.
- No frontend/UI, no patient values, no PHI and no live clinical use.
- No clinical or regulatory approval and no authorization for patient care.

The lifecycle does not establish the truth of an external approval or licence. The reviewer role must only be assigned by an identity process that has verified the person's authority; this code does not check PM&DC registration. The approval-artifact hash is a reference, not a validated signature. Source-rights clearance must be entered only by a future trusted review process backed by the actual permission/licence. Draft registration cannot assert it. No active clinical pack is currently possible through the available trusted evidence.

## Input-gate execution contract

The function `evaluate_input_requirements(pack, context, as_of=...)` accepts:
- `values`: a nested dictionary of input values;
- `quality_flags`: a mapping from dotted input path to a list of non-empty flag codes.

A `RequiredInput` declares a `value_type` (`any`, `number`, `string`, `boolean`, `object` or `array`). A unit-bearing input must use `value_type="number"` and may declare:
- `unit_path`: the dotted path to the corresponding unit field;
- `accepted_units`: a non-empty allow-list of exact unit tokens.

The unit path and allow-list must be supplied together and the unit path must differ from the value path. Duplicate, blank or untrimmed tokens are rejected. Numeric unit-bearing values must be finite; booleans are not accepted as numbers. The engine does not normalize case, convert units or infer equivalence. Real clinical unit tokens and conversions remain unconfigured until an approved specification and mapping exist.

The engine returns one of:
- `blocked`: lifecycle, effective dates, source-rights metadata or approval metadata does not satisfy the gate;
- `not_evaluable`: a required value/unit is absent, has an invalid declared type, a unit is not explicitly allowed, or required data has a quality flag;
- `input_requirements_satisfied`: neutral metadata, presence, declared value-type and exact-unit checks passed.

Patient values are never copied into the gate result or stored in the rule-pack manifest.

## Automated verification

GitHub Actions passed on code head `46c076587ca185b88d6af10a8ac2959238478b7d`:
- Ruff formatting and lint, Mypy and pip-audit: passed.
- SQLite: 102 passed, 9 skipped.
- PostgreSQL restricted-role/RLS: 111 passed.
- Gitleaks secret scan: passed.

Synthetic tests cover lifecycle/rights/effective-date gates, missing and quality-flagged inputs, exact-unit and numeric type handling, per-expression unit binding/mismatch abstention, applicability/exclusion outcomes, immutable storage, same-tenant version uniqueness, audit insertion, role restrictions, rejected approval states, duplicate version conflicts and cross-tenant isolation.

These tests prove software behaviour on synthetic fixtures only. They do not prove clinical correctness, analytical or clinical validation, source licensing, regulatory conformity or readiness for patient care.

 
## Fail-closed draft trust boundary — 2026-11-29

The draft repository now rejects all client-supplied approval records and refuses any source entry whose rights state is not `unreviewed`. The API cannot be used to self-assert clinician approval or commercial rights clearance. The rejection is audited and no rule-pack version is stored. Trusted approval/rights workflows remain unimplemented pending verified reviewer identity, evidence custody and external permission documents.

Latest verified code commit: `dfeba6b5c87de9933717c220b241e974f18a4648`.

Latest GitHub Actions verification:
- API CI run `46295398056`: all jobs passed.
- Ruff formatting/lint, Mypy and pip-audit: passed.
- SQLite: 106 passed, 9 skipped.
- PostgreSQL restricted-role/RLS: 115 passed.
- Gitleaks run `46295398070`: passed.

The prior run on the preceding commit failed due to a test helper omission and a formatting issue; both were corrected. The final counts above are from the succeeding run on the current code head. Tests remain synthetic-only and do not prove clinical correctness, clinician acceptance, source rights, regulatory status or readiness for patient care.

 
## Reproducible synthetic engineering demonstration — 2026-11-29

A separate demo-only runner now exercises nine non-clinical scenarios without exposing an API endpoint or writing any record. It records the rule pack ID/version/manifest hash, per-case input fingerprint, expected/actual generic outcome and report digest. The submitted values are not echoed. Every result sets clinical logic and clinical recommendation flags to false.

Run from the API directory:

```cmd
python -m demo.m6_synthetic_demo
```

Latest verified code head: `5dbd7128442eab0aedf8f085fc96fdbb5d59859e`.

Latest GitHub Actions verification:
- API CI run `46296768231`: all jobs passed.
- Ruff format/lint, Mypy and pip-audit: passed.
- SQLite: 109 passed, 9 skipped.
- PostgreSQL restricted-role/RLS: 118 passed.
- Gitleaks run `46296768110`: passed.

This demonstrates generic evaluator plumbing only. Fixture lifecycle/source/approval metadata is synthetic and explicitly not a real permission, licence or clinician approval. The runner is not a clinical benchmark and must not be used for patient care.

## Reproducible result lineage hardening - 30 November 2026

- [x] Neutral rule-condition results now include the exact pack ID, version and SHA-256 manifest digest.
- [x] Results include the pack effective-from/effective-to window and the evaluation date.
- [x] Results carry source ID, exact source version, jurisdiction, locator and rights-state metadata.
- [x] Results include a SHA-256 fingerprint of the exact canonical JSON input snapshot; raw input values are not returned by the result.
- [x] Non-object or non-canonicalizable contexts abstain as `not_evaluable`; no `repr()`/string fallback is used.
- [x] The synthetic M6 report reuses the evaluator-owned fingerprint and verifies result/source/date lineage for all nine cases.
- [x] Added tests for source/version/effective-date lineage, stable and changed input fingerprints, and malformed-context abstention.

**Important scope boundary:** these remain generic synthetic condition results. There is no clinical rule execution, no patient-value persistence, no clinical evaluation API and no real clinician/source approval. The fingerprint is a development reproducibility digest, not a privacy control for future PHI.



## Governed workflow and result lineage — 30 November 2026

- The evaluator returns exact pack ID/version/manifest digest, effective date window, evaluation date and source ID/version/jurisdiction/locator/rights metadata.
- The evaluator fingerprints the canonical JSON input snapshot and never echoes raw input values; non-object or non-canonicalizable contexts abstain.
- Immutable workflow events contain sequence number, actor, transition, manifest digest, approval-artifact digest reference, reason/timestamp, previous-event hash and event hash.
- A per-version verifier detects broken sequence, changed event content and broken previous-hash links. Database triggers prevent updates/deletes; PostgreSQL FORCE RLS isolates tenant history.
- Lifecycle transition endpoints are present but do not make a clinical rule pack approved merely because a caller sends a hash reference. The trusted clinician credential, source permission and signature verification remain external gates.
- No hypertension thresholds, clinical conversions, medication/titration, triage or patient-care output has been invented or enabled.

## Latest verification record

The full run on prior code head `5572904f61d832a54b9a86016d52ca1af33c10ba` (GitHub Actions API CI `46301821836`) reported:
- SQLite: 122 passed, 12 skipped.
- PostgreSQL: 133 passed, 1 failed because the immutable version read used `SELECT ... FOR UPDATE` under a role without UPDATE privilege.
- Ruff format: 8 files required formatting.
- Gitleaks run `46301821841`: passed.

The two code issues were corrected in subsequent commits on 30 November 2026. The latest head `0237b0d0b8c9aaa09744fbe5897fcc19871e5f40` passed all jobs in API CI run `46302565802`: Ruff format/lint, Mypy, pip-audit; SQLite (122 passed, 12 skipped); PostgreSQL restricted-role/RLS (134 passed); and Gitleaks run `46302565759`. The 12 SQLite skips are PostgreSQL-only tests that run in the dedicated PostgreSQL job. Seven pytest deprecation/fixture warnings remain in the PostgreSQL job; no tests failed.


## Final M6 engineering verification — 30 November 2026

**Verified head:** `0237b0d0b8c9aaa09744fbe5897fcc19871e5f40`

- API CI `46302565802`: all jobs passed.
- Quality: Ruff formatting, Ruff lint, Mypy and pip-audit passed.
- SQLite: 122 passed, 12 skipped (PostgreSQL-only tests).
- PostgreSQL 16 restricted-role/RLS: 134 passed, 7 warnings.
- Gitleaks `46302565759`: passed.
- PR #15 remains open and unmerged; `main` is unchanged.

**Engineering status:** M6's synthetic rule-pack engine, immutable registry, guarded lifecycle, exact-unit/input gates, result provenance, audit/RLS protections and synthetic test suite are implemented and CI-verified.

**Clinical status:** M6 is still not accepted under the approved plan. No clinician-signed hypertension rule pack, licensed/approved source set or independently clinician-adjudicated expected-output cases exist. Do not invent them or enable patient-care use to make the checklist appear complete.
