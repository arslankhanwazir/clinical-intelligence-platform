# Milestone roadmap - aligned to the approved three-PDF blueprint

**Roadmap source:** `01_clinical_intelligence_milestone_plan.pdf`, version 1.0, prepared 28 November 2026. The roadmap IDs and sequence below intentionally match that document. Dates are planning estimates, not guarantees.

## Current status

- **M0 - FOUNDATION COMPLETE; TEMPORARY PUBLIC INSPECTION EXCEPTION.** Ownership/IP and clean-room records, workstation baseline, contribution policy and Gitleaks workflow are in place. The owner explicitly directed that repository visibility remain Public temporarily so the connected assistant can inspect and propose changes (2026-11-28). This is not permanent-publication or open-source approval; no license file is present. The `main` branch currently has no server-enforced protection (`protected=false` in the GitHub branch response checked 2026-11-28); manual feature-branch/PR policy remains mandatory.
- **M1 - DOCUMENTATION PREPARED / EXIT GATE BLOCKED.** Product brief, requirements, intended-use draft, proposed workflow, personas, non-goals, metrics and risks are recorded and owner-reviewed. A target-clinic observed workflow and qualified clinician approval remain outstanding.
- **M2 - DESK RESEARCH PREPARED / EXIT GATE BLOCKED.** Candidate source and permission registers, exclusions, approval workflow, preliminary hazards and regulatory assessment notes are recorded. Qualified clinical/source-rights and regulatory approvals remain outstanding.
- **M3 - COMPLETE: DESIGN ACCEPTED FOR SYNTHETIC-ONLY DEVELOPMENT.** Architecture, threat model, data flow, ADRs, role matrix, privacy questions and deployment decision were accepted by the product owner and merged into `main`. This is not independent security certification or PHI authorization.
- **M4 - COMPLETE: SYNTHETIC API FOUNDATION AND CI CLOSEOUT MERGED.** PR #10 (`a7ff9c6`) merged to `main` as `c4f2da6`. Its four GitHub Actions jobs passed: Ruff/Mypy/pip-audit quality checks, SQLite tests, PostgreSQL restricted-role/RLS security tests and Gitleaks. Local API suite: 27 passed, 3 PostgreSQL-only tests skipped. Live Keycloak, production infrastructure, independent security review and pre-PHI approvals remain separate gates.
- **M5 - SYNTHETIC PATIENT CONTEXT COMPLETE. PR #11 SQUASH-MERGED TO MAIN AS 1be320b.** Seven supported FHIR R4 resource types are persisted through JSON, explicit CSV templates and offline collection/searchset Bundle import. Immutable source provenance, version reconciliation, technical data-quality flags, patient/timeline provenance, patient grants, cross-source identity separation, cross-tenant/site denial and RLS across all 12 M5 tables are implemented and tested. The latest green code-tested head is 545b3fc881faf954ac2d246b396e1f00a61379c4; API CI run 46186264984 passed Ruff format/lint, Mypy, pip-audit, SQLite and PostgreSQL 16 restricted-role/RLS tests; Gitleaks passed in Secret scan run 46186265011. Full FHIR profile conformance and unit/terminology conversion are intentionally deferred until a source implementation guide and reviewed mappings are approved; original values and units are preserved without invented normalization. Synthetic endpoints remain disabled outside development/test. M5 completion does not clear M1/M2 clinician, source-rights, regulatory or institutional gates. No PHI, live integration or clinical use.
- **M6 - SYNTHETIC ENGINEERING WORKFLOW IMPLEMENTED IN OPEN PR #15; CLINICAL EXIT GATE BLOCKED.** The branch contains versioned rule-pack contracts, required-input/type/quality gates, exact-unit allow-lists and per-expression unit binding, a generic synthetic-only applicability/exclusion evaluator, immutable tenant-scoped rule-pack storage, forced PostgreSQL RLS, reproducible rule/source/date/input lineage, and an append-only review lifecycle (submit, independent reviewer approve/reject, activate, replace, rollback and retire) with sequenced hash-linked event history. The API has no clinical evaluation endpoint. No hypertension thresholds, conversions, diagnosis, treatment or recommendations have been invented. The approval workflow stores the review-artifact digest reference but does not verify the clinician's registration/signature or source licence; the reviewer role and cleared source status require an external trusted authority. Latest verified code head: `0237b0d0b8c9aaa09744fbe5897fcc19871e5f40`; API CI run `46302565802` passed Ruff format/lint, Mypy, pip-audit, SQLite (122 passed/12 skipped) and PostgreSQL restricted-role/RLS (134 passed); Gitleaks run `46302565759` passed. M6 clinical exit still requires the signed intended-use and source-rights/clinical gates plus clinician-adjudicated expected outputs. See `docs/project/m6-acceptance-checklist.md`.
- **M7 - SYNTHETIC ENGINEERING COMPLETE; PR #17 OPEN AND UNMERGED.** The branch is now rebased directly on current M6. It includes an immutable evidence registry, source-rights and independent clinical-review event chain, secure text-only PDF upload/storage, persistent page/section chunks, PostgreSQL full-text search, exact hash-linked citations, freshness/jurisdiction filters, withdrawal and supersession. Real source licensing, clinician credential and institutional review are external gates and are not claimed as complete. M8-M13 remain next in the approved sequence.

