# M5 acceptance checklist — Patient context and interoperability

**Reference:** M5 in the original Milestone Delivery Plan and the canonical patient-context model, data-flow and interoperability sections in the Engineering Work Structure.

**Status:** IMPLEMENTATION IN PROGRESS. M5 exit is not claimed.

## M5.1 — Contract and mapping

- [x] Reviewed M5 against the original milestone and engineering PDFs.
- [x] Defined Patient, Encounter, Observation, Medication, MedicationStatement, AllergyIntolerance and Condition context.
- [x] Defined Medication as a product definition and MedicationStatement as patient medication-use context; MedicationRequest/order workflows are excluded.
- [x] Defined source provenance, immutable versions, idempotency, tenant/site identity, local reference resolution and synthetic-only purpose.
- [x] Defined non-clinical meanings for missing, conflict, stale, implausible and unmapped flags.
- [x] Owner accepted the M5 contract direction in chat on 2026-11-28.

## M5.2 — Persistence and schemas

- [x] Pydantic import schemas implemented.
- [x] SQLAlchemy models and Alembic migrations 0003-0006 implemented for patient context, Medication product, import/source history, grants, data-quality flags and freshness policies.
- [x] Tenant-scoped resource references and PostgreSQL FORCE RLS implemented for all M5 tenant tables.
- [x] SQLite/PostgreSQL source-record immutability triggers implemented.
- [x] No automatic patient merge, clinical threshold, diagnosis, treatment or medication order added.

## M5.3 — Controlled synthetic ingestion

- [x] Strict JSON import, atomic rollback and idempotency implemented.
- [x] Resource-specific CSV templates map supported columns into canonical FHIR-shaped resource data; original CSV row is preserved as source payload.
- [x] Offline FHIR R4 collection/searchset Bundle importer implemented for Patient, Encounter, Medication, Observation, MedicationStatement, AllergyIntolerance and Condition.
- [x] External references, unsupported resources and unresolved patient/encounter/medication references are rejected.
- [x] Changed source snapshots are retained without replacing the canonical projection when version order is ambiguous.
- [ ] Expand FHIR profile validation and structured per-field import issues after a source profile is selected.

## M5.4 — Provenance, normalization and data quality

- [x] Original source payload, hash, source identity/version, source timestamps, received timestamp and transform version are persisted.
- [x] Patient and timeline responses expose source provenance metadata.
- [x] Duplicate imports are idempotent; changed source versions are preserved.
- [x] Source-specific freshness policy and stale flags implemented.
- [x] Observation conflict flags preserve both source records and do not select a winner.
- [x] Initial technical missing/implausible Observation flags and CSV unmapped-column flags implemented.
- [ ] Expand provenance assertions across all seven supported FHIR resources and CSV/FHIR paths.
- [ ] Expand missing/implausible technical profile coverage without introducing clinical sufficiency judgments.
- [ ] Implement unit/terminology normalization only after explicit versioned mappings are reviewed and approved. Until then original values/codes/units remain unchanged.

## M5.5 — Security and access control

- [x] Imports require integration_service and server-validated tenant/site scope.
- [x] Patient reads require clinician role and active patient-specific grant.
- [x] Grant management requires tenant_admin and same-scope active clinician membership.
- [x] synthetic_development purpose is mandatory; endpoints return 404 outside development/test.
- [x] Re-import cannot silently move a patient across site scopes.
- [x] Successful/denied reads, successful imports, grant/policy changes and failed import-service operations are audited without payload values.
- [x] PostgreSQL CI verifies forced RLS on all M5 tables under a restricted application role and tests tenant isolation on import batches.
- [ ] Expand cross-tenant, cross-site, unassigned-patient and guessed-ID negative tests across all resources and management routes.
- [ ] Extend audit coverage to malformed FHIR/CSV envelopes and pre-route authentication/role/purpose denials.

## M5.6 — Verification and exit decision

- [x] Synthetic FHIR R4 test covers Patient, Encounter, Medication, Observation, MedicationStatement, AllergyIntolerance and Condition, including MedicationStatement-to-Medication link.
- [x] Source version reconciliation test confirms changed snapshots are retained and prior projection is not overwritten when order is ambiguous.
- [x] Patient read test asserts provenance fields are exposed.
- [x] Failed import test asserts a payload-free denied audit event.
- [x] SQLite migrations and API tests passed on implementation head b16f86d.
- [x] PostgreSQL 16 restricted-role/RLS tests passed on implementation head b16f86d.
- [x] Gitleaks passed on implementation head b16f86d.
- [ ] Latest Ruff format/lint, Mypy and pip-audit checks must pass on the current head.
- [ ] Complete acceptance evidence and implementation record review before marking M5 complete.

## Non-negotiable restrictions

- Synthetic data only. No live patient records or clinic integration.
- No clinical thresholds, diagnoses, treatment, medication recommendations or rule execution.
- No production purpose policy inferred from synthetic_development.
- No auto patient matching/merging across source systems.
- No FHIR write-back, MedicationRequest or other order workflow.
- No claim of clinical sufficiency, clinical validation, regulatory clearance or production readiness.

**M5 exit gate:** reproducible synthetic import/read round-trip with source/version/hash/time/unit provenance, technical data-quality flags, patient-grant authorization and cross-tenant/site negative tests, all reproducible in CI. No M5 exit is claimed yet.
