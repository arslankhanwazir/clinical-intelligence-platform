# M6 technical preparation — inactive rule-pack gate

**Status:** Technical scaffold only. M6 clinical rule pack is not implemented or approved.  
**Data:** Synthetic fixtures only.  
**Date:** 29 November 2026.

## What this change provides

- Strict Pydantic metadata contracts for a future versioned rule-pack manifest.
- Explicit rule-pack lifecycle states: draft, in review, approved, retired.
- Evidence-source metadata with jurisdiction, version, locator and rights state.
- Approval metadata shape with reviewer subject, role, scope, timestamp and reference.
- Effective-date checks and a canonical SHA-256 hash of the complete manifest.
- A pure input-presence gate that blocks non-approved, expired, unlicensed or incomplete packs.
- A not-evaluable result when required inputs are missing or have quality flags.
- A successful result only means neutral required-input presence checks passed. It is not a clinical result, diagnosis, risk category, treatment recommendation or clearance to act.

## What this does NOT provide

- No hypertension threshold, diagnostic criterion, treatment target, medication, dose, triage or urgency rule.
- No clinical interpretation of values, units or trends.
- No persistence, API endpoint, UI, role enforcement, audit integration, signature verification or credential verification for approvals yet.
- No automatic source-rights verification. The cleared state is metadata that must later be backed by recorded evidence of permission/licence.
- No clinical or regulatory approval and no authorization for PHI or live care.
- No inference that a source is commercially reusable merely because its URL is public.

The approval metadata model is not proof that a real qualified clinician approved anything. The pure engine can validate that an approval record is present and scoped to the pathway; a future authenticated workflow must derive the approver identity and authority from trusted server-side identity/membership and retain the supporting signed record. The API must never accept client-supplied approval status as authoritative.

## Execution contract

The function `evaluate_input_requirements(pack, context, as_of=...)` accepts:
- `values`: a nested dictionary of input values;
- `quality_flags`: a mapping from dotted input path to one or more quality flags.

It returns one of:
- `blocked`: pack lifecycle, effective dates, source rights or approval metadata does not satisfy the gate;
- `not_evaluable`: a required input is absent, empty, or has a data-quality flag;
- `input_requirements_satisfied`: all neutral presence checks passed.

The returned `clinical_rule_logic_executed` field is always `false`. Patient values are never copied into the result.

## Tests

Synthetic unit tests cover:
- draft-pack blocking;
- source-rights blocking;
- missing-input abstention;
- stale/conflicting input blocking;
- zero and false as present values;
- expired-pack blocking;
- deterministic manifest hashing.

These tests prove only deterministic software behavior on synthetic fixtures. They do not prove clinical correctness, analytical validation for a medical purpose, clinical validation, or regulatory conformity.
