# E8: proposed input mapping for linking stored patient data to drafts (DRAFT for clinician review)

> **DRAFT. Not approved.** This document lists questions for a qualified clinician. It sets no clinical thresholds, chooses no rules and approves no source. Engineering cannot complete E8 until the clinician answers each question in writing.

## Why this is blocked
Today, AI drafts use a fixed synthetic case. The stored patient context (fingerprinted, see PR #25) is not yet an input to any draft. Connecting the two changes which clinical inputs the rules accept, so the clinician must decide the mapping first.

## Questions for the clinician
1. **Which stored fields are rule inputs?** For example: blood pressure readings, medicines, allergies, conditions. List each one.
2. **Which code systems and units are accepted?** State the required coding and the units, and whether any conversion is allowed.
3. **Time window:** how old can a reading be before it is treated as stale? (Engineering will not choose this value.)
4. **Missing input:** what should happen when a required field is absent? Options: block the draft, abstain, or show a flag. The clinician chooses.
5. **Conflicting input:** when two readings disagree, what should happen? The clinician chooses.
6. **Population:** which patients are in scope, and which are excluded?
7. **Sign-off:** who approves the final mapping, and how is the approval recorded?

## What engineering will do after written answers
- Implement only the mapping the clinician has approved, with a test for each rule.
- Record the approved mapping version on every draft run.
- Add a test showing that changing a stored value changes the run's context fingerprint.
- Keep the synthetic fixture path available for demonstrations.

## What is not decided here
Clinical thresholds, treatment targets, guideline sources, and whether a draft is clinically safe. These belong to the clinician and the clinical governance process.

**Clinician reviewer:** [TO FILL: name, role, credentials, conflict-of-interest declaration]
**Date of written answers:** [TO FILL]
**Approval status:** NOT APPROVED
