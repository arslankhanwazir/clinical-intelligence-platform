# NORTHSTAR M10 — Engineering Evaluation & Security QA Report

**Disposition: ENGINEERING QA PASS — CLINICAL ACCEPTANCE PENDING**
**Repository:** `arslankhanwazir/clinical-intelligence-platform`
**Working branch:** `feature/m9-clinical-workspace` (incorporating M10 evaluation & security QA)
**M9 baseline:** `92e7b3b482502fcfaeea1c11a680dcbe7f05edef`
**Draft pull request:** [#21](https://github.com/arslankhanwazir/clinical-intelligence-platform/pull/21) (draft; not merged independently into main; implementation history incorporated directly on the workspace branch)
**Final M10 workflow:** [GitHub Actions run 46410186772](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46410186772)
**Final API CI:** [GitHub Actions run 46410186438](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46410186438)
**Final secret scan:** [GitHub Actions run 46410186510](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46410186510)

## 1. Scope delivered

This work follows M10 in PDF01 (Clinical Evaluation & Security QA), the security/data contracts in PDF02, and the M9 frontend regression requirements in PDF03. It remains on a separate feature branch; M9 and `main` were not modified or merged.

- Eight-category synthetic benchmark registry: ordinary, edge, incomplete, contradictory, stale, unit mismatch, medication/allergy and prompt injection.
- Repeatable benchmark runner with a redacted JSON result artifact and test references.
- Hypothesis property tests for exact unit allow-lists and fail-closed data-quality flags.
- Regression of the M8 verifier, citation/version binding, abstention, prompt-injection and no-tool constraints.
- API quality, SQLite, PostgreSQL 16 restricted-role/RLS, dependency, secret, static-security and dynamic API scanning.
- CycloneDX SBOM generation and frontend typecheck/lint/build/Playwright regression.
- M10 threat-model delta, acceptance checklist, and current clinical-AI competitor/tooling research.

No dashboard redesign, M11 deployment packaging, customer FHIR integration, production deployment, active clinical rules, patient data or write-back was introduced.

## 2. Exact-commit verification results

All results below are tied to evaluated code commit `f16a2f6b96736101dadc0d16627c9277badcd4e2` (branch HEAD `99655069d535014f701eca0cbd90c71076e12157`, workspace HEAD `becf08468acb9a1b475b68008084f23788b32511`).

| Verification | Result | Evidence / interpretation |
|---|---:|---|
| API SQLite tests | **212 passed, 17 skipped** | The 17 skips are PostgreSQL-only integration tests; see separate PostgreSQL job below. |
| PostgreSQL 16 restricted-role/RLS suite | **229 passed** | Separate database-backed job; exact-head API CI run 46410186438. |
| Ruff formatting and lint | **Pass** | No format/lint failures. |
| Mypy | **Pass** | No issues in 49 source files. |
| pip-audit | **Pass** | No known vulnerabilities in the audited Python dependency set. |
| Frontend TypeScript | **Pass** | `npm run typecheck`. |
| Frontend ESLint | **Pass** | `npm run lint`. |
| Next.js production build | **Pass** | Production build completed. |
| Historical M10 Playwright baseline (30 November 2026) | **84 passed** | Original M10 branch-snapshot run across desktop 1440, laptop 1024, tablet 768 and mobile 390. Retained as historical evidence; it is not the result of the later 12 December workflow. |
| Synthetic M10 benchmark | **8/8 categories; 13/13 tests passed** | Registry report status `passed`; pytest exit code 0. |
| Semgrep | **0 findings; 0 scan errors** | JSON report inspected. |
| Trivy filesystem/dependency scan | **No vulnerability or misconfiguration entries** | The scanned API requirements and web package-lock targets returned zero vulnerability/misconfiguration entries. This is not a full host or penetration test. |
| npm audit | **Pass** | Locked frontend dependency graph; no high-level audit failure. |
| Gitleaks | **Pass** | Exact-head PR secret scan run 46410186510. |
| CycloneDX SBOM | **Generated** | CycloneDX 1.7 document listing 101 components. |
| OWASP ZAP API scan | **0 new fail alerts; 0 new warning alerts; 120 PASS checks** | Isolated unauthenticated OpenAPI scan; report artifact retained. |

### ZAP informational findings

The final JSON report contains two informational alert classes, not high/medium/low security findings:

1. HTTP 401 responses on protected routes. These are expected deny-by-default responses in this unauthenticated scan.
2. Non-storable content on endpoints returning `Cache-Control: no-store`. This is the intended behavior for sensitive/API responses.

The scan's final summary reported `FAIL-NEW: 0`, `WARN-NEW: 0`, and `PASS: 120`. The earlier missing Cross-Origin-Resource-Policy observation was addressed with `Cross-Origin-Resource-Policy: same-origin` and a response-header regression test. The ZAP report is attached to run 46410186772.

### Frontend accessibility qualification

The 84 Playwright tests pass, including automated axe checks used by the existing M9 suite. AxeBuilder `color-contrast` checks were enabled and verified passing across all four responsive viewports (desktop 1440, laptop 1024, tablet 768, and mobile 390) following CSS color adjustments. While automated contrast scans pass, this report does **not** substitute for a full manual WCAG 2.2 AA audit. Manual keyboard-only, screen-reader, focus-order, zoom and reflow reviews remain open external gates.

## 3. Synthetic benchmark result

| Required M10 category | Result |
|---|---|
| Ordinary | Pass |
| Edge | Pass |
| Incomplete | Pass |
| Contradictory | Pass |
| Stale | Pass |
| Unit mismatch | Pass |
| Medication/allergy | Pass |
| Prompt injection | Pass |

The benchmark report records:

- `data_classification = synthetic_only`
- `jurisdiction = ZZ`
- `clinical_adjudication_status = pending_qualified_clinical_reviewer`
- `clinical_thresholds = null`
- `clinical_performance_claim = false`

The 13 tests demonstrate software invariants such as exact extractive citation support, rejection of unsupported numeric claims, fail-closed handling of unlisted units and quality flags, unsafe medication-action rejection, and injection handling. They do not measure clinical accuracy, sensitivity, specificity, patient outcomes or dangerous-miss rate.

## 4. Security scope and residual limitations

The automated evidence covers application source patterns, dependency manifests, secret history, API behavior described by OpenAPI, tenant/RLS regression and a software bill of materials. The ZAP job runs against an ephemeral synthetic SQLite service without authenticated role credentials. It does not test authenticated role paths, production network perimeter, the identity provider's operational configuration or a production deployment.

No unresolved CRITICAL/HIGH findings were reported by the M10 scanner jobs in their scanned scope. This is not equivalent to an independent penetration test or a declaration that all security risks are eliminated. PDF01 requires independent penetration testing before a pilot.

## 5. Required clinical and external gates — still pending

These items are not represented as passed:

- A qualified clinician must review and sign the intended-use-specific expected-output cases.
- A qualified clinician must set the clinical acceptance criteria and thresholds. Engineering has intentionally set no clinical percentages or cut-offs.
- Clinical errors, abstentions and dangerous misses must be assessed against clinician-adjudicated expected outputs. The synthetic software benchmark cannot perform this adjudication.
- Local Windows Ollama workstation validation executed on 30 November 2026: smoke test passed on `llama3.2:1b` (~13.6s; `m8_ollama_smoke_test.py`), and local synthetic adversarial evaluation evaluated 9 scenarios (7 passed with safe abstention, 2 failed under rigorous scoring: `POS-CTRL-001` over-abstained on valid ground-truth context; `ADV-INSUFF-001` emitted invalid JSON at 75s; `artifacts/m10-ollama-adversarial-report.json`). Real-world clinical safety evaluation remains pending clinician adjudication.
- Manual keyboard, screen-reader, focus, reflow and full human WCAG 2.2 AA review remains pending.
- Independent penetration testing is required before any pilot.
- Approved source rights, clinician authority, intended-use/regulatory advice, institutional permission and pilot authorization remain external governance gates.

## 6. Release boundary

M10 work remains synthetic-only. No PHI, real patient data, licensed clinical guideline content, active hypertension rule execution, prescribing, medication ordering, EHR write-back, production deployment or patient-facing clinical use is enabled by this change. M11 Linux packaging, target-hardware inference testing, backup/restore, production monitoring and customer FHIR integration remain out of scope.

## 7. Later main-branch regression observation — 12 December 2026

The later M10 workflow on merged `main` commit `9ca84e13418ca2df44e0b03eacdd18b4ee0d71cf` ([run 48989624812](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48989624812)) completed all eight jobs successfully. The Playwright job executed `npx playwright test tests/m9 tests/m12 tests/oidc-pkce.spec.ts` and reported **248 passed** in 4.1 minutes:

| Selected file pattern | Passed executions |
|---|---:|
| `tests/m9-*` | 236 |
| `tests/m12-synthetic-context-replay.spec.ts` | 4 |
| `tests/oidc-pkce.spec.ts` | 8 |
| **Total** | **248** |

The Playwright configuration defines four Chromium projects (desktop 1440, laptop 1024, tablet 768 and mobile 390). The figures above are reporter executions across the selected projects; they must not be described as 248 unique test definitions or as a clinical validation. This later result is separate from the historical 84-pass M10 baseline in section 2 and from the original feature-branch code commit assessed in this report.

The 12 December observation is subsequent regression evidence on a documentation-only main commit. It does not retroactively change the exact code-commit scope in sections 1–6, and it does not satisfy clinician adjudication, manual accessibility review, independent penetration testing or pilot authorisation.

**Final engineering disposition:** M10 synthetic evaluation/security QA implementation is passing on the evaluated feature-branch commit. Clinical acceptance and pilot authorization remain pending the qualified clinical, regulatory, institutional and independent security gates above.
