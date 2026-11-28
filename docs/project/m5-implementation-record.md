# M5 implementation record — synthetic patient context

**Status:** Implementation slice in progress. Not an M5 exit record. Synthetic data only.

## Delivered in this branch

- Added the SQLAlchemy M5 domain models and Alembic migration 0003_m5_patient_context.
- Added import batch, immutable source-record snapshots, patient identity, encounter, observation, medication statement, allergy/intolerance, condition, patient access grant and data-quality flag tables.
- Added PostgreSQL ENABLE + FORCE ROW LEVEL SECURITY policies for every new tenant-owned M5 table. The CI restricted application role receives least-privilege table grants; source snapshots have no update/delete grants.
- Added SQLite and PostgreSQL database triggers that reject source-record snapshot updates and deletes.
- Added synthetic JSON envelope import, resource-specific CSV import and offline FHIR R4 Bundle import.
- FHIR accepts only collection and searchset Bundles and the six in-scope resource types. It rejects transaction/batch Bundles, external patient references and unsupported resource types; it does not make network calls or write to an EHR.
- Added source-payload SHA-256, source identity/version, source timestamps, received timestamp, import batch and transform version provenance.
- Added idempotency-key replay protection and a conflict response when a key is reused for a different payload.
- Added patient-context and timeline reads gated by clinician role, synthetic-development purpose, tenant/site scope and an active patient-specific access grant.
- Added a development/test environment guard. M5 synthetic endpoints return 404 outside development and test.
- Successful imports append an audit event without source payload or clinical values in audit metadata.
- Added tests for JSON import, idempotent replay, idempotency-key conflict, purpose enforcement, explicit patient grants, FHIR bundle/reference rejection and source-record immutability.

## Current technical boundaries and known gaps

1. The data_classification="synthetic" field is an importer declaration, not a technical proof that arbitrary submitted content is synthetic. The API is therefore disabled outside development/test and must not be exposed as a public or production patient-data endpoint.
2. missing and technical implausible flags have an initial Observation implementation. conflict detection, configurable source-specific stale policy, and general unmapped field reporting are not complete.
3. Original values, units, timestamp strings and source payloads are retained. No unit conversion or terminology normalization is implemented; no clinical thresholds or reference ranges are present.
4. Encounter links are represented in the schema but are not yet fully resolved/populated on all imported resource types.
5. Patient access grants are enforced on reads, but a governed grant-provisioning/revocation API and its audit trail are not yet implemented. Test fixtures currently seed grants directly in the database.
6. Import success is audited. Denied import/read attempts are not yet comprehensively appended to the audit ledger.
7. The initial automated PostgreSQL RLS check verifies that all M5 tenant tables have RLS enabled and forced and exercises tenant isolation on import batches. Resource-specific negative access tests for every table and all cross-site combinations remain to be expanded.
8. No live FHIR endpoint, external EHR/HIS integration, FHIR write-back, PHI, clinical rules, evidence synthesis or frontend clinical workspace is included.

## CI evidence

The branch uses the existing NORTHSTAR API CI workflow:
- Ruff format and lint
- Mypy application type checking
- pip-audit dependency scan
- SQLite migration and API tests
- PostgreSQL 16 restricted-role / RLS security tests
- Gitleaks repository-history scan

Record final run IDs and results only after the current PR head has completed all jobs. Passing CI is necessary but not sufficient for M5 exit.

## M5 exit decision

**Not complete.** Do not mark M5 complete until the remaining acceptance checklist items are implemented, tested, documented and reproducible in CI. M1/M2 clinician, source-rights and regulatory approval gates remain separate and continue to block clinical use and PHI.
