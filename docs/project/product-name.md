# Product name and naming controls

**Decision date:** 12 December 2026  
**Public-facing product name:** **SYNTELIO**  
**Repository:** `clinical-intelligence-platform`  
**Category:** clinician-oriented clinical-intelligence and decision-support engineering platform

## Naming decision

Use **SYNTELIO** in user-facing product surfaces, repository descriptions, acquisition materials and current documentation. The previous name **Project Northstar** was an internal working codename; it is not the current product brand.

The public-facing name is a product naming decision only. It does not establish trademark registration, ownership, domain availability, exclusivity or freedom to operate. Trademark and domain clearance have **not** been completed. Do not claim that the name is registered, legally cleared or exclusively available.

## Technical compatibility identifiers

Some internal identifiers still contain `northstar`, including package names, OIDC client identifiers, local database filenames, environment/configuration names, metrics, migrations, schema history and tests. These are legacy technical identifiers, not product names.

Do not perform a blind global replacement. Any future technical rename must identify affected deployments, database files, identity-provider clients, migration history, telemetry consumers, scripts, package-lock references and tests; preserve backwards compatibility or provide an explicit migration where needed.

## Product scope is unchanged

The name change does not alter intended use, system capability, clinical safety boundaries or approval status. SYNTELIO remains a preclinical, synthetic-data engineering demonstrator. It is not approved for patient care; no clinician-approved clinical rule pack or guideline corpus exists; and the AI draft path remains fixed to synthetic case `SYNTH-CASE-001` with `patient_link: not_linked`.
