# SYNTELIO — Technical Diligence Brief

**Prepared:** 12 December 2026  
**Status:** Buyer-review draft · synthetic engineering evidence only  
**Repository:** `arslankhanwazir/clinical-intelligence-platform`

## 1. Product boundary

SYNTELIO is a preclinical clinical-intelligence engineering foundation intended to sit alongside an existing HIS/EHR. It is not an EHR replacement, autonomous clinician, approved clinical decision-support product or production hospital deployment.

The source uses a modular-monolith architecture with a Next.js/TypeScript frontend and a FastAPI/Python API. Relational persistence, tenant-scoped authorisation, rule/evidence governance, context capture/replay, AI gateway/lineage and operational tooling are contained within the repository.

## 2. Component inventory

| Layer | Implemented engineering | Buyer diligence limitation |
|---|---|---|
| Web workspace | 12 application routes: command centre, patient directory/profile, encounters, evidence, rule packs, review queue, audit/security, evaluation, integrations, administration | Screens contain synthetic fixtures; some authenticated screens require an API/OIDC setup not bundled as a live service |
| API | FastAPI/Pydantic modular backend, SQLAlchemy, Alembic migrations, API schemas/tests | No production customer deployment |
| Identity/access | OIDC token-verification boundary, tenant/site scopes, RBAC and privileged assurance gates | No live Keycloak realm, production MFA/ACR or institutional identity lifecycle proven |
| Data/isolation | Relational models, tenant-scoped operations and PostgreSQL RLS | CI tests are not a customer deployment or independent certification |
| Patient context | Explicit-grant synthetic patient selection, source metadata, context fingerprints, quality flags | E8 clinical input mapping not approved; no clinical interpretation |
| Replay/comparison | Immutable synthetic encounter snapshots, reopen/replay, current-vs-saved classification and saved comparison receipts | Authenticated API session required; synthetic fixtures only |
| Evidence | Source registry, version/citation locators, hashes, rights/freshness/review states | No approved clinical guideline corpus or transferred third-party source rights |
| Deterministic rules | Versioned rule-pack lifecycle, approval metadata, candidate kernel boundary and execution gate | Clinical rule execution is blocked; no clinician-approved thresholds or rule pack |
| AI gateway | Fixed synthetic case, structured output, verification/abstention interfaces and immutable decision-run records | No patient-specific AI; fixed `SYNTH-CASE-001`, patient link `not_linked`; live model/verifier not available in fallback demo |
| Decision lineage | Read-only history, model/prompt/rule/evidence references, stored draft body, review/finalisation refs and integrity result | Authenticated API and a stored run are required for UI display; PR #90 proves synthetic create-to-lineage API readback |
| Audit | Append-only event/hash-chain infrastructure and read-only explorer | Browser fixture check compares stored hashes in a displayed window only; no independent tamper-proof certification |
| Interoperability | Read-only FHIR R4 adapter/interfaces and tests | No external production EHR feed; CDS Hooks not live-connected |
| Operations | Linux package/systemd/NGINX, monitoring, backup/restore and rollback tooling | Encrypted pgBackRest restore proven on disposable CI host only; target-host RTO/RPO untested |

## 3. Architecture and data-flow boundaries

1. The web workspace calls the API using an authenticated tenant session where configured.
2. Server-side authorisation and tenant scopes constrain access to the relevant records.
3. Synthetic patient/encounter context can be fingerprinted, captured into an immutable replay and compared to current records.
4. The context replay preserves source identities, versions, payload hashes and quality flags; it is not a clinical decision and is not automatically passed into the AI draft route.
5. The separate AI draft route accepts the fixed server-owned case `SYNTH-CASE-001`. It remains explicitly `patient_link: not_linked`.
6. Decision-run lineage records the synthetic draft, model/prompt/rule/evidence references, integrity data and any review/finalisation records.
7. Clinical rule execution and E8 patient-input mapping remain blocked until a qualified clinical governance process approves them.

## 4. Verification evidence

