# NORTHSTAR M6 synthetic rules demonstration

**This is an engineering fixture, not a clinical demonstration.** It contains no patient data, hypertension thresholds, diagnostic criteria, treatment advice, or real source/clinician approval.

## Run

From the API directory with the repository's Python environment installed:

```cmd
python -m demo.m6_synthetic_demo
```

The command writes a deterministic JSON report to standard output and exits non-zero when any case differs from its declared synthetic expected status.

## Cases

Nine synthetic scenarios exercise:
- applicability match and non-match;
- explicit exclusion;
- missing required input;
- quality-flag abstention;
- exact unit-token match;
- alternate allowed unit token (abstains; no conversion);
- missing unit; and
- wrong type for a unit-bearing value.

The report records the rule-pack ID/version/hash, per-case input fingerprints, expected and actual non-clinical statuses, a report digest and explicit `clinical_use_authorized=false`, `clinical_rule_logic_executed=false`, and `clinical_recommendation_generated=false`.

The fixture includes placeholder lifecycle/rights/approval metadata only to exercise the evaluator's gates in memory. It is never submitted to or stored by the API registry and is not evidence of real clearance or approval.

## Limits

Passing this demo verifies only generic deterministic software behavior against project-authored synthetic expectations. It is not a clinical benchmark, clinician-adjudicated expected-result set, medical-device validation, guideline implementation or pilot evidence.