## Roadmap

| ID | Planning window | Milestone | Main work | Exit gate |
|---|---|---|---|---|
| M0 | Days 1-3 | Independent foundation | Private repository, ownership/IP separation, workstation/tool check, source register, risk log, contribution rules and secret scan. | Repository/access model approved; branch protection where available; required foundation files; secret scan clean; no production data; ownership/IP checklist reviewed. |
| M1 | Week 1 | Product charter & workflow | User roles, one narrow workflow, target-clinic workflow map, patient context, inputs, output, handoff, operational failures, non-goals, pilot hypothesis and measurable outcomes. | One-page product brief, requirements, workflow diagram, personas, non-goals, metric definitions and risks; intended-use draft approved by product owner and qualified clinician. |
| M2 | Weeks 1-2 | Clinical & regulatory boundary | Qualified clinical safety reviewer, current/licensable guidelines, exclusions, hazard analysis, DRAP/regulatory review and safety-case outline. | Signed scope, source/version policy, exclusions, rule approval workflow, regulatory actions and clinical hazards register. |
| M3 | Weeks 2-3 | Architecture & security design | Trust boundaries, threat model, tenant/site isolation, access matrix, audit events, privacy questions, local inference boundary, retention, backup and deployment topology. | Architecture, threat model, data-flow map, ADRs, roles/permissions matrix, privacy-impact questions and deployment decision accepted. |
| M4 | Weeks 3-5 | Secure foundation | API shell, database migrations, OIDC, tenant middleware, server-side RBAC/ABAC, privileged MFA, rate limits, audit events and secrets. | Authorization and tenant-isolation tests pass; MFA for privileged roles; audit path verified; no secret leaks. |
| M5 | Weeks 5-7 | Patient context & interoperability | Patients, encounters, observations, medications, allergies, normalization, provenance, freshness/missing/conflict flags and synthetic FHIR. | Synthetic records import reproducibly; source, timestamps, units and transformations are preserved. |
| M6 | Weeks 7-9 | Deterministic clinical rule pack | Clinician-approved hypertension follow-up rules, units, applicability, exclusions, missing-data gates and versioning. | Clinician-signed rules; unit tests and case-level expected results pass. |
| M7 | Weeks 8-10 | Evidence library & provenance | Approved source ingestion, page/section references, versions/effective dates, licences, retrieval and freshness. | Every evidence item is traceable; stale/unsupported sources are blocked or flagged. |
| M8 | Weeks 10-12 | AI synthesis & verification | Model gateway, structured output, evidence-linked draft, verifier, abstention and prompt-injection controls. | Verifier rejects unsupported claims; safe-abstention scenarios pass. |
| M9 | Weeks 9-14 | Frontend workspace | Figma system, command center, patient timeline, encounter workspace, Evidence Ledger, review flow and administration. | Design review, keyboard/accessibility, responsive and synthetic end-to-end tests pass. |
| M10 | Weeks 14-17 | Clinical evaluation & security QA | Synthetic benchmark, clinician adjudication, adversarial tests, access-control tests, DAST and threat-model update. | No unresolved critical/high security issues; clinical thresholds set by reviewers and met. |
| M11 | Weeks 17-20 | Deployment & integration hardening | Linux on-prem/private-cloud packaging, backup/restore, monitoring, FHIR adapter, performance, upgrade and rollback. | Repeatable install and recovery drill; performance measured on target hardware. |
| M12 | Weeks 20-24 | Pilot readiness | Site SOPs, training, permissions, privacy/security documents, pilot protocol, support and incident plan. | Formal go/no-go by clinical, security, regulatory and institutional stakeholders. |
| M13 | After gates | Controlled pilot & launch | Limited supervised workflow only after approvals; measure outcomes; publish synthetic demo and verified results. | Pilot evidence reviewed; public claims match results; incident and rollback process ready. |

