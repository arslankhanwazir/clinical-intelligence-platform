# NORTHSTAR — three-blueprint execution audit

**Audit date:** 29 November 2026  
**Authoritative plans:**  
1. `01_clinical_intelligence_milestone_plan.pdf` — M0–M13 sequence, deliverables and exit gates.  
2. `02_clinical_intelligence_engineering_structure.pdf` — modular architecture, data contracts, security, provenance, AI controls and deployment.  
3. `03_clinical_intelligence_frontend_visual_blueprint.pdf` — user journeys, dashboard/encounter/Evidence Ledger, design system, screens, accessibility and frontend stack.

**Execution rule:** build a useful, reproducible synthetic demonstrator and complete the engineering work that can be done independently. Do not invent clinical requirements, source permissions, clinician sign-off, legal opinions, security certification or institutional approval. No PHI or live clinical use.

## 1. Current milestone ledger

| Milestone | What the three PDFs require | What exists now | Status / remaining work |
|---|---|---|---|
| M0 — independent foundation | Independent repo/ownership, workstation baseline, credentials, branch protection, docs, secret scanning, no copied confidential material | Independent repository, ownership/clean-room notes, workstation baseline, README/SECURITY/CONTRIBUTING, Gitleaks. Repository was deliberately left publicly inspectable for assistant work; GitHub branch protection was reported absent in the 28 Nov audit. | **PARTIAL / EXCEPTION RECORDED.** Do not call strict M0 closed until repository visibility and branch protections are reconciled with the owner’s intended policy. No former-employer/partner code, confidential requirements, data or architecture may be used. |
| M1 — product charter & workflow | One-page brief, requirements, personas, non-goals, workflow map, measurable outcomes and risks; exit requires owner + clinician sign-off | Owner-controlled brief, requirements, proposed workflow, personas, non-goals, metrics and risks are recorded. Owner approval and three scope clarifications are preserved in `docs/product/product-owner-approval.md`. | **OWNER WORK COMPLETE; EXTERNAL EXIT OPEN.** Actual current-state workflow must be confirmed by an authorised target clinic and intended use/exclusions signed by a qualified clinician. Remote-only discovery protocol and PGH/PSIM/PHL/KTH routes are in PR #16. |
| M2 — clinical, safety & regulatory scope | Qualified clinical reviewer, selected current/licensable sources, exclusions, hazards, rule/source approval process and DRAP/regulatory assessment actions | Candidate source register, rights restrictions, proposed exclusions, approval workflow, 13 preliminary hazards, safety-case outline, clinician forms, DRAP public research and counsel brief exist. Remote referral routes and unsent requests are in PR #16. | **PROJECT-TEAM RESEARCH PREPARED; EXTERNAL GATES OPEN.** Need verified clinician, source-specific written commercial rights, reviewer-rated hazards/residual risk, Pakistan-admitted regulatory legal opinion and any indicated DRAP clarification. |
| M3 — architecture & security design | Architecture, trust boundaries, threat model, data flow, tenancy, deployment, privacy and ADRs | Architecture, data flow, threat model, roles/permissions, ADRs, privacy questions and deployment decision exist and were accepted for synthetic-only development. | **COMPLETE FOR SYNTHETIC-ONLY DESIGN.** Not an independent security certification or PHI authorisation. |
| M4 — platform foundation | FastAPI, migrations, auth, tenant context, RBAC/ABAC, MFA policy, audit, rate limits, secrets and security tests | Secure API foundation, CI, auth/tenant enforcement, audit trail, rate limiting and PostgreSQL security tests are implemented and merged. | **COMPLETE FOR THE DOCUMENTED FOUNDATION SCOPE.** Production IdP/deployment/penetration review remain later environment and release gates. |
| M5 — patient context & interoperability | Synthetic patient/encounter/observation/medication/allergy context, source provenance, freshness/missing/conflict flags and FHIR | Synthetic JSON/CSV/offline FHIR R4 import, seven resource types, immutable source provenance, data-quality flags, access grants and tenant/site RLS. PR #11 merged to main. | **COMPLETE FOR SYNTHETIC SCOPE.** No live integration, PHI, EHR write-back or clinical normalization beyond reviewed mappings. |
| M6 — deterministic clinical rule pack | Approved hypertension rules, units, exclusions, missing-data gates and versioning; signed rules and independent expected cases | Versioned Pydantic contracts, lifecycle/effective-date metadata, exact-unit and missing/quality gates, generic applicability/exclusion evaluator, immutable tenant-scoped draft registry, audited draft-only API, PostgreSQL RLS. A separate nine-case generic non-clinical runner now records pack/version/input/report hashes. | **SYNTHETIC ENGINEERING DEMO PASSED; CLINICAL M6 NOT CLOSED.** CI on code head `5dbd7128442eab0aedf8f085fc96fdbb5d59859e`: SQLite 109 passed/9 skipped; PostgreSQL 118 passed; quality checks and Gitleaks passed. Still need clinician-signed hypertension rule specification, source/version/rights approval, verified approval workflow, conversions/missing-data behaviour and independently reviewed expected clinical results. |
| M7 — evidence library & provenance | Approved source ingestion, document/page/section references, checksums, versions/effective dates, licences, retrieval and freshness blocking | New branch `feature/m7-evidence-provenance` / PR #17 starts a page-marked synthetic Markdown ingestion/retrieval pipeline. It records source/version/document/chunk hashes and exact page/section locators, and gates retrieval by review state, rights and freshness. | **ENGINEERING SLICE IN PROGRESS; NOT ACCEPTED.** Need CI pass, persistent source registry/API, safe document storage, PDF text extraction with real page fidelity, PostgreSQL full-text search, supersedes/withdrawal workflow and licensed/clinician-approved sources. No pgvector until retrieval evaluation justifies it. |
| M8 — AI synthesis & verification | Replaceable model gateway, structured source-linked draft, citation/contradiction verifier, abstention and prompt-injection controls | Architecture decision defines model boundary and synthetic/local development; no production model gateway or full verifier implementation yet. | **NOT STARTED.** Build only after M7 contracts stabilise. Use synthetic evidence only; test unsupported claims, citation resolution, contradictions, prompt injection and safe abstention. No public model receives patient data. |
| M9 — frontend workspace | Figma system, command center, patient timeline, encounter workspace, Evidence Ledger, review flow, admin/security views and accessibility | The full visual blueprint defines screen maps, wireframes, components, tokens, motion, responsive behaviour and WCAG 2.2 AA. No `apps/web` Next.js implementation exists yet. | **NOT STARTED.** Build a synthetic-only working interface from the blueprint: dashboard, patient/timeline, encounter three-column workspace, review queue, evidence library, rule-pack manager, evaluation console, audit/security and integration states. Use explicit synthetic labels and no fabricated analytics. |
| M10 — clinical evaluation & security QA | Clinician-adjudicated synthetic benchmark, edge cases, adversarial/security testing, DAST and threat-model update | API unit/security tests and CI exist; M6 has a generic nine-case evaluator demo. No full cross-product clinical benchmark or independent clinician adjudication exists. | **PARTIAL FOUNDATION; MILESTONE NOT STARTED.** Build a repeatable, synthetic end-to-end benchmark and API/UI adversarial suite. Clinical acceptance criteria and hazard thresholds must be set by qualified reviewers, not engineering. Independent penetration testing remains external. |
| M11 — deployment & integration hardening | Linux on-prem/private-cloud packaging, backup/restore, monitoring, FHIR adapter, upgrade/rollback and target-hardware performance | M5 FHIR synthetic adapter and API foundations exist. No completed install package, restore drill, monitoring/rollback evidence or target-hardware benchmark. | **NOT STARTED.** Add deployment packaging, environment templates, migrations, backup/restore drills, monitoring without PHI, upgrade/rollback and a documented performance test. Docker is not required on the constrained Windows development machine; target Linux packaging can be validated separately. |
| M12 — pilot readiness | SOPs, training, access/privacy permissions, data-processing and security documents, pilot protocol, support/incident plan and formal approvals | Some M1/M2 intended-use, risks, safety, privacy and regulatory draft material exists. No site permission, user training, pilot protocol sign-off, support rota or institutional go/no-go. | **NOT STARTED.** Prepare a complete pilot-readiness pack after the demo and external reviews; no pilot may be declared ready without clinical, institutional, security and regulatory approval. |
| M13 — controlled pilot & launch | Supervised approved workflow, measured outcomes, reviewed pilot evidence, truthful claims and tested rollback | No clinic, approved rules, clinical benchmark sign-off, regulatory determination or pilot authorisation. | **NOT STARTED / BLOCKED.** This cannot be replaced by a synthetic demo or public marketing. Only start after all applicable gates are signed. |

