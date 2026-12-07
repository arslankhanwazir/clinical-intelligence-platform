# ADR-0002: patient-facing audit of access to their data (design only)

Status: PROPOSED. Counsel review required before any build.
Date: 3 Dec 2026
Scope: design only. No patient portal, no patient login, no consent enforcement is built by this ADR.

## Context
The idea: a patient can see who accessed or used their data, for what purpose and for what period, and can revoke access.
Current state (verified in code on `main`):
- `PatientAccessGrant` (patient_context/models.py) grants STAFF access to a patient, with a site, a validity window and a status.
- `DELETE /access-grants/{id}` lets staff revoke a grant.
- The audit ledger records actions with actor, tenant, action and resource (audit/ledger).
- No patient role, no consent record, no purpose field, no patient-readable log, no patient login.
Legal position (from the master plan): Pakistan's Personal Data Protection Bill 2023 was withdrawn from committee; the National Data Governance Policy is still moving toward final. Counsel must confirm the rules in force before any patient-facing consent is built.

## Decision (proposed, design only)
1. Record PURPOSE on every access to patient context: a required code (for example `care_delivery`, `clinician_review`, `integration_import`, `audit_review`). Reads without a purpose are refused. This is data collection only, and it is safe to build before counsel reviews.
2. Record PERIOD: the grant window (`valid_from`, `valid_until`) already exists for staff grants; reuse it for patient-visible windows.
3. Build a clinician-side, read-only "access history" for one patient, filtered from the existing audit ledger by patient reference. This is not patient-facing.
4. Defer patient-facing consent, patient login and patient revocation until: counsel confirms the legal basis, a patient identity realm exists in the identity provider, and the consent wording is approved by the clinical lead.

## Consequences
- Purpose becomes a required field on access. This is a behaviour change for the API and needs its own step and tests.
- Accessor identity shown to a patient must be role-level where the law or the clinic requires it, not a named staff member by default. This is an open decision for counsel.
- No patient ever sees data from another patient. Patient-facing views would filter by the authenticated patient reference only.

## Open questions for counsel and the clinic
- Lawful basis for processing, and whether patient consent is required or only notice.
- Whether staff identities may be shown to patients, and in what form.
- Retention period for access history.
- How a patient proves identity before seeing their history.

## What this ADR does NOT do
- It does not make a legal or privacy claim. It records the design intent and the open questions.
- It does not claim the feature exists. The verified current state is listed above.
