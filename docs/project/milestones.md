# Milestone roadmap - aligned to the approved three-PDF blueprint

**Roadmap source:** `01_clinical_intelligence_milestone_plan.pdf`, version 1.0, prepared 28 November 2026. The roadmap IDs and sequence below intentionally match that document. Dates are planning estimates, not guarantees.

## Current status

- **M0 - FOUNDATION RECORDS COMPLETE; VISIBILITY POLICY CHECK TO CLOSE.** Ownership/IP and clean-room records, workstation baseline, contribution policy and secret-scanning workflow are in place. The approved M0/CONTRIBUTING policy is a private repository; GitHub displayed this repository as public during the 28 November 2026 audit. Return it to private if public visibility was only for inspection; otherwise record a deliberate publication/IP/licensing decision first. GitHub Free supports protected branches on public repos; private-repo protection requires an eligible paid plan. The active `main` ruleset state has not been verified.
- **M1 - DOCUMENTATION PREPARED / EXIT GATE BLOCKED.** Product brief, requirements, intended-use draft, proposed workflow, personas, non-goals, metrics and risks are recorded and owner-reviewed. A target-clinic observed workflow and qualified clinician approval remain outstanding.
- **M2 - DESK RESEARCH PREPARED / EXIT GATE BLOCKED.** Candidate source and permission registers, exclusions, approval workflow, preliminary hazards and regulatory assessment notes are recorded. Qualified clinical/source-rights and regulatory approvals remain outstanding.
- **M3 - COMPLETE: DESIGN ACCEPTED FOR SYNTHETIC-ONLY DEVELOPMENT.** Architecture, threat model, data flow, ADRs, role matrix, privacy questions and deployment decision were accepted by the product owner and merged into `main`. This is not independent security certification or PHI authorization.
- **M4 - API IMPLEMENTATION COMPLETE; FINAL QUALITY-GATE PR VERIFICATION IN PROGRESS.** Local baseline: 27 passed; 3 PostgreSQL-only tests skipped locally. PR #9 passed SQLite CI, restricted-role PostgreSQL security CI and Gitleaks; merged to `main` as `6920efa`. M4 closeout adds Ruff format/lint, Mypy application type checking and pip-audit dependency scanning. The closeout PR must pass these checks and rerun SQLite, PostgreSQL and Gitleaks before M5 starts. Live Keycloak, production infrastructure, independent security review and pre-PHI approvals remain separate gates.
- **M5 - NEXT / NOT STARTED.** Begin synthetic patient context, provenance, data-quality flags and controlled imports. No real clinic integration or clinical rules.
- **M6-M13 - NOT STARTED.** M6 clinical rules remain blocked until clinician approval; M7 source ingestion remains blocked until source/licensing review; M8-M13 follow the approved sequence and their safety/security/regulatory gates.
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