## 2. Cross-PDF engineering alignment

### Architecture PDF 02

- Keep one FastAPI modular monolith while domain modules are small; do not create speculative microservices.
- Preserve bounded ownership: Identity/Tenancy, Patient Context, Clinical Rules, Evidence, Decision Support, Review/Attestation, Audit/Security, Integration, Administration and Evaluation.
- Preserve source provenance and exact versions. A result must be reconstructable from the exact patient-context snapshot, source/guideline version, rule-pack version, prompt/schema version, model identifier and verifier version.
- Keep OIDC/MFA, server-side RBAC/ABAC, PostgreSQL RLS, append-only/tamper-evident audit, secret handling and supply-chain checks as foundations.
- Treat imported documents as untrusted data, not instructions. Keep models read-only and narrowly scoped. No arbitrary SQL/shell, prescribing, EHR finalisation or model write-back.
- Deployment target is customer-controlled Linux/on-prem/private-cloud only after requirements; keep current development and demo synthetic.
- No raw patient data in logs, public demos or external model calls.

### Frontend PDF 03

The future interface must include:
- Command Center: operational counts/work queue/platform state; no fake confidence percentages, patient health scores or invented live numbers.
- Patient search/profile and chronological timeline with source, time, unit and data-quality labels.
- Three-column encounter workspace: patient record, explicit workflow steps and right-hand Evidence Ledger.
- Draft-only output with missing data, uncertainty and limitations visible; no diagnosis-confirmed or safe/guaranteed language.
- Review queue, evidence library, rule-pack manager, audit explorer, security administration, evaluation console and integration center.
- A light clinical canvas with midnight navigation shell, restrained glass surfaces, strong readable contrast, explicit state labels and no clinical 3D effects. The evidence-prism/3D treatment is limited to the marketing/demo surface with lazy loading and static fallback.
- WCAG 2.2 AA target, keyboard navigation, screen-reader support, responsive states and reduced-motion support. No status is shown by colour alone.
- The planned stack is Next.js App Router, TypeScript, Tailwind and shadcn/ui, with Playwright/axe-core coverage. Figma is the preferred design source of truth in the blueprint; no Figma board/design file has yet been created.

