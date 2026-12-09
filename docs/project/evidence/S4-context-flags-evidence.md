# Step S4 evidence: unmatched-patient quarantine and context fingerprint status (M12 items 2 and 3)

Branch: feature/m12-context-flags (base: origin/main at f37a606)
Status: item 2 DONE in engineering; item 3 remains PARTIAL (gap stated below).

## Item 2: unmatched inputs are flagged (DONE)
Before: an observation, condition, medication or allergy whose patient was not imported rejected the WHOLE import with HTTP 422 and stored no flag.
Now: that resource is kept as its raw source record for audit, is NOT added to the patient context, gets a `DataQualityFlag` with `flag_code="unmatched_patient"`, and is counted in `rejected_count`. The rest of the batch imports normally.

Deliberate behaviour change: an unmatched reference no longer aborts the batch. A patient that exists in a DIFFERENT site scope still fails closed (HTTP 422), because that is a tenant/site boundary.

Code: `services/api/app/patient_context/service.py` (`_find_patient_id`, quarantine branch in the import loop, audit metadata `quarantined_count`).
Tests: `tests/test_patient_context.py::test_observation_for_unimported_patient_is_quarantined_and_flagged` (no observation stored, one flag with null patient, count reported); `test_failed_import_is_audited_without_payload_content` changed to use an invalid schema version, because its previous trigger (an unmatched reference) is now a quarantine, not a failure.

## Item 3: fingerprint of the context used for each run (PARTIAL, honest)
What exists: every draft run stores `patient_context_snapshot_sha256` (decision run, audit metadata).
Gap: that hash is computed over the SYNTHETIC CASE PAYLOAD (`case.model_dump`), built from `build_synthetic_request(case_id)`. The draft path does NOT read stored patient context from the database. So the fingerprint is correct for the synthetic demo but does not yet describe imported patient data.
Smallest change that makes it true: build the draft request from the imported canonical context for an authorised patient, and hash the canonical projection of those rows (observation/medication/allergy/condition ids, values, units, effective times, flag codes). This is a feature, not a patch, and is scheduled as S4b. It is NOT claimed done.

## Verification (sandbox)
| Check | Result |
|---|---|
| Patient-context tests, SQLite | 26 passed (incl. the new quarantine test) |
| Full backend suite, SQLite (CI path) | 277 passed, 19 skipped |
| Patient-context + RLS tests, PostgreSQL 16, restricted role | 45 passed |
| `ruff format --check`, `ruff check`, `mypy app` | Clean |