The application-code validation baseline is `6856f7d` (merged PR #95); API CI, M10 security/evaluation and M11 Linux operational validation passed within their recorded scopes. PR #105 adds same-head API/M10/M11/Gitleaks verification for the acquisition candidate; see the controlling M14 tracker for final conclusions.

- API CI: SQLite tests, PostgreSQL 16 restricted-role/RLS tests and quality checks.
- M10: CycloneDX SBOM, npm audit, Semgrep, Trivy, ZAP against a synthetic API, synthetic safety benchmark and responsive/axe Playwright regression.
- M11: Linux package/script checks, backend verification, PostgreSQL RLS/audit, frontend production build/lint and encrypted pgBackRest physical restore to a disposable CI host.
- PR #90: 335 SQLite tests passed / 24 skipped; PostgreSQL restricted-role/RLS and quality checks passed. It adds successful synthetic draft create-to-lineage readback, exact stored-body match, SHA-256 recomputation and `integrity.status = verified`.

These are repository/CI proofs within their tested environments. They do not establish clinical efficacy, customer production readiness, target-host recovery SLAs or independent security certification.

## 5. Performance and operational evidence

One owner-run synthetic target-PC benchmark reported 20/20 requests at concurrency 2, p50 6.17 seconds, p95 7.01 seconds, 0.33 requests/second, mean CPU 92.1% and minimum available RAM 511 MB. It is one run, not a repeatability/capacity assessment.

The encrypted physical pgBackRest full backup/restore was exercised on a disposable GitHub CI host. A customer/target-host restore drill and measured RTO/RPO have not been completed.

## 6. Security, licence and IP diligence

- The main ruleset requires pull requests and SQLite, PostgreSQL security and quality checks. It requires zero independent approvals; buyer write access should not be granted without an owner decision on access policy.
- M10 security automation passed within the cited CI scope. No independent penetration test, SOC 2 or ISO 27001 certification is claimed.
- The proprietary root `LICENSE` states all rights reserved for original project materials; that statement is not a legal title opinion. The PR #105 M10 SBOM review classified the 37 blank licence fields as 16 Python package records (15 unique direct pins), 13 CI action references, one private internal workspace and seven file records. The Gitleaks Action uses a separate non-transferable EULA; a corporate buyer must obtain its own entitlement or replace that CI workflow before use under an Organization Account.
- The direct Python package pins and npm lock/SBOM declarations have been inventoried. A complete transitive Python lock, shipped-file licence notices and final runtime distribution review remain open.
- The 709-commit history includes Git metadata identifying 58 Claude author entries and 59 Claude committer entries. This requires owner/counsel classification; Git metadata alone does not determine authorship or title.
- Fonts, icons, images, model weights, source documents, workflow actions, contributor obligations and any employment/contract restrictions must be reconciled before transfer.

## 7. Buyer-funded productisation work

The acquiring organisation would own the clinical intended-use definition, clinician-led E8 field mapping, approved rules/evidence, hazard and clinical validation, jurisdiction-specific legal/regulatory path, live identity/MFA, customer FHIR/HIS integration, target-host recovery, production security assessment, deployment, support and distribution.

## 8. References

- Repository: https://github.com/arslankhanwazir/clinical-intelligence-platform
- PR #90 lineage readback: https://github.com/arslankhanwazir/clinical-intelligence-platform/pull/90
- PR #91 product/document reconciliation: https://github.com/arslankhanwazir/clinical-intelligence-platform/pull/91
- PR #92 dependency/licence inventory: https://github.com/arslankhanwazir/clinical-intelligence-platform/pull/92
- PR #93 Git commit attribution appendix: https://github.com/arslankhanwazir/clinical-intelligence-platform/pull/93
- PR #94 provisional source manifest/runbook: https://github.com/arslankhanwazir/clinical-intelligence-platform/pull/94

*This brief is a technical summary for diligence, not a warranty, clinical safety assessment, regulatory opinion or legal title opinion.*
