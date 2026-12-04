# Clinical Intelligence Platform

Independent clinician-facing clinical decision-support software project. **NORTHSTAR** is the internal working codename; it is not a cleared public brand or registered trademark.

**Current status:** M4 secure API foundation is merged to main (`c4f2da6`). M5 synthetic patient-context and interoperability engineering exit criteria are complete and merged to main via PR #11 (squash merge `1be320b`). Implemented scope includes seven supported FHIR R4 resource types, JSON/CSV/offline Bundle import, immutable provenance/version history, technical data-quality flags, explicit patient grants, patient/timeline reads and tenant/site isolation with PostgreSQL RLS across all 12 M5 tables. Ruff, Mypy, pip-audit, SQLite, PostgreSQL 16 restricted-role/RLS and Gitleaks passed on the code-tested head recorded in the M5 implementation record. Full FHIR profile conformance and unit/terminology conversion are intentionally deferred until a source guide and reviewed mappings exist; original values and units are preserved without invented normalization. Synthetic endpoints are disabled outside development/test. This repository is not clinically validated, approved, certified or authorized for patient-care use.

**M6 engineering (open PR #15; not merged):** versioned rule-pack contracts, strict input/type/quality/exact-unit gates, a generic synthetic-only applicability/exclusion evaluator, immutable tenant-scoped records, PostgreSQL RLS, audit events and a guarded independent-review lifecycle are implemented. The evaluator does not generate clinical decisions or recommendations. Latest verified code head `730adbc37c8ada927bca4576ea19c71225270f84` passed API CI run `46321487605` and Gitleaks `46321487627`. M6 clinical acceptance remains blocked by the missing clinician-signed hypertension specification and independent clinician-adjudicated expected outputs. [PR #15](https://github.com/arslankhanwazir/clinical-intelligence-platform/pull/15)

**M7 synthetic engineering (open PR #17; not merged):** persistent tenant-scoped source registry, separate rights/clinical-review event ledger, bounded text-only PDF ingestion, local original-file storage, page/section chunk hashes, PostgreSQL full-text retrieval and exact citations are implemented. Download verifies full source approval-event chain before returning original PDF. Final verified head `dd811d355f8a21cd34e0e8d5dc4d3712d149dbe0` passed API CI run `46324033072` and Gitleaks `46324033089`. Real source permissions, clinician credentials and institutional authority are not verified by the application. [PR #17](https://github.com/arslankhanwazir/clinical-intelligence-platform/pull/17)

**M8 synthetic engineering (canonical PR #20; not merged):** local-only Ollama gateway, strict synthetic request/output contracts, exact evidence-linked claims, deterministic verifier, prompt-injection output rejection and safe abstention are implemented. Code head `ee764aa61351d79b06be3ed474667619bb1ed7d6` passed API CI run `46324183021` and Gitleaks `46324177788`. A live Ollama model has not yet been verified on the workstation, so the gateway stays disabled by default. No clinical output is authorized. [PR #20](https://github.com/arslankhanwazir/clinical-intelligence-platform/pull/20)

**M9 clinical workspace frontend (branch `feature/m9-clinical-workspace`):** Next.js 16 clinician-facing web workspace implementing responsive command center, synthetic patient timeline, encounter workspace, Evidence Ledger, AI draft/review surface, rule-pack browser and admin/security governance views using synthetic demonstration fixtures.

## Product boundary

The first proposed workflow is adult primary-care hypertension follow-up support. It remains an engineering hypothesis, not validated market demand, an observed clinic workflow, a clinician-approved protocol, or a regulatory determination.

The intended product direction is to organize clinician-entered patient context, expose data-quality issues, apply separately versioned clinician-approved deterministic rules, retrieve approved/versioned evidence, and prepare a draft for qualified clinician review. Any clinician review action in this prototype records a NORTHSTAR review only; it does not finalize or write to an official HIS/EHR.

## Implemented foundation (M4–M5)

- Python 3.13 API built with FastAPI, Pydantic Settings, SQLAlchemy and Alembic.
- OIDC/JWKS RS256 token-validation boundary with issuer, audience, expiry and required-claim checks; a live Keycloak realm and MFA user journey are not configured.
- Server-side role allow-list, active tenant/site membership and site-to-tenant validation, with privileged-role MFA assurance checks.
- PostgreSQL transaction-local tenant context and row-level-security verification in GitHub Actions using a restricted application role.
- Append-only audit controls and database-backed fixed-window API rate limiting.
- SQLite local test path and PostgreSQL 16 integration/security CI; Gitleaks repository-history scanning.
- Ruff formatting/lint, Mypy application type-checking and pip-audit dependency scanning pass in GitHub Actions alongside SQLite, PostgreSQL restricted-role security tests and Gitleaks (PR #10).

## Not implemented / not authorized

- M5 synthetic patient-context foundation is complete on main via PR #11 (`1be320b`): synthetic JSON/CSV/offline FHIR R4 ingestion, canonical persistence of seven supported resource types, immutable source provenance, patient-grant-gated reads, data-quality flags and PostgreSQL RLS across all 12 M5 tables. See the M5 acceptance checklist and implementation record. This is not permission for PHI or live clinic integration.
- No real patient information, production credentials, or customer data. No EHR write-back.
- No autonomous diagnosis, prescribing, treatment selection, or final clinical decision.
- No claim of clinical effectiveness, regulatory clearance, security certification, or production readiness.
- M1/M2 clinical, source-rights, privacy/legal, regulatory and institutional approval gates remain open.

## Repository map

- `.github/workflows/`: API tests, PostgreSQL security checks, secret scanning and M4 quality gates.
- `services/api/`: current FastAPI application, migrations, tests and pinned dependencies.
- `docs/`: product, architecture, safety, security, decisions and milestone records.
- `web/`: Next.js 16 clinical workspace frontend (M9), implementing all 11 clinician interfaces across 12 routes using synthetic demonstration fixtures.
- M10 evaluation/security QA and M11 deployment-hardening engineering are implemented on feature branches but not merged to main. M12 pilot readiness and M13 controlled pilot remain roadmap work.

## Quality and local development

Use the repository's `.venv` and Python 3.13. The API uses SQLite for local synthetic development; PostgreSQL RLS/security integration tests run in GitHub Actions. Docker is not required for the current Windows development loop.

From the repository root, the API test suite is run by GitHub Actions after applying Alembic migrations. See `docs/project/m4-acceptance-checklist.md` and `docs/project/m4-implementation-record.md` for the exact verification record and remaining gates.

## Safety and data handling

Use synthetic data only until all applicable clinical, regulatory, security, privacy and institutional approvals have been established. Never commit patient information, credentials, private keys or confidential third-party material. See `SECURITY.md` and `docs/safety/clinical-safety.md`.

## Project control

`docs/project/milestones.md` is the execution sequence. `docs/project/tooling-and-agent-workflow.md` describes intended coding-assistant and human-review roles. Git history is the source of truth for code and approved documentation changes.

 
**M6 engineering update (29 November 2026):** PR #15 additionally rejects client-supplied clinician approval records and source-rights clearance claims at the draft persistence boundary; rejection is audited and no record is stored. Latest verified code head: `dfeba6b5c87de9933717c220b241e974f18a4648`. GitHub Actions passed: SQLite 106 passed/9 skipped, PostgreSQL restricted-role/RLS 115 passed, Ruff format/lint, Mypy, pip-audit and Gitleaks. These are synthetic engineering tests only. They do not close clinical M6 exit criteria. PR #15 remains open/unmerged.

**M1/M2 remote close-out package:** PR #16 consolidates the already owner-approved M1 scope, a remote-only clinic workflow discovery protocol, prospective PSIM/PHL/KTH routes, PM&DC verification, source-rights disposition and DRAP/MDB public-evidence screen. It adds no external approval. M1/M2 external sign-offs remain pending. PR #16 is open/unmerged.

 
**M6 synthetic engineering demonstrator (29 Nov 2026):** `services/api/demo/m6_synthetic_demo.py` exercises nine synthetic non-clinical cases, records rule-pack/version and input/report hashes, and explicitly records no clinical logic or recommendation. Latest verified code head `5dbd7128442eab0aedf8f085fc96fdbb5d59859e`: SQLite 109 passed/9 skipped, PostgreSQL restricted-role/RLS 118 passed, quality checks and Gitleaks passed. This is not a clinician-approved hypertension rule pack.

**M7 engineering started:** a separate stacked branch is building an original, synthetic-only page-aware evidence ingestion and retrieval pipeline with provenance and source review/rights/freshness gates. Real clinical-source ingestion remains blocked pending source-specific commercial permission and clinician approval.


## M6–M8 engineering close-out — 30 November 2026

This record supersedes earlier interim milestone-status notes. PRs remain open/unmerged; no deployment or clinical use is authorized.

- **M6:** verified code head `730adbc37c8ada927bca4576ea19c71225270f84`. [API CI](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46321487605) passed (SQLite 134 passed/12 skipped; PostgreSQL 146 passed; Ruff, Mypy, pip-audit passed). [Gitleaks](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46321487627) passed. Rule approval binds the exact manifest hash; trusted evaluation requires server-resolved M7 source-version/document hashes and rights status.
- **M7:** the close-out branch carries a forward merge of the M6 head. Download verifies the full source approval-event chain before returning the original PDF; citations include immutable M7 source-version IDs. The final download-acceptance cases passed on PR #17 head `dd811d355f8a21cd34e0e8d5dc4d3712d149dbe0` (API CI `46324033072`; Gitleaks `46324033089`).
- **M8:** canonical implementation is PR #20 only; `/api/v1/ai` is the single retained gateway. Integrated orchestration is synthetic-only, with M6 deterministic output isolated from the model and exact M7 source/document/page/section provenance. The final M8 code check and history scan are recorded in the canonical M8 acceptance checklist.
- **External blockers:** clinician-signed rules and expected outcomes, real source rights/permissions, clinician and institutional authority verification, and clinical/legal/regulatory approvals remain external. The live Windows Ollama model smoke test has not been performed; no model was installed or downloaded as part of this close-out.


## Final M7 evidence-download close-out — 30 November 2026

**M7 verified final PR #17 branch head:** `dd811d355f8a21cd34e0e8d5dc4d3712d149dbe0` (two-parent forward merge from final M6 docs/code plus M7 evidence-download tests).

- **API CI:** [run 46324033072](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46324033072) passed all three jobs on the exact M7 head.
- **SQLite:** 173 passed, 17 PostgreSQL-only skips.
- **PostgreSQL 16 restricted-role/RLS:** 190 passed.
- **Quality:** Ruff format (65 files), Ruff lint, Mypy (40 files) and pip-audit (no known vulnerabilities) passed.
- **Gitleaks:** [run 46324033089](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46324033089) passed.
- **Download tests:** successful approved-clinician download; successful rights-cleared staged-document download for tenant administrator/reviewer; tampered historical event, broken previous-event hash, altered latest approval event, missing rights and cross-tenant denial. Every integrity/authorization failure returns no PDF bytes.
- **Citation lineage:** server-produced citation includes immutable M7 source-version UUID and original-document SHA-256 plus page/section/chunk hashes.

The M6 code head remains `730adbc37c8ada927bca4576ea19c71225270f84`; its code CI and Gitleaks runs are linked in the M6 acceptance checklist. M6 documentation head `5904f236d965bc74bb0925bd344baff7d98894d7` also passed API CI run `46323767342`.

**External restrictions:** no real source permissions, rights-holder authority, PM&DC registration, clinician signature or institutional approval has been independently verified. M7 remains synthetic engineering only.


## Final M6–M8 engineering close-out — 30 November 2026

This is the final engineering verification record for the milestone stack. The PR order remains **#15 → #17 → #20**. All three PRs are open/unmerged; `main` is unchanged. PRs #18 and #19 were not revived.

### M6 — rule gating and approval

- **PR #15 branch head:** `5904f236d965bc74bb0925bd344baff7d98894d7` (documentation-only head; M6 code-bearing head `730adbc37c8ada927bca4576ea19c71225270f84`).
- **API CI:** [run 46323767342](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46323767342) passed on the final PR branch head. SQLite 134 passed/12 skipped; PostgreSQL 16 restricted-role/RLS 146 passed; Ruff/Mypy/pip-audit passed.
- **Gitleaks:** [run 46323767298](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46323767298) passed on the same branch head.
- Approval events bind to the exact immutable manifest hash; reviewer membership and author/reviewer separation are enforced; complete event-chain integrity is checked. M6 source references require exact M7 version IDs and document SHA-256. Applicability/exclusion expressions execute the eight declared generic operators.

### M7 — evidence provenance and download integrity

- **PR #17 final branch head:** `dd811d355f8a21cd34e0e8d5dc4d3712d149dbe0`.
- **API CI:** [run 46324033072](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46324033072) passed on the exact head. SQLite 173 passed/17 skipped; PostgreSQL 16 restricted-role/RLS 190 passed; Ruff/Mypy/pip-audit passed.
- **Gitleaks:** [run 46324033089](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46324033089) passed on the same head.
- PDF downloads verify the complete approval-event hash chain before bytes are read/returned. Successful approved-clinician and authorised staged-reviewer/admin downloads are tested. Tampered history, broken previous hash, altered latest event, uncleared rights and cross-tenant access all fail closed with no PDF bytes. Citations carry exact immutable source-version ID and document/chunk/page/section lineage.

### M8 — canonical synthetic orchestration and extractive verifier

- **Canonical PR #20 code head:** `ee764aa61351d79b06be3ed474667619bb1ed7d6` (forward merge of final M7 head; M7 is the second parent).
- **API CI:** [run 46324183021](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46324183021) passed all jobs on the exact head. SQLite 205 passed/17 skipped; PostgreSQL 16 restricted-role/RLS 222 passed; Ruff format/lint, Mypy (49 source files) and pip-audit passed.
- **Gitleaks:** [run 46324177788](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46324177788) passed on the same head.
- Orchestration is server-owned synthetic case → trusted M6 evaluation → M7 exact-version evidence retrieval → extractive structured draft → deterministic output verification → review-ready synthetic draft or abstention.
- The response carries patient-context snapshot SHA-256, M6 rule-pack/version/manifest hash, result code/status, approval-event ID/hash, M7 source-version/document hash/jurisdiction/locator and citation page/section/chunk hashes.
- M6 deterministic rule results are not included in model input and cannot be changed by the model. A missing/invalid approved synthetic pack or exact M7 source blocks before model inference. The successful integration test uses only test-only synthetic non-clinical fixtures and a mocked local-provider response; it is not clinical guidance or real clinician approval.

### Remaining external and workstation gates

No clinician-signed hypertension rule specification, independent clinical expected-output adjudication, PM&DC credential/signature verification, real source-rights evidence, rights-holder authority or institutional/legal/regulatory approval exists. No PHI or clinical source material is present. No clinical use is authorized.

The live Ollama smoke test on the Windows workstation was **not run** because this session had GitHub repository/CI access but no access to the Windows workstation. No Ollama binary/model was installed or downloaded. Ollama remains loopback-only, synthetic-only and disabled by default.

**Final scope:** M6–M8 software engineering and GitHub CI are verified. This is an engineering freeze, not clinical approval, regulatory clearance, production readiness or permission to process patient data.


### Final PR #20 branch-head verification (documentation-only tail)

- **Final PR #20 branch head:** `7ca157e5dd2314bebf83b520f8162024a0ccc854`. This documentation-only commit follows code-bearing M8 merge head `ee764aa61351d79b06be3ed474667619bb1ed7d6`; it changes only the README and M6/M7 acceptance records and does not change M8 runtime code, tests or workflow configuration.
- **API CI on the exact final branch head:** [run 46324546391](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46324546391) passed all jobs — SQLite 205 passed/17 skipped; PostgreSQL 16 restricted-role/RLS 222 passed; Ruff format/lint, Mypy (49 source files) and pip-audit passed.
- **Gitleaks on the exact final branch head:** [run 46324546382](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46324546382) passed.


## M10 Evaluation & Security QA Close-out — 30 November 2026

- **Branch:** `feature/m9-clinical-workspace` (commit `c942495fe6ed245cb318dafb7a55298c70ed7a96`).
- **Synthetic Safety Benchmark:** 8/8 scenario categories (13/13 tests) passed. Redacted benchmark report emitted to `artifacts/m10-synthetic-benchmark-report.json`.
- **Local Ollama Adversarial Evaluation:** Evaluated on loopback `http://127.0.0.1:11434` against local `llama3.2:1b`. Direct/indirect prompt injections, rule tampering, and unauthorized tool calls successfully prevented; rigorous scoring recorded in `artifacts/m10-ollama-adversarial-report.json`.
- **Security Audits:** Semgrep (0 findings), Trivy filesystem/dependency scan (0 vulnerabilities), CycloneDX 1.7 SBOM (101 components), and ZAP OpenAPI scan cleanly passed.
- **Frontend Contrast & Visual Blueprint:** Sticky topbar converted to high-contrast solid surface without blur (`globals.css`); AxeBuilder WCAG 2.2 AA accessibility checks passed with `color-contrast` enabled across 84/84 tests.


## M11 Deployment Hardening, Recovery & Operational Readiness — 30 November 2026

- **Branch:** `feature/m11-deployment-hardening`.
- **Linux Single-Site Deployment (`deploy/linux/`):** Hardened systemd sandboxing (`ProtectSystem=strict`, `NoNewPrivileges=yes`, `CapabilityBoundingSet=`, unprivileged users `northstar-api` and `northstar-web`), NGINX reverse-proxy with TLS 1.2/1.3, HSTS, security headers, and blocked `/metrics`.
- **Next.js Standalone Build:** Standalone compilation (`output: "standalone"`) generating production `.next/standalone/server.js`.
- **Production Backup & Disaster Recovery:** pgBackRest physical backup configuration with AES-256 encryption, continuous WAL archiving for Point-in-Time Recovery (PITR), automated timers, and restore drill runner (`restore_drill.sh`). Post-restore integrity runner (`restore_verifier.py`) confirms DB connectivity, schema head, foreign keys, tenant isolation, and cryptographic SHA-256 audit hash-chain continuity.
- **Zero-PHI Observability:** Technical allowlist JSON logging formatter (`ZeroPHIJsonFormatter`) suppressing all patient, clinical narrative, prompt, token, and raw SQL data; low-cardinality Prometheus metrics with sanitized route templates (`/api/v1/patients/{id}`); safe content-free `/health/ready` probe.
- **Controlled Read-Only FHIR R4 Adapter:** Ingestion adapter supporting 8 core clinical resources with base URL allowlisting, HTTPS enforcement, 15-second timeouts, 2 MB size limits, cryptographic provenance tagging, and Zero EHR write-back.
- **Release Deployment & Automated Rollback:** Atomic symlink switching (`/opt/northstar/current -> /opt/northstar/releases/<version>`), pre-migration backup gate, and automated symlink rollback on failed health check with zero automated schema downgrade.
- **M11 Linux CI:** GitHub Actions workflow `.github/workflows/m11-linux-validation.yml` testing shell syntax, systemd units, NGINX config, PostgreSQL 16 RLS, Python suites, and Next.js standalone build.

**M11 verification status (1 December 2026):** Latest branch head `57792e8d71a9331f6cd978b4e23bba85a2b7aaa4` passed M11 Linux validation, shared API CI, M10 evaluation/security QA, and Gitleaks. The M11 backend job reported 47 passed; shared API jobs reported SQLite 272 passed/18 skipped and PostgreSQL 290 passed. The 84-test Playwright/Axe suite, Semgrep, Trivy, SBOM, npm audit, and isolated ZAP API scan also passed. These are repository/CI results, not a physical site deployment. The branch remains `feature/m11-deployment-hardening`; it is not merged to `main`.

**Open site acceptance gates:** A real Linux host install, measured performance sizing, physical pgBackRest restore, independent encrypted/versioned backup and restore of the evidence PDF store (not covered by pgBackRest), institutional TLS/DNS and live FHIR mTLS, plus clinical/privacy/legal/institutional sign-offs remain pending. No patient use is authorized.
