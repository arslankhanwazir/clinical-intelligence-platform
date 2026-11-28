# M5 implementation record — synthetic patient context

**Status:** Implementation in progress. M5 exit is not claimed. Synthetic data only.

## Implemented

- SQLAlchemy domain models and Alembic migrations 0003-0006 for import batches, immutable source records, Patient, Encounter, Observation, Medication, MedicationStatement, AllergyIntolerance, Condition, patient access grants, data-quality flags and source-specific freshness policies.
- FHIR Medication is stored as a product definition, separate from MedicationStatement. A MedicationStatement may link to a Medication resource; neither resource creates a prescription or order.
- PostgreSQL ENABLE + FORCE ROW LEVEL SECURITY for every M5 tenant-owned table, including Medication and source freshness policies. Restricted CI role receives explicit least-privilege grants. SQLite and PostgreSQL triggers reject source-record snapshot updates/deletes.
- Synthetic JSON import, resource-specific CSV mapping into canonical FHIR-shaped resources, and offline FHIR R4 collection/searchset Bundle import for Patient, Encounter, Medication, Observation, MedicationStatement, AllergyIntolerance and Condition.
- Local-only reference resolution; no remote FHIR reference fetch, live HIS/EHR connection, FHIR server or write-back.
- Original source payload snapshot, canonical SHA-256, source system/resource/id/version, source update/recorded/effective timestamps, server received timestamp, import batch and transform version.
- Idempotent batch replay; reuse of an idempotency key with a different payload returns conflict. Exact duplicate source versions do not create a second projection.
- Changed source snapshots are retained. If version ordering cannot be established, a conflict/reconciliation flag is created and the prior canonical projection is left unchanged rather than guessing which version wins.
- Patient source identity is scoped by tenant and source namespace. No fuzzy or cross-source patient matching. A patient cannot be silently moved between site scopes during re-import.
- Patient and timeline reads require clinician role, synthetic-development purpose, validated tenant/site and active patient-specific grant. Tenant-admin grant creation/revocation checks target clinician membership at the same scope.
- Source-specific stale flags require an explicitly configured source/resource freshness policy. Observation conflicts are flagged without selecting a winner. Initial technical missing/implausible flags and CSV unmapped-column flags are exposed.
- Patient and timeline read provenance includes source-version and payload-hash metadata. Original source payloads are not placed in audit metadata or ordinary error responses.
- Successful import/read, denied read, grant/policy changes and failed import-service operations are audited without payload or clinical values in audit metadata. Pre-route role/purpose denials and FHIR/CSV envelope parsing failures still need broader audit coverage.
- M5 endpoints are disabled outside development/test. The synthetic classification remains an importer declaration, not proof that arbitrary submitted content is synthetic.

## Deliberately deferred / remaining

1. No approved terminology mapping or unit-conversion mapping exists. Therefore, no clinical terminology normalization, unit conversion, threshold, reference range or clinical interpretation is invented. Original codes, values, units and timestamps are retained. Add normalization only through explicit, versioned, reviewed mappings.
2. Technical missing/implausible checks currently cover a narrow set of Observation cases. Expand only against an explicit technical profile; do not treat this as clinical completeness.
3. Provenance assertions need broader resource-by-resource tests for source id/version/hash, original payload, effective/recorded/received timestamps, transform version and CSV source-row preservation.
4. Cross-tenant/site negative tests need broader coverage across each patient-context resource, grant and policy endpoint. PostgreSQL CI currently asserts forced RLS on all M5 tables and exercises tenant isolation on import batches; this is not a full proof for every table/route.
5. Failed import-service operations are audited after rollback with tenant context restored for PostgreSQL RLS. Malformed FHIR/CSV envelope parsing and pre-route authentication/role/purpose denials still need complete audit coverage.
6. FHIR profiles and source-specific mapping guides have not been approved. The adapter is a constrained synthetic R4-shaped import, not a claim of full FHIR conformance or a nationally adopted implementation guide.
7. No frontend clinical workspace (M9), clinical rules (M6), evidence library (M7), model synthesis (M8), PHI, live integration, production deployment or clinical-use authorization.

## Verification evidence

- SQLite migration and API test job passed on implementation head b16f86d; PostgreSQL 16 restricted-role/RLS security job passed on the same head.
- Gitleaks repository-history scan passed on the same head.
- Ruff format check was still failing on a single test-file blank-line formatting issue on b16f86d; that was corrected in the subsequent commit. The next CI run must confirm Ruff, Ruff lint, Mypy and pip-audit.
- Passing CI is necessary but not sufficient for M5 exit.

## M5 exit decision

**Not complete.** Exit requires the full acceptance checklist, successful latest CI for all quality/SQLite/PostgreSQL/Gitleaks jobs, and reproducible synthetic import/read/provenance/security evidence. M1/M2 clinician, source-rights, regulatory and institutional gates remain separate and continue to block clinical use and PHI.
