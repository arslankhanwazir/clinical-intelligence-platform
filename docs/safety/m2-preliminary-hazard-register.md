# M2 preliminary clinical-safety hazard register

**Status:** Preliminary hazard identification only. Not a completed clinical risk analysis or safety case. No probability, severity or acceptability score is assigned because a qualified clinical safety reviewer is not yet available.

| ID | Hazardous situation / cause | Potential harm | Proposed design controls to review | Evidence still required |
|---|---|---|---|---|
| H-001 | Wrong patient or encounter selected/matched; duplicate or ambiguous identifiers. | Information from another person is used in a clinical review. | Explicit identity confirmation; tenant/site and relationship authorization; show source identifiers; block ambiguous matches. | Clinic identity workflow; clinician review; negative matching tests. |
| H-002 | Missing, stale, conflicting or implausible observations/context are hidden or treated as current. | Clinician sees an inaccurate picture of the patient. | Display missing/conflict/freshness states; show effective and received times; no silent fill; abstain when required data rules are not approved. | Clinician-defined data requirements and validated test cases. |
| H-003 | Unit, code, time-zone or mapping error during import/normalization. | Incorrect value or chronology shown. | Preserve raw source values and units; validated mappings; explicit conversion record; reject unknown units/codes. | Approved data dictionary, integration contract tests, clinician-reviewed cases. |
| H-004 | Outdated, wrong-jurisdiction, unlicensed or unapproved source is retrieved or used. | Incorrect or unauthorized clinical information influences review. | Versioned source registry; rights gate; jurisdiction and effective-date metadata; block stale/unapproved sources. | Clinician source approval and rights-holder permission. |
| H-005 | A clinical rule is incomplete, misinterpreted, misimplemented or applied outside approved scope. | Incorrect decision support is displayed. | Rule approval lifecycle; deterministic implementation; clinician-approved expected cases; explicit exclusions; version pinning and rollback. | Signed rule specifications and independently checked test results; no rules currently authorized. |
| H-006 | Generated summary invents facts, misstates context or cites a source that does not support the claim. | Clinician may rely on false or misleading content. | Structured output; source/fact binding; claim-to-source verification; no unsupported assertion; visible abstention. | Synthetic adversarial tests and later clinician evaluation. |
| H-007 | Clinician over-trusts fluent output or mistakes a data-quality indicator for clinical sufficiency. | Inappropriate reliance or missed clinical context. | Clear draft labels; show source facts and limitations; never label data as clinically adequate absent approved criteria; clinician remains decision-maker. | Human-factors/usability review with clinicians. |
| H-008 | Excluded patient/presentation enters the workflow. | Product used outside its evaluated and approved population. | Scope gate based only on clinician-approved criteria; visible excluded/unsupported state; route back to existing workflow. | Clinician-defined exclusions and tests. |
| H-009 | Review/attestation event is lost, misattributed or mistaken for official HIS/EHR sign-off. | Incomplete or misleading record of who reviewed what. | Record actor, tenant, timestamp, artifact/version and action; clear “NORTHSTAR review record only” wording; no official-record write-back in v1. | Audit tests and clinic workflow validation. |
| H-010 | Unauthorized user or cross-tenant access exposes or changes patient context. | Privacy breach or unauthorized clinical influence. | Server-side authorization; least privilege; tenant/site isolation; MFA for privileged roles; security tests and audit alerts. | Threat model, penetration/security tests and access-control test results. |
| H-011 | PHI enters logs, telemetry, screenshots, demo data or support exports. | Confidentiality breach and legal/institutional exposure. | Synthetic-only development; data minimization; redaction; access controls; retention policy; secret/data scans. | Data-flow review, privacy assessment and deployment tests. |
| H-012 | Service, data source, verifier or audit dependency fails or is delayed. | Incomplete or stale draft may be mistaken for current; workflow disruption. | Fail closed; visible unavailability/freshness; no acceptance without required verification/audit; existing clinical process remains fallback. | Failure-mode tests and clinic-approved fallback procedure. |
| H-013 | Rule/source/model configuration changes without approval or traceability. | Behaviour changes unexpectedly and cannot be reconstructed. | Signed/versioned release records; role separation; immutable change history; rollback; source/model version captured. | Change-control evidence and audit-integrity tests. |

