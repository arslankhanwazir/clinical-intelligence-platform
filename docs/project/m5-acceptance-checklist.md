# M5 acceptance checklist — Patient context and interoperability

**Reference:** M5 in the original Milestone Delivery Plan and the canonical patient-context model, data-flow and interoperability sections in the Engineering Work Structure.

**Status:** IMPLEMENTATION IN PROGRESS. Core synthetic import, provenance, freshness/conflict flags, grants and CI checks are implemented; M5 exit is not claimed.

## M5.1 — Contract and mapping

- [x] Reviewed the M5 milestone card and engineering data-flow, core entity, provenance and interoperability requirements against the original PDFs.
- [x] Drafted m5-data-contract.md covering canonical Patient, Encounter, Observation, MedicationStatement, AllergyIntolerance and Condition records.
- [x] Defined the medication boundary: MedicationStatement is patient medication-use context; MedicationRequest/order workflows are excluded.
- [x] Defined source provenance, immutable versions, idempotency, tenant/site identity, reference resolution and synthetic-only purpose policy.
- [x] Defined non-clinical meanings for missing, conflict, stale, implausible and unmapped data-quality flags.
- [x] Product owner accepted the M5 contract direction in chat (2026-11-28); implementation proceeded without requesting repeated approvals.

## M5.2 — Persistence and schemas

- [x] Pydantic import envelope schemas and initial API contract tests implemented.
- [x] SQLAlchemy models and Alembic migrations 0003 and 0004 implemented for import batches, source records, patient context, grants, data-quality flags and source-specific freshness policies.
- [x] Tenant-scoped references and PostgreSQL RLS policies added for all M5 tenant-owned tables; forced-RLS CI assertions added. Resource-specific cross-site/negative tests remain open.
- [x] Source payload hashes and original payloads retained; source-record versions are protected by SQLite/PostgreSQL no-update/no-delete triggers.
- [x] No clinical thresholds, terminology inferences or automatic patient merges introduced.

## M5.3 — Controlled synthetic ingestion

- [x] JSON import implemented with strict envelope validation, transaction rollback on failure and idempotency handling.
- [x] Resource-specific CSV import path and transform version implemented; unmapped CSV columns are surfaced as data-quality flags. Broader FHIR profile mapping remains open.
- [x] Offline FHIR R4 collection/searchset Bundle importer implemented for the six supported resource types; no remote reference fetching.
- [x] Unsupported resource types, malformed records and unresolved/external patient references are rejected; broader structured per-field issues remain open.
- [x] Same-request retries are idempotent; source snapshots retain changed versions. Projection-version and timeline behavior still needs broader tests.

## M5.4 — Provenance, normalization and data quality

- [x] Original values, units, source timestamps, effective times and transform versions are retained. No normalized-unit conversion is implemented because no reviewed conversion mapping is approved.
- [x] Unit conversion is deliberately deferred until an explicit, versioned and reviewed mapping exists; original units remain preserved.
- [x] Initial missing/implausible Observation flags, Observation conflict flags, configurable source-specific stale flags and CSV unmapped-column flags implemented. Broader field/resource coverage remains open.
- [x] Conflicting Observations with the same patient, code and effective time are flagged without choosing a winner or asserting clinical sufficiency.
- [x] Original date-only/partial-precision timestamp strings are preserved; freshness evaluation skips values without an explicit offset-aware timestamp.

## M5.5 — Security and access control

- [x] Import endpoints require integration_service role and server-validated tenant/site context.
- [x] Patient reads require clinician role and an active patient-specific grant.
- [x] synthetic_development purpose is mandatory and endpoints are disabled outside development/test.
- [ ] Cross-tenant, cross-site, unassigned-patient and guessed-ID negative tests pass.
- [x] Successful imports, policy/grant changes, and patient/timeline read success/denial are audited without payloads or clinical values. Failed import and pre-route role/purpose denials remain outside current audit coverage.
- [x] PostgreSQL CI verifies forced RLS on all M5 tables and tenant isolation for import batches under the restricted role; resource-specific isolation tests remain open.

## M5.6 — Verification and exit decision

- [x] A synthetic FHIR R4 Bundle test imports all six supported resource types and verifies patient, encounter and clinical projections plus encounter linkage.
- [ ] Source ID, source version, original payload/hash, units, timestamps and transformation version are traceable.
- [ ] Missing and conflict cases are surfaced; stale, implausible and unmapped test cases are covered.
- [x] Migrations apply cleanly in SQLite and PostgreSQL CI.
- [x] Ruff, Mypy, pip-audit, SQLite, PostgreSQL restricted-role/RLS and Gitleaks checks pass on tested implementation head c0aefd5 (CI run 46175998010; Gitleaks run 46175997995).
- [ ] M5 acceptance evidence and implementation record reviewed; owner explicitly accepts milestone completion.

## Non-negotiable restrictions

- Synthetic data only. No live patient records or clinic integration.
- No clinical thresholds, diagnoses, treatment, medication recommendations or rule execution.
- No production patient API purpose policy inferred from the synthetic-development value.
- No auto patient matching or merging across source systems.
- No FHIR write-back, MedicationRequest or other order workflow.
- No claim of clinical sufficiency from data-quality completeness.

**M5 exit gate:** remaining requirements include full source/version/hash/time/unit provenance assertions, missing and implausible flag tests, expanded tenant/site negative tests, complete import-denial auditing, and review of source/profile normalization boundaries. Condition is included in the canonical context model. No M5 exit is claimed yet.
