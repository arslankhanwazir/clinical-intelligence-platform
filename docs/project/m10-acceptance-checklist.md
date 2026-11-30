# M10 acceptance checklist — clinical evaluation and security QA

**Plan:** PDF 01, M10 (weeks 14–17), especially pages 6 and 9.  
**Engineering controls:** PDF 02, especially pages 6–9.  
**Frontend regression baseline:** PDF 03, especially pages 7–11.  
**Working branch:** `feature/m10-clinical-evaluation-security-qa`.  
**M10 base:** M9 frozen commit `92e7b3b482502fcfaeea1c11a680dcbe7f05edef`.

## Scope implemented on this branch

- [x] Machine-readable synthetic scenario registry for all eight M10 categories: ordinary, edge, incomplete, contradictory, stale, unit mismatch, medication/allergy, and prompt injection.
- [x] Explicit synthetic-only marker, jurisdiction `ZZ`, pending clinical adjudication and null clinical thresholds. No clinical values or accuracy gates are invented.
- [x] Reproducible benchmark runner that executes the registry's linked Pytest cases and emits a redacted JSON report.
- [x] Property-based tests for arbitrary unlisted unit tokens and quality flags; failures must remain non-evaluable and must not echo submitted values.
- [x] Tests for stale/conflicted facts and unsafe medication/allergy action language.
- [x] Existing M8 extractive-verifier, source-version, prompt-injection, abstention and no-tool tests included in the benchmark mapping.
- [x] Existing M4/M5/M6/M7 PostgreSQL RLS, tenant-isolation, authorization, audit immutability, authentication and rate-limit regression suite retained.
- [x] CI security jobs added for Semgrep, Trivy filesystem scanning, CycloneDX SBOM, npm audit, and an isolated ZAP OpenAPI/API scan.
- [x] Threat-model delta and market-position research recorded separately.

## Evidence to attach from each exact branch head

- [ ] NORTHSTAR API CI: quality, SQLite and PostgreSQL 16 restricted-role/RLS jobs.
- [ ] M10 synthetic benchmark JSON report from the exact commit.
- [ ] Semgrep JSON report and disposition of every finding.
- [ ] Trivy JSON report and disposition of every critical/high finding.
- [ ] CycloneDX SBOM artifact for the exact commit.
- [ ] npm audit output for the locked web dependency graph.
- [ ] ZAP API scan report and reviewed finding register.
- [ ] Gitleaks repository-history scan on the exact commit.
- [ ] Frontend regression job: TypeScript typecheck, ESLint, production build and Playwright M9 suite across desktop 1440, laptop 1024, tablet 768 and mobile 390.
- [ ] Manual keyboard-only, screen-reader, focus-order, zoom/reflow and WCAG 2.2 AA contrast review. Existing automated axe tests explicitly disable the `color-contrast` rule, so their pass is not a full WCAG 2.2 AA result.

## External and manual acceptance gates — not represented as passed

- [ ] Qualified clinician has reviewed the intended-use-specific synthetic benchmark cases and signed the expected-output set.
- [ ] Qualified clinician has set and approved clinical acceptance thresholds. No percentages or thresholds may be invented by engineering.
- [ ] Clinical errors, abstentions and dangerous misses have been adjudicated and documented by the reviewer. Until adjudication, the engineering benchmark is not a clinical accuracy benchmark.
- [ ] Local Windows Ollama runtime and synthetic adversarial corpus have been exercised against the actual installed model and recorded. Mock-provider tests do not satisfy this.
- [ ] Manual keyboard-only, screen-reader and WCAG 2.2 AA review is recorded for the M9 workspace; automated axe results alone do not certify conformance.
- [ ] Independent penetration test is completed before any pilot.
- [ ] No unresolved critical/high security findings remain before any pilot.

## M10 boundary

All benchmark fixtures remain synthetic. No live patient data, approved hypertension thresholds, active clinical rules, prescription/medication actions, EHR write-back, production deployment, or patient-facing clinical use are introduced by M10. Linux packaging, backup/restore drills, production monitoring and FHIR deployment work belong to M11. Institutional, clinical, privacy, legal and regulatory approvals remain separate release gates.

**Status rule:** Mark an item complete only when its artifact is tied to the exact branch commit and reviewed. A passing unit test or scanner exit code is not clinical acceptance, a penetration test, or regulatory clearance.
