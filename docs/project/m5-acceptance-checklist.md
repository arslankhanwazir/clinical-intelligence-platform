# M5 acceptance checklist — Patient context and interoperability

**Reference:** M5 in the original Milestone Delivery Plan and the canonical patient-context model, data-flow and interoperability sections in the Engineering Work Structure.

**Status:** CONTRACT DRAFT PREPARED; IMPLEMENTATION NOT YET VERIFIED. Synthetic data only.

## M5.1 — Contract and mapping

- [x] Reviewed the M5 milestone card and engineering data-flow, core entity, provenance and interoperability requirements against the original PDFs.
- [x] Drafted m5-data-contract.md covering canonical Patient, Encounter, Observation, MedicationStatement, AllergyIntolerance and Condition records.
- [x] Defined the medication boundary: MedicationStatement is patient medication-use context; MedicationRequest/order workflows are excluded.
- [x] Defined source provenance, immutable versions, idempotency, tenant/site identity, reference resolution and synthetic-only purpose policy.
- [x] Defined non-clinical meanings for missing, conflict, stale, implausible and unmapped data-quality flags.
- [ ] Product owner reviews and accepts this M5 contract before schema/API code is frozen.

## M5.2 — Persistence and schemas

- [ ] Pydantic input/output schemas implemented and contract tests added.
- [ ] SQLAlchemy models and Alembic migrations implemented for import batches, source records, patient context, grants and data-quality flags.
- [ ] Tenant consistency, composite references and PostgreSQL RLS added for every tenant-owned table.
- [ ] Source payload hashes and original source values retained; source-record versions immutable.
- [ ] No clinical thresholds, terminology inferences or automatic patient merges introduced.

## M5.3 — Controlled synthetic ingestion

- [ ] JSON import implemented with strict schema and atomic batch behavior.
- [ ] Resource-specific CSV templates and mapping version implemented.
- [ ] Synthetic FHIR R4 Bundle importer implemented for the agreed supported resources.
- [ ] Unsupported resource types, malformed records and unresolved references return structured errors.
- [ ] Duplicate/retry imports are idempotent; changed source versions do not erase history.

## M5.4 — Provenance, normalization and data quality

- [ ] Original and normalized values, units, source timestamps, effective times and transform versions preserved.
- [ ] Unit conversion uses only explicit, versioned and tested mappings.
- [ ] Missing/conflict/stale/implausible/unmapped data-quality states implemented exactly as the contract defines.
- [ ] Conflicting values remain visible; no automatic winner or clinical sufficiency decision.
- [ ] Date-only/partial-precision timestamps are not silently expanded or shifted.

## M5.5 — Security and access control

- [ ] Import endpoints require integration-service role and server-derived tenant/site.
- [ ] Patient reads require clinician role and explicit patient-specific access grant.
- [ ] Synthetic-development purpose policy is mandatory for M5 endpoints.
- [ ] Cross-tenant, cross-site, unassigned-patient and guessed-ID negative tests pass.
- [ ] Every import and read outcome is audited without storing patient payloads or values in audit metadata.
- [ ] PostgreSQL RLS and restricted-role tests cover all new tables.

## M5.6 — Verification and exit decision

- [ ] Synthetic Patient, Encounter, Observation, MedicationStatement, AllergyIntolerance and Condition fixtures round-trip reproducibly.
- [ ] Source ID, source version, original payload/hash, units, timestamps and transformation version are traceable.
- [ ] Missing and conflict cases are surfaced; stale, implausible and unmapped test cases are covered.
- [ ] Migrations apply cleanly from an empty database in SQLite and PostgreSQL CI.
- [ ] Ruff, Mypy, pip-audit, SQLite, PostgreSQL and Gitleaks checks pass.
- [ ] M5 acceptance evidence and implementation record reviewed; owner explicitly accepts milestone completion.

## Non-negotiable restrictions

- Synthetic data only. No live patient records or clinic integration.
- No clinical thresholds, diagnoses, treatment, medication recommendations or rule execution.
- No production patient API purpose policy inferred from the synthetic-development value.
- No auto patient matching or merging across source systems.
- No FHIR write-back, MedicationRequest or other order workflow.
- No claim of clinical sufficiency from data-quality completeness.

**M5 exit gate:** reproducible synthetic round-trip of patient, encounter, observation, medication and allergy records with traceable source/time/unit provenance and surfaced missing/conflict cases. Condition is included in the canonical context model as required by the Engineering Work Structure. No M5 exit is claimed in this draft.