## Critical sequencing rules

1. M1 workflow mapping must distinguish observed target-clinic practice from our proposed product workflow. Do not present an assumption as a fact about a clinic.
2. M2 clinical and regulatory approval is a blocker to clinical rules and any real clinical use. Do not improvise numeric thresholds, medication advice or escalation pathways.
3. M4 security foundation is a blocker to any real patient data.
4. Synthetic-only design, test data, screenshots and demos remain the rule until applicable approvals are obtained.
5. The language model never becomes the system of record, rules authority, authorization engine or audit authority.

 
## Remote M1/M2 close-out and latest M6 engineering state — 29 November 2026

- **M1:** Product-owner-controlled drafting and decisions remain complete. A remote-only site workflow discovery protocol, named public reviewer/department routes and PM&DC verification procedure are now consolidated in PR #16. M1 remains blocked at the external clinic workflow and clinician-signature exit gate.
- **M2:** Project-team source-rights screening, remote clinician/legal contact preparation and the updated DRAP/MDB public-evidence screen are consolidated in PR #16. M2 remains blocked by clinical review, written commercial source rights, accepted hazard ratings and Pakistan-admitted legal/regulatory opinion.
- **M6:** PR #15 now also blocks self-asserted clinician approvals and client-claimed source-rights clearance in draft registration. Latest code head `dfeba6b5c87de9933717c220b241e974f18a4648` passed API CI (SQLite 106 passed/9 skipped; PostgreSQL 115 passed; quality checks and Gitleaks passed). M6 clinical exit still depends on signed M1/M2 specifications and independent reviewer-approved expected outputs.
- PR #15 and PR #16 are separate open feature branches; neither is merged to `main`. Continue M7-M12 synthetic engineering against the approved plans while M1/M2/M6 external gates remain open. Do not ingest real clinical sources or use real patient data until those external gates are independently closed.

 
## Synthetic demonstration work across the remaining roadmap — 29 November 2026

- **M6 engineering demonstration:** a nine-case, non-clinical runner now exercises applicability, exclusion, missing/quality-flagged inputs and exact-unit abstention with reproducible hashes. Verified on code head `5dbd7128442eab0aedf8f085fc96fdbb5d59859e`: SQLite 109 passed/9 skipped, PostgreSQL 118 passed, quality checks and Gitleaks passed. M6 clinical acceptance remains blocked by M1/M2 external evidence.
- **M7 result:** the rebased feature branch contains the persistent source registry, rights and clinical-review event ledger, bounded PDF ingestion/storage, page-level extraction, PostgreSQL full-text retrieval, exact citations and freshness/withdrawal filters. CI is green; no real guideline or patient data was imported.
- **Overall sequencing:** build the remaining software demonstrator using synthetic/original fixtures first, then approach clinics/reviewers/counsel with an honest working artifact. Do not claim the clinical/regulatory/pilot milestones are complete; keep patient use disabled.


## M6 close-out engineering update — 30 November 2026

