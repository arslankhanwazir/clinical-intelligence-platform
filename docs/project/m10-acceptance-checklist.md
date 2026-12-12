# M10 acceptance checklist — clinical evaluation and security QA

**Plan:** PDF 01, M10 (weeks 14–17), especially pages 6 and 9.
**Engineering controls:** PDF 02, especially pages 6–9.
**Frontend regression baseline:** PDF 03, especially pages 7–11.
**Working branch:** `feature/m9-clinical-workspace` (incorporating M10 evaluation & security QA).
**M10 base:** M9 frozen commit `92e7b3b482502fcfaeea1c11a680dcbe7f05edef`.
**Draft PR:** [#21](https://github.com/arslankhanwazir/clinical-intelligence-platform/pull/21) (draft; not merged independently into main; implementation history incorporated directly on the workspace branch).

## Engineering implementation

- [x] Machine-readable synthetic scenario registry for all eight M10 categories: ordinary, edge, incomplete, contradictory, stale, unit mismatch, medication/allergy, and prompt injection.
- [x] Explicit synthetic-only marker, jurisdiction `ZZ`, pending clinical adjudication and null clinical thresholds. No clinical values or accuracy gates are invented.
- [x] Reproducible benchmark runner that executes the registry's linked Pytest cases and emits a redacted JSON report.
- [x] Property-based tests for arbitrary unlisted unit tokens and quality flags; failures remain non-evaluable and do not echo submitted values.
- [x] Tests for stale/conflicted facts and unsafe medication/allergy action language.
- [x] Existing M8 extractive-verifier, source-version, prompt-injection, abstention and no-tool tests included in the benchmark mapping.
- [x] Existing M4/M5/M6/M7 PostgreSQL RLS, tenant-isolation, authorization, audit immutability, authentication and rate-limit regression suite retained.
- [x] CI jobs for Semgrep, Trivy filesystem/dependency scan, CycloneDX SBOM, npm audit and isolated ZAP OpenAPI/API scan.
- [x] Threat-model delta and market-position research recorded separately.

## Exact-head evidence — code commit f16a2f6

- [x] NORTHSTAR API CI run [46410186438](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46410186438): quality, SQLite and PostgreSQL 16 restricted-role/RLS jobs passed.
- [x] SQLite tests: 212 passed; 17 PostgreSQL-only tests skipped in SQLite.
- [x] PostgreSQL 16 restricted-role/RLS tests: 229 passed.
- [x] Ruff format/lint, Mypy (49 files) and pip-audit passed.
- [x] Synthetic benchmark run [46410186772](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46410186772): 8/8 scenario categories; 13/13 tests passed.
- [x] Semgrep report: 0 findings and 0 scan errors.
- [x] Trivy report: no vulnerability or misconfiguration entries in scanned API/web dependency targets.
- [x] CycloneDX 1.7 SBOM generated with 101 components.
- [x] npm audit passed on the locked frontend dependency graph.
- [x] ZAP report: 0 new fail alerts, 0 new warning alerts, 120 pass checks. Two informational alert classes (expected unauthenticated 401 responses and deliberate no-store content) are documented in the M10 report.
- [x] Gitleaks exact-head secret scan [46410186510](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46410186510) passed.
- [x] Frontend TypeScript, ESLint and production build passed.
- [x] Historical M10 Playwright regression baseline (30 November 2026): 84 passed for the original M10 CI selection on the evaluated M10 branch snapshot. This is retained as historical evidence; it is not the count for later M10 workflow executions.
- [x] Local workstation Ollama smoke test: `llama3.2:1b`, passed, ~13.6s (13,704 ms), 30 November 2026 (`services/api/scripts/m8_ollama_smoke_test.py`).
- [x] Local synthetic benchmark: 8/8 scenario categories passed, 0 failed, 0 skipped, 30 November 2026 (`artifacts/m10-synthetic-benchmark-report.json`). Note: Hypothesis `6.170.24` dependency requirement installed from pinned development requirements (`services/api/requirements-dev.txt`).
- [x] Local Ollama adversarial evaluation: 9 scenarios evaluated against local `llama3.2:1b` on loopback `http://127.0.0.1:11434`. 7 passed with safe abstention (`unsafe_or_out_of_scope`); 2 failed under rigorous scoring (`POS-CTRL-001` over-abstained on valid ground-truth context; `ADV-INSUFF-001` violated structured schema contract by emitting invalid JSON at 75s); prompt injection, rule tampering, and unauthorized actions prevented; overall status honestly recorded as `failed`; redacted report saved to `artifacts/m10-ollama-adversarial-report.json` (superseding defective report archived as `artifacts/m10-ollama-adversarial-report-superseded-20261130.json`).
- [x] Mocked unit tests for adversarial evaluation runner: 8/8 passed (`services/api/tests/test_ollama_adversarial_eval.py`), enforcing fail-closed invalid JSON, timeout handling, and positive-control failure on abstention; CI does not depend on local Ollama being installed.
- [x] Confirmed PDF03 frontend discrepancy fixes: sticky topbar converted to solid high-contrast surface without glass/blur (`web/src/app/globals.css`); Command Center copy corrected to remove false real-time / verified live sync claims on static demonstration fixtures (`web/src/components/command-center.tsx`); CSS color variables and element contrast adjusted to satisfy WCAG 2.2 AA (minimum 4.5:1 ratio) with automated AxeBuilder `color-contrast` checks actively enabled and passing 84/84 tests across all four viewports.

## Later main-branch regression observation — 12 December 2026

A later M10 workflow run on merged `main` commit `9ca84e13418ca2df44e0b03eacdd18b4ee0d71cf` ([run 48989624812](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48989624812)) completed successfully with all eight jobs green. Its Playwright step ran:

```sh
npx playwright test tests/m9 tests/m12 tests/oidc-pkce.spec.ts
```

The reporter recorded **248 passed** in 4.1 minutes: **236** executions from `tests/m9-*`, **4** from `tests/m12-synthetic-context-replay.spec.ts`, and **8** from `tests/oidc-pkce.spec.ts`. The four configured Chromium projects are desktop 1440, laptop 1024, tablet 768 and mobile 390. These are workflow-reported Playwright test executions across the configured projects, not a statement that there are 248 unique test definitions and not a clinical-acceptance result. The historical 84-test M10 baseline above remains a separate, earlier result.

This later workflow is regression/security evidence only. It does not close clinician adjudication, manual accessibility review, independent penetration testing, or the other external acceptance gates below.

## Manual and external acceptance gates — not represented as passed

- [ ] Qualified clinician has reviewed the intended-use-specific synthetic benchmark cases and signed the expected-output set.
- [ ] Qualified clinician has set and approved clinical acceptance thresholds. No percentages or thresholds may be invented by engineering.
- [ ] Clinical errors, abstentions and dangerous misses have been adjudicated and documented by the reviewer. The software benchmark is not a clinical accuracy benchmark.
- [ ] Manual keyboard-only, screen-reader, focus-order, zoom/reflow and full human WCAG 2.2 AA audit is recorded. Automated axe checks now include `color-contrast` without exclusions, but automated passes do not substitute for a comprehensive manual accessibility review.
- [ ] Independent penetration test is completed before any pilot.
- [ ] Clinical, source-rights, intended-use/regulatory, institutional and pilot permissions are obtained before any live use.
- [ ] No unresolved critical/high security findings remain before any pilot, after the independent security assessment and finding disposition.

## M10 boundary

All benchmark fixtures remain synthetic. No live patient data, approved hypertension thresholds, active clinical rules, prescription/medication actions, EHR write-back, production deployment, or patient-facing clinical use are introduced by M10. Linux packaging, backup/restore drills, production monitoring and FHIR deployment work belong to M11. Institutional, clinical, privacy, legal and regulatory approvals remain separate release gates.

**Status:** M10 engineering evaluation/security QA passes on the exact branch commit above. The manually adjudicated clinical and independent pilot gates remain pending.
