# M5 implementation record — synthetic patient context

**Status:** Implementation slice in progress. Not an M5 exit record. Synthetic data only.

## Delivered in this branch

- Added the SQLAlchemy M5 domain models and Alembic migration 0003_m5_patient_context.
- Added import batch, immutable source-record snapshots, patient identity, encounter, observation, medication statement, allergy/intolerance, condition, patient access grant and data-quality flag tables.
- Added PostgreSQL ENABLE + FORCE ROW LEVEL SECURITY policies for every M5 tenant-owned table, including source freshness policies. The CI restricted application role receives least-privilege table grants; source snapshots have no update/delete grants.
- Added SQLite and PostgreSQL database triggers that reject source-record snapshot updates and deletes.
- Added synthetic JSON envelope import, resource-specific CSV import and offline FHIR R4 Bundle import.
- FHIR accepts only collection and searchset Bundles and the six in-scope resource types. It rejects transaction/batch Bundles, external patient references and unsupported resource types; it does not make network calls or write to an EHR.
- Added source-payload SHA-256, source identity/version, source timestamps, received timestamp, import batch and transform version provenance.
- Added idempotency-key replay protection and a conflict response when a key is reused for a different payload.
- Added patient-context and timeline reads gated by clinician role, synthetic-development purpose, tenant/site scope and an active patient-specific access grant.
- Added tenant-admin grant creation/revocation endpoints that verify an active clinician membership at the same tenant/site scope and append audit events.
- Added tenant-admin source freshness policy configuration; stale flags are generated only when a source/resource-specific policy is explicitly active.
- Added conflict flags for differing Observation values with the same patient, code and effective timestamp, without choosing a winner.
- Added technical missing/implausible Observation flags and CSV unmapped-column flags.
- Added successful and denied patient/timeline read audit events without patient values or payloads in audit metadata.
- Added a development/test environment guard. M5 synthetic endpoints return 404 outside development and test.
- Successful imports append an audit event without source payload or clinical values in audit metadata.
- Added tests for JSON import, idempotent replay, idempotency-key conflict, purpose enforcement, explicit patient grants, FHIR bundle/reference rejection and source-record immutability.

## Current technical boundaries and known gaps

1. The data_classification="synthetic" field is an importer declaration, not a technical proof that arbitrary submitted content is synthetic. The API is therefore disabled outside development/test and must not be exposed as a public or production patient-data endpoint.
2. missing and technical implausible flags have an initial Observation implementation. Conflict flags, source-specific stale policies and CSV unmapped-column flags are implemented; the policies are technical freshness checks, not clinical thresholds.
3. Original values, units, timestamp strings and source payloads are retained. No unit conversion or terminology normalization is implemented; no clinical thresholds or reference ranges are present.
4. Encounter references are resolved locally for supported Observation, MedicationStatement and Condition payloads when the Encounter is already imported in the same source namespace. Other resource/profile-specific reference shapes remain unsupported.
5. Patient access grants are enforced on reads and tenant-admin grant/revocation endpoints are implemented with audit events. The target clinician must have an active membership at the same tenant/site scope.
6. Successful imports, freshness policy changes, grant changes and patient/timeline read success/denial are audited. Role/purpose denials and malformed/failed import attempts are not yet comprehensively appended to the audit ledger.
7. Automated PostgreSQL RLS checks verify that all M5 tenant tables have RLS enabled and forced and exercise tenant isolation on import batches. Resource-specific negative access tests for every table and all cross-site combinations remain to be expanded.
8. No live FHIR endpoint, external EHR/HIS integration, FHIR write-back, PHI, clinical rules, evidence synthesis or frontend clinical workspace is included.

## CI evidence

The branch uses the existing NORTHSTAR API CI workflow:
- Ruff format and lint — passed on head 233e8bda
- Mypy application type checking — passed on head 233e8bda
- pip-audit dependency scan — passed on head 233e8bda
- SQLite migration and API tests — passed on head 233e8bda
- PostgreSQL 16 restricted-role / RLS security tests — passed on head 233e8bda
- Gitleaks repository-history scan — passed on head 233e8bda

GitHub Actions run 46175712598 completed successfully; Secret scan run 46175712599 completed successfully. Passing CI is necessary but not sufficient for M5 exit.

## M5 exit decision

**Not complete.** Do not mark M5 complete until the remaining acceptance checklist items are implemented, tested, documented and reproducible in CI. M1/M2 clinician, source-rights and regulatory approval gates remain separate and continue to block clinical use and PHI.
