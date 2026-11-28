# M5 acceptance checklist — Patient context and interoperability

**Status:** COMPLETE for the agreed synthetic-development engineering scope, pending PR #11 merge. This does not authorize PHI, live clinic integration or clinical use.

## M5.1 — Contract and mapping

- [x] Reviewed M5 against the original Milestone Delivery Plan and Engineering Work Structure.
- [x] Defined Patient, Encounter, Observation, Medication, MedicationStatement, AllergyIntolerance and Condition.
- [x] Kept Medication product definitions separate from MedicationStatement patient-use context. MedicationRequest/order workflows are excluded.
- [x] Defined tenant/source-system patient identity; no fuzzy or cross-source automatic patient merge.
- [x] Defined immutable source snapshots, source versions, idempotency, timestamps, hashes, transform version and source references.
- [x] Defined technical meanings for missing, conflict, stale, implausible and unmapped data-quality flags.
- [x] Owner approved the synthetic M5 contract direction in chat on 2026-11-28.

## M5.2 — Persistence and schemas

- [x] Pydantic import schemas and SQLAlchemy models implemented.
- [x] Alembic migrations 0003–0006 implemented for import batches, source records, all seven resource types, grants, quality flags and freshness policies.
- [x] Tenant-consistent foreign keys implemented for cross-resource references where applicable.
- [x] PostgreSQL ENABLE + FORCE RLS implemented and checked for all 12 M5 tenant-owned tables.
- [x] Restricted PostgreSQL application role has no superuser or BYPASSRLS privileges.
- [x] SQLite and PostgreSQL triggers reject source-record snapshot updates and deletes.
- [x] No clinical thresholds, diagnoses, medication orders, treatment recommendations or clinical sufficiency rules added.

## M5.3 — Controlled synthetic ingestion

- [x] JSON import supports the strict versioned import envelope, idempotency and atomic rollback.
- [x] Resource-specific CSV templates map all seven supported types into constrained FHIR-shaped structures.
- [x] Original CSV rows are retained as immutable source payloads; unknown columns are flagged and not added to canonical resource data.
- [x] Duplicate CSV headers and rows with more values than their header are rejected.
- [x] Offline FHIR R4 collection/searchset Bundle import supports Patient, Encounter, Observation, Medication, MedicationStatement, AllergyIntolerance and Condition.
- [x] MedicationStatement local Medication and Encounter references resolve within the same tenant/source namespace.
- [x] External references, unsupported resources and unresolved Patient/Encounter/Medication references are rejected.
- [x] FHIR Medication is a product definition, not evidence that a patient takes it. MedicationStatement remains a separate patient-context record.
- [x] No live FHIR client, remote reference fetch, transaction Bundle, EHR write-back or order workflow.

## M5.4 — Provenance, versioning and data quality

- [x] Immutable source snapshot preserves original source payload, source namespace/resource/id/version, payload SHA-256, source timestamps, server received time, import batch and transform version.
- [x] Source version defaults to a canonical source-payload hash when the source does not supply a version identifier.
- [x] Exact duplicate versions are idempotent; changed versions are retained without replacing the projection when ordering is unknown.
- [x] EffectivePeriod is stored in stable canonical JSON form; original timestamps and units are preserved without invented conversions.
- [x] Patient read and timeline responses expose source system, internal/external source IDs, source version, time fields, hash, transform and batch provenance.
- [x] Source-specific freshness policy produces stale flags only where an explicit policy exists.
- [x] Conflicting Observation values for the same patient/code/effective time are flagged; neither is selected as winner.
- [x] Technical missing/implausible Observation checks cover absent code/value, missing or non-numeric Quantity, timezone-invalid timestamps and future timestamps. These are not clinical ranges or medical plausibility scoring.
- [x] CSV unmapped-column flags preserve source rows without inserting NORTHSTAR-only marker fields into canonical FHIR-shaped resources.
- [x] Same external patient ID under different source systems creates separate patients; no cross-source auto-merge.
- [x] Original values, units and source codes remain intact. No unit or terminology conversion is applied without a reviewed, versioned mapping; this is an intentional safety boundary, not a fabricated normalization step.

## M5.5 — Authorization, tenant/site boundary and audit

- [x] Imports require integration_service membership and validated tenant/site scope.
- [x] Patient/timeline reads require clinician membership, synthetic_development purpose, matching tenant/site and an active patient-specific grant.
- [x] Tenant admins can create/revoke grants only for active clinician memberships at the patient's same scope.
- [x] Tenant-wide freshness policies require a tenant-level admin; a site-only admin cannot alter a tenant-wide policy.
- [x] Re-import cannot silently move an existing patient source identity to another site.
- [x] Cross-tenant patient UUID read is denied even when the other tenant contains a matching active grant.
- [x] Cross-site patient read is denied even when the caller has a grant for the same patient at a different site.
- [x] Patient-context operations are synthetic-development only; endpoints are disabled outside development/test.
- [x] Successful/denied patient and timeline reads, successful imports, failed import-service operations, malformed FHIR/CSV parsing, role/purpose denials and grant/policy denials are audited without payload or clinical values.
- [x] If the audit store is unavailable while recording a failed import, the API fails closed with 503 and does not accept the import.
- [x] PostgreSQL CI verifies forced RLS on all 12 M5 tables under the restricted role, verifies tenant rows are hidden across all of them, and verifies a cross-tenant write is rejected.
- [ ] Authentication/token failures, invalid tenant/site selection and JSON request-schema errors that occur before trusted tenant context/handler are not written to tenant-scoped audit records. Platform/identity-provider security telemetry for those pre-route failures remains a pre-PHI operational requirement.

## M5.6 — CI and exit decision

- [x] FHIR R4 Bundle round-trip covers all seven supported resource types, source versions, payload hashes, original payloads, timestamps, transform versions and Medication linkage.
- [x] Patient/timeline read tests verify provenance fields.
- [x] CSV contract tests cover all seven resource types, expected FHIR-shaped fields, original row retention and malformed CSV rejection.
- [x] Changed-version and source-namespace tests verify no silent overwrite or cross-source auto-merge.
- [x] Failed-import tests verify atomic rollback, payload-free audit events and fail-closed behavior when audit persistence is unavailable.
- [x] Cross-tenant, cross-site and patient-grant negative tests pass.
- [x] PostgreSQL 16 restricted-role/RLS tests pass for all M5 tables.
- [x] Ruff format/lint, Mypy and pip-audit pass.
- [x] SQLite migrations/API tests pass.
- [x] Gitleaks repository-history scan passes.
- [x] All current M5 implementation checks are green on head 545b3fc; see API CI run 46186264984 and Secret scan run 46186265011.

## Non-negotiable restrictions

- Synthetic fixtures only. No live patient records, PHI, customer data or clinic integration.
- No clinical thresholds, diagnoses, treatment, medication recommendations, prescribing or rule execution.
- No unit/terminology conversion unless a mapping is explicitly versioned and approved.
- No automatic patient matching or merging across source systems.
- No FHIR write-back, MedicationRequest or other order workflow.
- The importer's synthetic label is an assertion, not proof arbitrary submitted data is synthetic.
- No claim of full FHIR profile/implementation-guide conformance, clinical validation, regulatory clearance, security certification or production readiness.

**M5 exit decision:** the synthetic patient-context and interoperability foundation meets the engineering acceptance criteria for this constrained scope. PR #11 must be merged before the roadmap marks M5 closed. M1/M2 clinician, source-rights, regulatory and institutional gates remain open and continue to block PHI and clinical use.
