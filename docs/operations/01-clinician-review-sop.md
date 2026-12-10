# SOP 01: Clinician review of an AI draft (DRAFT)

> **DRAFT, NOT APPROVED.** Engineering template. Not for use until the named owner and the clinic sign it. No clinical validity, certification or regulator approval is implied.

## Purpose
Describe how a clinician reviews a generated draft in SYNTELIO, records a decision, and finalises it.

## Scope
Synthetic demonstration and, later, a supervised pilot only. Applies to the encounter workspace.

## Steps
1. Open the encounter. Confirm the patient identity and encounter shown in the header.
2. Read the patient context, data-quality flags and deterministic rule results. Do not rely on the draft alone.
3. Read the draft and its linked evidence. Open each citation.
4. Choose one: **Accept**, **Reject**, or **Edit**. A review note of at least 3 characters is required.
5. **Accept** finalises immediately and shows a finalisation record; **Edit** records the review only, and **Attest & Finalise** finalises after an Edit.
6. Rejected drafts are not finalised.

## Limits (must be stated to every user)
- The draft is an aid. The clinician makes every clinical decision.
- SYNTELIO does not write to any EHR, order, prescription or chart.
- Abstentions and "unable to assess" outcomes are valid results; do not override them without review.

## Open items (owner to complete)
- [TO FILL: clinic name and sign-off role]
- [TO FILL: who may review, based on the clinic's credential policy]
- [TO FILL: escalation contact]

**Approval:** [TO FILL: name, role, date] (not yet approved)
