# SYNTELIO — post-PR #106 workflow and browser regression reconciliation

**Audit date:** 12 December 2026  
**Repository:** `arslankhanwazir/clinical-intelligence-platform`  
**Main commit:** `9ca84e13418ca2df44e0b03eacdd18b4ee0d71cf`  
**PR:** [#106 — readiness documentation corrections](https://github.com/arslankhanwazir/clinical-intelligence-platform/pull/106)

## Scope of PR #106

PR #106 merged a documentation-only change: four files, 51 additions and 2 deletions. It added the draft release procedure and counsel title/licence brief and adjusted the M10 acceptance/report browser-count wording. No application source, runtime dependency, database schema, migration or clinical logic changed.

## Workflow evidence

| Workflow | Commit actually checked | Run | Result | Interpretation |
|---|---|---|---|---|
| M10 evaluation/security QA — after merge | `9ca84e13418ca2df44e0b03eacdd18b4ee0d71cf` | [48989624812](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48989624812) | 8/8 jobs passed | Latest M10 main-branch run after PR #106. |
| Gitleaks secret scan — after merge | `9ca84e13418ca2df44e0b03eacdd18b4ee0d71cf` | [48989624835](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48989624835) | Passed | Latest main-branch secret scan after PR #106. |
| API CI — PR #106 head | `40606ef28e3098ec80c0ff617c5b86d602bfa51e` | [48989120185](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48989120185) | 3/3 jobs passed | Quality, SQLite and PostgreSQL restricted-role/RLS checks passed on the PR head. The API push workflow filters for API/workflow/env paths, so the documentation-only merge did not trigger a new API run on main. |
| M10 — PR #106 head | `40606ef28e3098ec80c0ff617c5b86d602bfa51e` | [48989120169](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48989120169) | 8/8 jobs passed | Pre-merge PR validation. |
| Gitleaks — PR #106 head | `40606ef28e3098ec80c0ff617c5b86d602bfa51e` | [48989120121](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48989120121) | Passed | Pre-merge PR validation. |
| M11 operational validation — previous main | `5ff32fe604894c590da975d8cb122e64efba8be0` | [48987158973](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48987158973) | 5/5 jobs passed | Last main M11 run before PR #106. Its path filters did not match PR #106's documentation-only changes. |

**Release-gate consequence:** these results are not four workflows passing on one common commit. Before publishing an acquisition candidate, manually dispatch API CI, M10, M11 and Gitleaks against the exact frozen release SHA, verify each run's `head_sha`, and retain all run URLs. The connector used for this audit did not expose a workflow-dispatch action, so no manual runs were started from this audit.

## Playwright count reconciliation

The M10 workflow's Playwright step runs:

```sh
npx playwright test tests/m9 tests/m12 tests/oidc-pkce.spec.ts
```

The M10 run on main `9ca84e1` reported **248 passed** in 4.1 minutes. The passing reporter lines break down as follows:

| File selection | Passed executions |
|---|---:|
| `tests/m9-*` | 236 |
| `tests/m12-synthetic-context-replay.spec.ts` | 4 |
| `tests/oidc-pkce.spec.ts` | 8 |
| **Total** | **248** |

The Playwright configuration defines four Chromium viewport projects: desktop 1440×900, laptop 1024×768, tablet 768×1024 and mobile 390×844. The figures above are reporter test executions across the selected projects. They should not be described as 248 unique test definitions or as a local-browser-suite count.

The M10 documents' **84 passed** result is retained as the historical 30 November 2026 M10 acceptance baseline on the earlier feature-branch snapshot. It is not the latest CI count. The prior “full local browser suite: 236” wording was removed because the cited local archive verification record does not document a full local Playwright run. It documents API SQLite tests (335 passed, 24 skipped) and web installation/typecheck/lint/production build on immutable provisional source commit `4867ca64ef67782cb96bd6c037ab092cba7a116a`.

## Remaining controls

- Repository visibility was still public at this audit; owner-controlled private conversion and collaborator/access review remain outstanding before confidential buyer diligence.
- No final acquisition SHA, final source archive, release manifest, checksum, acquisition tag or GitHub Release exists.
- The previous local archive at `4867ca6` is a verified **provisional** snapshot, not the current main commit or final transfer package.
- Counsel has not reviewed title, contributor/AI-assisted contribution status, third-party asset rights, licences or transaction documents.
- Clinical acceptance, manual WCAG review, independent penetration testing, customer/pilot authorisation and clinical/regulatory approvals remain separate open gates. Product scope remains synthetic-only; no clinical validation or patient-care authorisation is claimed.