- PR #15 now includes result provenance and the governed immutable review lifecycle, including approval/rejection, activation, replacement, rollback and retirement, with a per-version event hash chain.
- The latest pre-fix Actions run is recorded in the M6 checklist. SQLite passed 122 tests; PostgreSQL had one privilege failure from `SELECT FOR UPDATE` on an immutable, non-updatable table; Ruff identified eight formatting files. Those code issues have been corrected on the M6 branch; do not mark the current commit verified until the fresh CI run is green.
- **M7 verification:** PR #17 is based on M6 head aae1353fd848580ba3c287e67b0c678d1cbc149d; migrations run M6 0008 → M7 0009 → 0010 → 0011. At code head `ceb8c5f49235e5b03bbca8fea7513c706958c137`, API CI run #483 (`46308596850`) passed all jobs; SQLite 153 passed/17 skipped, PostgreSQL 170 passed, Ruff/Mypy/pip-audit passed, and Gitleaks Secret scan #545 (`46308596843`) passed. PR #17 remains open/unmerged. This is engineering acceptance, not clinical approval.
- The M6 clinical exit remains blocked because the project has no verified clinician-signed hypertension specification, approved commercial-use source set or independent clinician-adjudicated expected outputs. No clinic outreach or marketing starts before the approved milestone build is finished.


## Final M6 engineering verification — 30 November 2026

- **Engineering:** M6's generic/synthetic rule engine, exact-unit input gating, immutable version registry, guarded two-person reviewer lifecycle, version/source/effective-date/input lineage, append-only audit and hash-linked workflow events are implemented. API CI `46302565802` and Gitleaks `46302565759` passed on head `0237b0d0b8c9aaa09744fbe5897fcc19871e5f40`.
- **Clinical exit:** still blocked. The approved plan requires a clinician-signed hypertension rule set and independent clinician adjudication of case-level expected results. M1 intended use, M2 source-rights and regulatory review, a verified clinical reviewer and signed expected outputs remain external requirements.
- **Sequence:** M6 engineering is built but its external clinical exit remains blocked. M7 synthetic engineering is complete. M8 synthetic engineering is complete on draft PR #19; M9 is next. Continue M9-M13 in the approved order using synthetic data and keep clinic outreach, advertising and LinkedIn promotion paused until the full build and external go/no-go gates.


## M7 implementation update — 30 November 2026

- PR #17 is rebased onto current M6 branch head and no longer has the duplicate Alembic migration conflict.
- Added a tenant-scoped immutable source registry, immutable PDF blob and section records, and an append-only SHA-256-linked rights/review event ledger.
- Added role-separated rights review and clinical review with tenant membership/MFA checks. The API records evidence-reference strings and digest references; it does not authenticate the underlying licence document, clinician registration, institutional authority or legal permission. Those checks remain outside the software.
- Added bounded application/pdf request streaming, text-only PDF parsing, page-number retention, original/chunk hashes, tenant-isolated local storage, access-controlled original download and stored-byte hash verification. Blank/image-only or malformed pages are rejected; no OCR is attempted.
- Added PostgreSQL GIN full-text search with SQLite all-term fallback. Retrieval requires the latest event to be approved and rights-cleared, jurisdiction match, active effective dates and a current review date. Results include exact source ID/version/page/section and original/chunk hashes.
- Added withdrawal and supersession states. Rejected, withdrawn, superseded, expired, not-yet-effective and overdue content does not appear in search.
- Final CI at code head `ceb8c5f49235e5b03bbca8fea7513c706958c137`: API CI #483 passed; SQLite 153 passed/17 skipped (PostgreSQL-only tests); PostgreSQL 170 passed; Ruff format/lint, Mypy and pip-audit passed; Gitleaks Secret scan #545 passed.
- No external clinical guideline, patient information, real licence or clinician approval has been ingested. Local filesystem storage, no malware scanning, no OCR, and no independent legal/clinical identity verification are not production-ready; deployment, backups, retention and security operations remain M11+ work.


## M8 implementation and verification — 30 November 2026

