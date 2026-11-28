# Three-blueprint implementation audit — 28 November 2026

**Audit basis:** the three original planning PDFs (Milestone Delivery Plan v1.0, Engineering Work Structure v1.0 and Frontend Visual Blueprint v1.0), merged repository records, `main` history, current public GitHub repository pages and workflow files, PR #9 check results, and the owner's local terminal output. This is a project-progress and repository-governance audit, not an independent clinical, legal, regulatory or security certification.

## Executive conclusion

The project has followed the intended M0-M4 sequence. There is no evidence that clinical rules, real patient data, FHIR clinic integration or the frontend were prematurely built. M0-M3 foundation/design work is recorded; M1/M2 still have external approval gates; M3 design is accepted for synthetic-only work; and M4's secure API implementation and automated verification are complete for synthetic-only development. PR #10's four CI/security jobs passed and it merged as `c4f2da6`. The owner explicitly authorized temporary public visibility for connected-assistant inspection; this is not permanent publication or open-source approval. M5 is now in progress on `feat/m5-patient-context-contract`. The synthetic patient-context foundation is implemented and CI-tested, but M5 exit remains open for provenance assertions, normalization boundaries and broader negative security coverage.

## Milestone-by-milestone status

| Milestone | Evidence and work completed | Remaining work / correct status |
|---|---|---|
| M0 — Independent foundation | Separate GitHub repository, ownership/IP and clean-room records, workstation/tool baseline, `.gitignore`, README, SECURITY, CONTRIBUTING, Gitleaks and manual feature-branch/PR workflow. PR #1 merged. | The original M0 decision and current `CONTRIBUTING.md` specify a private repository. GitHub displayed it as Public during this audit. Restore private visibility if this was only for inspection; otherwise make an explicit publication/IP/licensing decision before leaving it public. GitHub Free supports protected branches on public repositories; private-repo protection requires an eligible paid plan. The active `main` ruleset state was not verifiable from the public pages checked. If returned to private on Free, retain the documented manual feature-branch/PR policy. |
| M1 — Product charter & workflow | Product brief, requirements, intended-use draft, proposed workflow, personas, non-goals, metrics, risks and owner approval/clarifications are recorded; M1/M2 documentation updates were merged. | No target clinic has been identified; no observed as-is clinic workflow; no qualified clinician sign-off. M1 exit gate remains blocked. Keep the workflow labelled proposed, not observed. |
| M2 — Clinical, safety & regulatory scope | Candidate clinical-source register, licensing/permission research, exclusions, source/rule approval workflow, preliminary hazard register, safety-case outline, DRAP research/assessment plan and reviewer/counsel briefs are recorded. | No qualified clinician has approved sources, exclusions or hazard ratings; commercial reuse permissions remain to be confirmed; no qualified regulatory counsel/DRAP determination. M2 exit gate remains blocked. Do not code clinical thresholds/rules or use real patients. |
| M3 — Architecture & security design | System-context and data-flow diagrams, deployment proposal, threat model (14 scenarios), role/permission matrix, privacy-impact questions, security control map, four ADRs, acceptance checklist and owner record. Ten architecture decisions accepted; M3 approval merged to `main`. | Complete as design accepted for synthetic-only development. Independent security review, qualified privacy/legal review and production/security approval remain separate future gates. No M3 rebuild is required. |
| M4 — Secure platform foundation | FastAPI API shell; Pydantic settings; SQLAlchemy/Alembic; OIDC/JWKS RS256 validation boundary; role allow-list; tenant/site membership and site-to-tenant checks; privileged MFA `acr` enforcement; PostgreSQL transaction-local tenant context/RLS; append-only audit/hash-chain; shared DB-backed rate limiting; stable repo-root config paths; SQLite/PostgreSQL CI and Gitleaks. PR #7 established the API; PR #8 fixed CI migrations; PR #9 added hardening and global expired-window cleanup. | M4 API implementation and functional/security integration checks are complete for synthetic-only development. Local result: 27 passed, 3 PostgreSQL-only tests skipped locally. PR #9 passed SQLite CI, restricted-role PostgreSQL CI and Gitleaks; merge commit `6920efa`. **One engineering-blueprint pipeline gap remains before M5:** no Ruff lint/format, Python type-check or dependency-vulnerability scan is currently wired into CI. Live Keycloak/MFA flow, production secrets/network/TLS, backup/restore, monitoring and independent security review remain pre-PHI/deployment gates. |
| M5 — Patient context & interoperability | In progress on feat/m5-patient-context-contract. Canonical persistence, immutable provenance, JSON/CSV/offline FHIR R4 import, patient-grant reads, source freshness policy, conflict/unmapped flags and audited grant management are implemented and CI-tested. | Remaining: full provenance assertions, reviewed unit/terminology normalization, failed-import/pre-route-denial audit coverage and expanded cross-tenant/site negative tests. No clinical rules, PHI or EHR write-back. |
| M6 — Deterministic clinical rules | Not started. | Blocked until qualified clinician approval, intended use, sources, exclusions and rules are approved. |
| M7 — Evidence library | Not started. | Blocked on source/version review and licence/permission decisions. |
| M8 — AI synthesis & verification | Not started. | After patient context, approved rules/evidence and model gateway boundary. Synthetic-only; model output remains draft-only. |
| M9 — Frontend workspace | Not started. | Figma design system/prototype and Next.js implementation are future M9 work, after contracts/design foundations are stable. |
| M10-M13 | Not started. | Clinical/security evaluation, deployment hardening, pilot readiness and controlled pilot only after their respective approval gates. |

