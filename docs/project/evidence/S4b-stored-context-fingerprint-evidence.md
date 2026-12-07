# Step S4b evidence: fingerprint of stored patient context (M12 item 3, stored half)

Branch: feature/m12-stored-context-fingerprint (base: origin/main f37a606)
Status: fingerprint DONE; LINKAGE to AI drafts BLOCKED pending clinician approval (see below).

## What exists now
- `services/api/app/patient_context/fingerprint.py`: `stored_context_sha256(db, tenant_id, patient_id)`.
  - Canonical SHA-256 over every column of the patient's encounters, observations, medication statements, allergies, conditions, the medication catalogue entries those statements use, the patient row, and the patient's data-quality flags.
  - Rows sorted by primary key; JSON with sorted keys, so insertion order does not change the value.
  - Raises LookupError for a patient that is not stored in the tenant.
- Tests: `tests/test_stored_context_fingerprint.py` (stable on repeat; changes when a new observation is imported; tenant-scoped).

## Why the draft is NOT linked yet (blocker, not an oversight)
- Clinical rule evaluation is gated to the allowlisted synthetic case `SYNTH-CASE-001` / jurisdiction ZZ (`clinical_rules` evaluator and `synthetic_case.py`).
- The draft path builds its facts from that fixture; it does not read stored patient context.
- Wiring stored context into the draft means changing which clinical inputs the rules accept and how observations map to rule facts. The plan requires a qualified clinician to approve that mapping before any clinical logic changes. Engineering must not invent it.

## What the clinician must decide (to unblock linkage)
1. Which stored fields become rule inputs (code system, unit normalisation, effective-time window, freshness limit).
2. What happens when a required input is missing, stale or conflicting (block, abstain, or flag).
3. Which patient population the first rule pack covers, and its exclusions.
After approval: build the request from the stored context, store this fingerprint on the decision run (new column, migration), and add a test that changing a stored value changes the run's context hash.

## Verification (sandbox)
| Check | Result |
|---|---|
| Fingerprint tests, SQLite | 2 passed |
| Full backend suite, SQLite (CI path) | 278 passed, 19 skipped |
| Fingerprint + RLS tests, PostgreSQL 16, restricted role | 21 passed |
| `ruff format --check`, `ruff check`, `mypy app` | Clean |