- **M8 synthetic engineering complete on draft PR #19; not merged.** The branch contains a disabled-by-default, development/test-only Ollama gateway; loopback-only provider transport; versioned prompt; structured synthetic request/output schemas; server-side M7 evidence retrieval; citation IDs bound to exact source version/page/section/chunk and hashes; deterministic verification of exact quotes, claim support, facts, quality flags and contradictions; prompt-injection output rejection; safe abstention; and metadata-only audit events.
- Every generated claim must cite approved M7 evidence. The model receives no M6 rule results and has no tools, shell, remote network access, database write or EHR write-back.
- Final verified PR head: `4993f710fd085c60f267dadf405c1b938dbd763c`. API CI run #547 (`46310931999`) passed: SQLite 184 passed/17 skipped; PostgreSQL 201 passed; Ruff format/lint, Mypy (47 source files) and pip-audit passed. Gitleaks Secret scan #658 (`46310931910`) passed.
- **Remaining workstation validation:** the local Ollama model has not been verified as installed/available on the owner's Windows workstation. The live model smoke test and actual-model synthetic adversarial evaluation must be recorded separately. The gateway is disabled by default. No live model output or model-quality claim is made.
- **M8 exit:** engineering tests passed; runtime evaluation remains open. No clinical use, patient data, external evidence ingestion or clinic pilot is authorized by this milestone. M1/M2/M6 external clinical, source-rights, legal/regulatory and institutional gates remain open.
- **Next:** M9 frontend workspace, following PDF 03: responsive command center, synthetic patient timeline, encounter workspace, Evidence Ledger, AI draft/review surface and admin/security views. Use synthetic fixtures only.


## M6–M8 verification close-out — 30 November 2026

This section supersedes earlier interim notes where the old CI IDs or counts differ. Test counts below are from GitHub Actions jobs tied to the listed exact PR heads; no local-only count is represented as GitHub CI.

| Milestone | Exact PR head | API CI | SQLite | PostgreSQL 16 restricted-role/RLS | Quality checks | Gitleaks |
|---|---|---|---:|---:|---|---|
| M6 / PR #15 | `420a9206c12ee5f521e1bebabaeec8c507532417` | #576 / `46316150799` passed | 122 passed / 12 skipped | 134 passed | Ruff format/lint, Mypy 33 files, pip-audit passed | #750 / `46316120356` passed |
| M7 / PR #17 | `6fa79ef5c169c551f93051d154cf2c8ab89a0912` | #577 / `46316155347` passed | 154 passed / 17 skipped | 171 passed | Ruff format/lint, Mypy 40 files, pip-audit passed | #751 / `46316123418` passed |
| M8 / PR #20 | `a0777895b4be55e10def6862411ac778dbd98e05` | #586 / `46316856977` passed | 186 passed / 17 skipped | 203 passed | Ruff format/lint, Mypy 48 files, pip-audit passed | #763 / `46316857068` passed |

### Close-out findings

- **M6:** the report's old PR #15 commit `6a57594abe65730d99bdea8be552175fa4366588` did fail CI #142 because of Ruff formatting and two PostgreSQL rule-pack persistence/RLS tests. The later branch fixes are covered by green CI #576 at the final PR head. M6 engineering is verified; clinical acceptance remains externally blocked.
- **M7:** code change verifies the entire immutable source approval-history chain on evidence search before returning citations. Tampered history returns no citations and is audited as an integrity failure. Clinicians can download an original only after approval and rights clearance; tenant-level evidence managers may inspect a rights-cleared draft for review. M7 CI #577 is green on the documentation-updated PR head; code-specific integrity and access tests are also in the run.
- **M8:** PR #20 is the sole canonical gateway. It uses local Ollama, is disabled by default, retrieves evidence through M7 on the server and rejects caller-supplied facts or evidence query in the public request. Only `SYNTH-CASE-001` is accepted and its facts/query come from `synthetic_case.py`. It has no model tools, DB/EHR writes or external inference host. Unsupported or unverifiable output abstains.
- **M8 workstation gate:** `llama3.2:1b` is the target model tag for the Windows smoke test. The local model installation, actual model smoke test and real-model adversarial corpus have not been run. Do not report them as passed. Gateway remains disabled by default.
- **M9:** the M9 branch has not been modified. API endpoint paths already match M8, but its body still sends facts/query fields and must change to a single case ID; response type needs full verification/evidence fields. See `docs/project/m9-api-compatibility-note.md`.
- **External blockers:** M1 intended-use, M2 clinical/source licensing/legal/regulatory and institutional approvals, M6 clinician-signed rule specification and independently adjudicated expected outputs, and M7 trusted proof of source rights and reviewer authority remain open. No PHI, live clinic, merge or deployment is authorized.