## Risk-rating instruction

A qualified clinical safety reviewer must define the severity/likelihood scales, harm severity, risk acceptability criteria, residual-risk decisions and required mitigations with reference to the actual intended use and operating environment. Engineering must not invent scores or mark residual risk acceptable.

## Engineering refresh (8 Dec 2026)

Engineering added the controls below. **This is not a risk rating.** No severity, likelihood, residual risk or acceptability has been assigned. Each row lists a control and the evidence in the repository; the clinical safety reviewer decides whether the control is adequate.

| ID | Control added or confirmed in engineering | Evidence in repository | Still required (reviewer) |
|---|---|---|---|
| H-001 | Observations for a patient not imported in the same source are quarantined and flagged, not merged into the record. Cross-site references still fail closed. | Quarantine tests in `tests/test_patient_context.py`; PR #25 | Ambiguous-match handling and clinic identity workflow |
| H-002 | Data-quality flags: missing, implausible, conflict, stale, unmapped. | `patient_context/service.py`; `tests/test_patient_context.py` | Clinician-defined data requirements |
| H-006 | Structured output, exact-quote citation checks, contradiction and unsupported-number checks, abstention. | `ai_gateway/verifier.py`; `tests/test_ai_gateway.py` | Clinician evaluation of unsupported-claim cases |
| H-007 | Draft is labelled as a draft; the review note states that the clinician decides. | Encounter workspace; `tests/m9-encounter-workspace.spec.ts` | Human-factors review |
| H-009 | Each review and finalisation is recorded with actor, time and draft hash; the finalise gate refuses drafts with no clinician acceptance. | `ai_draft_reviews`, `ai_draft_finalisations`; `tests/test_draft_review.py`, `tests/test_draft_finalisation.py`; PRs #25, #29 | Confirm wording "review record only" with clinic |
| H-010 | Privileged clinical roles require an approved MFA level on every protected route. | `db/dependencies.py`; `core/identity.py`; `tests/test_authorization.py` | Live identity-provider validation at a site (not done) |
| H-011 | Log fields are allow-listed; synthetic data only in development. | `core/logging.py`; logging tests | Data-flow and privacy review |
| H-012 | Fail closed: no draft without a verified model result; model digest is recorded as empty when it cannot be read, never guessed. | `services/api/app/api/routes/ai.py`; `tests/test_model_digest.py` | Clinic-approved downtime procedure (draft in `docs/operations/07-downtime-fallback.md`) |
| H-013 | Each run records rule-pack hash, prompt version, verifier version and model digest (when readable). Run records are append-only. | `ai_gateway/decision_run.py`; `tests/test_decision_run.py`; PRs #24, #32 | Change-control evidence and rule approval records |

### New hazards identified in this refresh (proposed; not yet rated)

| ID | Hazardous situation | Potential harm | Control status |
|---|---|---|---|
| H-014 | A draft is finalised without clinician acceptance, or after rejection. | Unreviewed content treated as final. | Gate in place and tested; no web path bypasses it. |
| H-015 | Model identity is ambiguous: only the configured name is known, or the digest is unavailable. | Output attributed to the wrong model version. | Digest recorded when readable; otherwise empty. Reviewer decides whether an empty digest blocks use. |
| H-016 | A pilot template (DRAFT) is treated as an approved procedure. | Unapproved process used with patients. | Every document carries DRAFT and [TO FILL] fields. |
| H-017 | A simulated action (demo verification, rollback or retry) is mistaken for a real one. | False assurance about audit integrity or system state. | Browser pop-ups replaced with in-page notices stating "demonstration"; demo labels retained. |

Ratings for H-001 to H-017 remain with the clinical safety reviewer.
