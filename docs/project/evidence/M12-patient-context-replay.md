# M12 patient/encounter context replay — merged engineering evidence

**Status:** implemented and merged on `main` (12 December 2026 baseline).  
**Scope:** synthetic-only patient/encounter context engineering; not clinical decision support approval.

## Merged increments

- **PR #61:** grant-scoped multi-patient selection and synthetic context fingerprints.
- **PR #62:** immutable, tenant-scoped, encounter-linked context snapshot with schema version and canonical SHA-256 digest; replay reads the stored snapshot rather than silently reconstructing it from changed source records.
- **PR #69:** compares a stored synthetic encounter snapshot with current source records and classifies added, changed, missing, ambiguous and unchanged records without clinical interpretation.
- **PR #70:** persists bounded comparison artifacts and digests in the tenant audit chain; readback rechecks the active patient grant and verifies the saved digest.
- **PR #72:** SQLite and PostgreSQL 16 regression verifies two synthetic patients, three encounters, cross-patient/encounter denial and independent grant revocation.
- **PR #73:** saved comparison history can be rediscovered and reopened after a replay/browser reload; list responses contain receipt/count metadata rather than full resource payloads.

## Deliberate clinical boundary

This is a synthetic, non-clinical context capture and comparison workflow only. It does not interpret facts, select a clinical rule, retrieve clinical evidence for a selected patient, or make a care recommendation.

E8 input mapping remains **NOT APPROVED**. A qualified clinician must define and approve the permitted fields, terminology/code systems, units/conversions, freshness rules, missing/conflicting-data behaviour, intended population/exclusions and sign-off authority before stored patient context can become clinical rule inputs.

The AI draft workflow remains separate and fixed to the server-owned synthetic case `SYNTH-CASE-001`. It is not linked to a selected or stored patient and the lineage response must continue to report `patient_link: not_linked`. This context replay is not a complete AI Decision Replay and is not clinical validation.

## Verification and remaining boundary

The cited API and Playwright/axe tests exercise synthetic fixtures. PostgreSQL 16 restricted-role/RLS tests provide CI evidence for isolation; they do not establish a live customer deployment. No clinician-approved clinical rule pack, approved guideline corpus, clinical validation, live customer EHR integration or authorised pilot is represented by this work.
