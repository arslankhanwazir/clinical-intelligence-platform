# M6 technical preparation — inactive rule-pack gate

**Status:** Technical scaffold only. The clinician-approved hypertension rule pack is not implemented or approved.  
**Data:** Synthetic fixtures only.  
**Date:** 29 November 2026.

## What this change provides

- Strict Pydantic metadata contracts for a future versioned rule-pack manifest.
- Explicit rule-pack lifecycle states: draft, in review, approved, retired.
- Evidence-source metadata with jurisdiction, version, locator and rights state.
- Approval metadata shape with reviewer subject, role, scope, timestamp and reference.
- Effective-date checks and a canonical SHA-256 hash of the complete manifest.
- A pure input gate that blocks non-approved, expired, rights-uncleared or incomplete packs.
- Required-field presence checks, declared value-type checks and data-quality abstention.
- Optional exact-unit contracts: a required measurement value can name its unit field and an explicit allow-list of unit tokens. Matching is exact and case-sensitive; no unit conversion or interpretation occurs.
- Unit-bearing inputs must be declared numeric; the gate rejects booleans, strings, NaN and infinity as measurement values.
- Explicit result categories for missing values, invalid value types, missing units, unlisted units and quality flags on either the value or its unit.
- A successful result means only that metadata gates, required-field presence, configured value types and exact-unit checks passed. It is not a clinical result, diagnosis, risk category, treatment recommendation or clearance to act.

## What this does NOT provide

- No hypertension threshold, diagnostic criterion, treatment target, medication, dose, triage or urgency rule.
- No clinical interpretation, range check, dimensional analysis or unit conversion.
- No persistence, API endpoint, UI, role enforcement, audit integration, signature verification or credential verification for approvals yet.
- No automatic source-rights verification. The cleared state is metadata that must later be backed by recorded evidence of permission/licence.
- No clinical or regulatory approval and no authorization for PHI or live care.
- No inference that a source is commercially reusable merely because its URL is public.

The approval metadata model is not proof that a real qualified clinician approved anything. The pure engine can validate that an approval record is present and scoped to the pathway; a future authenticated workflow must derive the approver identity and authority from trusted server-side identity/membership and retain the supporting signed record. The API must never accept client-supplied approval status as authoritative. The synthetic test fixture uses placeholder approval metadata only and is not a real approval.

## Execution contract

The function `evaluate_input_requirements(pack, context, as_of=...)` accepts:
- `values`: a nested dictionary of input values;
- `quality_flags`: a mapping from dotted input path to a list of non-empty flag codes.

A `RequiredInput` declares a `value_type` (`any`, `number`, `string`, `boolean`, `object` or `array`). A unit-bearing input must use `value_type="number"` and may declare:
- `unit_path`: the dotted path to the corresponding unit field;
- `accepted_units`: a non-empty allow-list of exact unit tokens.

The unit path and allow-list must be supplied together and the unit path must differ from the value path. Duplicate, blank or untrimmed tokens are rejected by schema validation. Numeric unit-bearing values must be finite; booleans are not accepted as numbers. The engine does not normalize case, convert units or infer equivalence. Real clinical unit tokens and conversions remain unconfigured until an approved rule specification and source mapping exist.

The engine returns one of:
- `blocked`: pack lifecycle, effective dates, source rights or approval metadata does not satisfy the gate;
- `not_evaluable`: a required value/unit is absent, has an invalid declared type, a unit is not explicitly allowed, or required data has a quality flag;
- `input_requirements_satisfied`: all neutral metadata, presence, declared value-type and exact-unit checks passed.

The returned `clinical_rule_logic_executed` field is always `false`. Patient values are never copied into the result.

## Tests

Synthetic unit tests cover:
- draft-pack blocking;
- source-rights blocking;
- missing-input abstention;
- stale/conflicting input blocking;
- zero and false as present values;
- expired-pack blocking;
- deterministic manifest hashing;
- exact allow-listed unit token handling;
- missing and unlisted unit abstention;
- quality flags on required unit fields;
- nonnumeric, boolean and non-finite measurement rejection;
- malformed quality-flag contract rejection;
- invalid unit-contract schema rejection, including identical value/unit paths;
- ensuring submitted values do not appear in gate results.

These tests prove only deterministic software behavior on synthetic fixtures. They do not prove clinical correctness, analytical validation for a medical purpose, clinical validation, or regulatory conformity.
