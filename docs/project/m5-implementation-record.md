# M5 implementation record — synthetic patient context

**Status:** Engineering acceptance criteria met for the constrained synthetic-development scope. PR #11 merged to main as 1be320b. No PHI or clinical use is authorized.

## Implemented

- SQLAlchemy domain models and Alembic migrations 0003–0006 for import batches, immutable source records, Patient, Encounter, Observation, Medication, MedicationStatement, AllergyIntolerance, Condition, patient access grants, data-quality flags and source freshness policies.
- FHIR Medication product definitions are distinct from MedicationStatement patient-use records. No MedicationRequest, prescribing or order workflow.
- PostgreSQL ENABLE + FORCE RLS on all 12 M5 tenant-owned tables, explicit least-privilege grants for the restricted application role, and tests that seed/read every table under two tenants.
- PostgreSQL restricted role is confirmed neither superuser nor BYPASSRLS. Audit-event UPDATE/DELETE privileges are denied.
- SQLite/PostgreSQL triggers reject source_records UPDATE/DELETE.
- Synthetic JSON import, seven resource-specific CSV templates and offline FHIR R4 collection/searchset Bundle import for seven resource types.
- CSV mapping emits constrained FHIR-shaped structures. Original CSV row is retained in SourceRecord; unmapped columns create a data-quality flag and are not placed as custom keys in the canonical resource projection.
- Duplicate CSV headers and extra data cells beyond header length are rejected.
- Only local Patient/Encounter/Medication references are resolved; no remote fetch, live FHIR server, live HIS/EHR integration or write-back.
- Source snapshot stores original payload, canonical SHA-256, source system/resource/id/version, source lastUpdated/recorded/effective time, received time, import batch and transform version.
- If no source version is supplied, the canonical payload hash becomes the stable version key. Idempotent replay returns the original batch; reusing an idempotency key with a different payload returns conflict.
- Changed source snapshots are retained. If version order is not known, the previous canonical projection is left unchanged and a conflict/reconciliation flag is added.
- Same external patient identifier from different source systems creates separate patient identities. No fuzzy or cross-source matching.
- Existing patient identity cannot move across site scope during re-import.
- Patient and timeline reads require clinician membership, synthetic-development purpose, validated tenant/site and active patient-specific grant. Patient grants require an active clinician membership at the exact patient scope.
- Tenant-wide freshness policy updates require a tenant-level admin. Site-only tenant_admin membership cannot change a tenant-wide policy.
- Patient and timeline responses expose source system, internal/external source IDs, source version, lastUpdated/recorded/effective time, server received time, payload SHA-256, transform version and import batch.
- Source-specific stale flags require an explicit source/resource freshness policy. Observation conflicts preserve both source records and do not select a winner.
- Technical Observation missing/implausible flags cover missing code/value, absent/non-numeric Quantity, timezone-invalid timestamps and future timestamps. They do not score clinical plausibility or clinical sufficiency.
- CSV unmapped columns create visible non-clinical data-quality flags.
- Successful/denied patient and timeline reads, successful imports, import-service failures, malformed FHIR/CSV parsing, role/purpose denials and grant/policy denials are audited without payload or clinical values. Audit-store failure during failed-import recording returns 503 and prevents acceptance.

## Deliberate limitations and gates

1. **No normalization is applied without a reviewed mapping.** Original codes, values, units and timestamps are preserved. normalized_value/normalized_unit remain unset until source-specific terminology and unit conversion mappings have explicit versioning and approval. The system does not invent UCUM conversions, terminology crosswalks, reference ranges or clinical thresholds.
2. **Constrained FHIR R4 subset, not full conformance.** Supported resource types, Bundle modes, essential resource fields and local references are checked and tested. No FHIR validator/profile package or national implementation guide has been selected or approved. A future source onboarding must choose its profile and extend validation against that profile.
3. **CSV templates are explicit mapping contracts, not arbitrary schema inference.** Unknown columns are retained in source provenance and raised as unmapped flags.
4. **Pre-tenant-context audit limitation.** Authentication/token failures, invalid tenant/site selection and JSON request-schema errors rejected before a trusted tenant context/handler are not written to tenant-scoped audit records. Identity-provider/API-edge security telemetry for these failures is required before PHI.
5. The synthetic classification is an importer assertion; it cannot establish that arbitrary submitted content is truly synthetic. Keep endpoints disabled outside development/test and do not expose them publicly or use them for PHI.
6. M1/M2 qualified-clinician, target-clinic workflow, source-rights/licensing, regulatory and institutional approvals remain open. This M5 implementation does not clear those gates.
7. No M6 clinical rules, M7 evidence library, M8 model synthesis, M9 frontend clinical workspace, live integration, production deployment or clinical-use authorization is included.

## Verification evidence

- Latest code-tested head: 545b3fc881faf954ac2d246b396e1f00a61379c4.
- NORTHSTAR API CI run 46186264984: quality-checks (Ruff format/lint, Mypy, pip-audit), SQLite migrations/API tests and PostgreSQL 16 restricted-role/RLS tests all succeeded.
- Secret scan run 46186265011: Gitleaks repository-history scan succeeded.
- SQLite suite includes FHIR/CSV/JSON import and read behavior, source-version reconciliation, source namespace identity, atomic rollback, malformed-import audit, audit-store failure, patient grant/purpose/role denial and cross-tenant/site negative tests.
- PostgreSQL CI tests forced RLS and tenant filtering/write denial across all 12 M5 tables under the restricted application role.

## M5 exit decision

**Engineering exit accepted for the synthetic-only M5 scope.** This is not a clinical, regulatory, privacy, PHI or production approval. PR #11 merged to main as 1be320b; M5 is complete on main for the synthetic-only engineering scope.