## 3. Tooling actually used vs planned

| Area | PDF plan | Current reality |
|---|---|---|
| Product control | GitHub Issues/Projects/PRs | GitHub repo, commits, branches, PRs and Actions used; milestone issues/project board still not populated as a full delivery tracker. |
| Primary coding | Claude Code in VS Code/Cursor | Current remote changes are committed through the connected GitHub workflow; do not claim Claude Code ran these commits. |
| Independent review | Antigravity separate worktree; Grok Build second opinion | Not used yet for this repository. |
| Design source | Figma Design/FigJam, then Dev Mode/MCP | No Figma artefact yet; blueprint tokens/screens are the current specification. |
| Backend | FastAPI/Pydantic/SQLAlchemy/Alembic | Implemented for M4–M6. |
| Database/identity | PostgreSQL + Keycloak | PostgreSQL 16 security tests exist; production Keycloak deployment/integration configuration remains later. |
| AI | Ollama local synthetic experimentation + replaceable gateway | No M8 gateway yet; model/provider testing stays deferred until evidence contracts are stable. |
| QA | Pytest, Playwright, axe, GitHub Actions, Gitleaks, Semgrep, Trivy, SBOM | Pytest, Actions, Gitleaks, Ruff, Mypy and pip-audit are currently active; frontend/accessibility/DAST/SBOM/independent pen test remain. |
| Observability | OpenTelemetry + Prometheus/Grafana or equivalent | Not implemented. |

The three PDFs describe a recommended tool stack, not a requirement to install every named product immediately. Do not add unnecessary paid tools or local installs. GitHub is the source of truth; missing tool artefacts must be recorded as not done rather than implied.

## 4. Correct next execution order

1. Finish and verify the M6 generic synthetic demo; keep its clinical acceptance gate open.
2. Finish M7 engineering in its stacked branch: CI, persistent registry/version model, authenticated draft-only APIs, synthetic PDF/page extraction and PostgreSQL search, all fail-closed for unverified rights/reviews.
3. Build M8 synthetic-only model gateway and verifier against approved synthetic evidence, with local Ollama adapter and test stub.
4. Build M9 working Next.js synthetic clinical workspace from the provided visual blueprint and contracts.
5. Build M10 full reproducible synthetic end-to-end evaluation, API/UI security, accessibility, adversarial and regression reports.
6. Build M11 deployment/backup/restore/monitoring and target-hardware test package.
7. Prepare M12 pilot-readiness documents and permission checklist, but keep the go/no-go blocked until real reviewers, institution and counsel approve.
8. After a coherent demonstrator exists, approach clinics, clinicians, rights holders and regulatory counsel with truthful materials and request the external approvals.
9. M13 remains after signed approvals only. Do not book patient use, launch or advertise clinical effectiveness before then.

## 5. Current branch / merge record

- `main` remains at `f8c0d250e808855417b1438e1d19699557ff4a7b` in the verified 29 Nov sync.
- PR #15: M6 technical foundation and synthetic demo, open and unmerged.
- PR #16: M1/M2 remote close-out evidence package, open and unmerged.
- PR #17: M7 synthetic evidence pipeline, stacked on the M6 branch, open and unmerged.
- No M7 clinical source is imported. No outreach email has been sent. Saved drafts remain unsent.

**Overall conclusion:** the engineering demonstrator is not complete yet. The immediate build sequence is M6 final engineering evidence → M7 evidence pipeline → M8 synthetic AI/verifier → M9 product UI → M10 benchmark/security QA → M11 deployment package → M12 readiness pack. External clinical/legal/regulatory approvals are pursued after there is a meaningful demo to show; M13 remains gated.