## Frontend blueprint audit

The third PDF is a **design specification**, not evidence that the frontend has already been built. The specification itself is complete and detailed: visual tokens/palette, surface rules, motion/accessibility rules, navigation and role surfaces, command-center wireframe, three-column encounter workspace, Evidence Ledger, review flow and detailed major-screen behaviors.

**Prepared:** the frontend visual blueprint PDF and screen/interaction specification.

**Not evidenced as completed:** FigJam journeys, Figma Design variables/tokens/components, annotated responsive frames, Figma Make click-through prototype, Figma Motion storyboard, Dev Mode handoff, Figma MCP integration, Next.js/TypeScript/Tailwind/shadcn implementation, Playwright screenshots/E2E, axe accessibility checks, keyboard/screen-reader review, visual regression and clinician usability review.

This is not a blocker to M5. The original roadmap assigns the frontend workspace to M9 and allows some frontend work to run in parallel only after design-system and API contracts are stable. Do not build placeholder UI now just to claim progress.

## Tools actually evidenced as used for NORTHSTAR

- Windows CMD and the existing Windows workstation; Docker was not used.
- Git/GitHub: repository, feature branches, commits, PRs and merges.
- Python 3.13 virtual environment under the repository; FastAPI, Pydantic/Pydantic Settings, SQLAlchemy, Alembic, PyJWT/cryptography, psycopg, pytest and HTTP test-client dependencies.
- SQLite for local synthetic development and tests.
- GitHub Actions hosted runners, including PostgreSQL 16 and a restricted application role for RLS/privilege tests.
- Gitleaks repository-history scanning.
- ChatGPT-generated bounded patch scripts were used to apply M4 changes; the owner ran the commands, inspected outputs and approved/merged PRs.

## Planned tools not evidenced as used yet

- Local PostgreSQL or a live Keycloak realm; Docker/Podman on this laptop.
- Figma/FigJam, Figma Make, Figma Motion, Dev Mode or Figma MCP.
- Next.js, TypeScript, Tailwind, shadcn/ui, Motion for React, Recharts, Three.js/React Three Fiber.
- Playwright, axe-core, Semgrep, Trivy, dependency audit/SBOM, ZAP/DAST and independent penetration testing.
- Ollama model inference: the recorded workstation check returned no installed model. No Gemini/Grok model API is part of M4.
- Claude Code, Antigravity or Grok as the primary writer/reviewer on the M4 changes is not evidenced by the execution record. The tooling document describes intended roles, not proof of actual use.

These tools are not all required by M0-M4. Several belong to M9-M11 and are correctly not used yet. One pipeline gap remains before M5: the current workflow runs Pytest and Gitleaks, but does not yet run Ruff formatting/lint, Python type checking or dependency-vulnerability scanning. The engineering blueprint's per-commit quality pipeline calls for these controls.

## Public GitHub audit — snapshot on 28 November 2026

- Repository: `https://github.com/arslankhanwazir/clinical-intelligence-platform`; GitHub displayed it as **Public** during inspection.
- `CONTRIBUTING.md` says the repository must be private. The public visibility is therefore a policy mismatch, not a verified change to the original M0 decision.
- The root README was stale: it said “M0 foundation” and described the planned architecture as not yet implemented, despite M4 now being merged.
- `M3-README.md` still described all architecture choices as proposals/not implemented, without acknowledging that M4 implemented part of the security baseline.
- `docs/project/milestones.md` still described M4 as in progress; the M4 acceptance checklist left the local/CI evidence boxes unchecked; the control matrix still said the PR CI result had to be checked.
- No `LICENSE` file was visible at the repository root. GitHub documentation states that public repositories without an explicit licence are not formally open source; GitHub's Terms still allow other users to view and fork public repositories on GitHub. Decide the IP/licensing policy before leaving it public.
- The GitHub repository page showed no description, website or topics. This is public-facing metadata cleanup, not a technical milestone blocker.
- Gitleaks reported no leaks on the PR #9 repository-history scan. That does not prove there is no confidential, personal, contractual, proprietary or otherwise sensitive material in every public document or historical commit.
- `SECURITY.md` still called the project “foundation stage”; update it to distinguish the M4 synthetic API foundation from the still-unapproved clinical/production environment.

## Closeout decisions before M5

1. The owner directed that the repository remain Public temporarily for connected-assistant inspection (2026-11-28). This is not permanent publication or open-source approval; no license file is present. Keep public changes limited and review every diff for secrets, PHI and confidential material.
2. PR #10 merged with all four checks successful. M4 is complete for synthetic-only API development; production and pre-PHI controls remain separate gates.
3. M1/M2 clinic, clinician, source-rights and regulatory items remain blocked external dependencies. Do not fabricate approvals.
4. M5 is being implemented on `feat/m5-patient-context-contract`: canonical persistence, immutable source snapshots, synthetic JSON/CSV/offline FHIR R4 imports, patient-grant-gated reads, source freshness policies, conflict/unmapped flags and audited grant management are present. GitHub Actions run 46175998010 and Secret scan run 46175997995 passed on implementation head `c0aefd5`. M5 remains incomplete pending full provenance assertions, unit/terminology normalization, complete failed-import/pre-route-denial audit coverage and expanded cross-tenant/site negative tests. No real clinic FHIR connection, clinical rules, evidence claims, AI recommendations or EHR write-back.
