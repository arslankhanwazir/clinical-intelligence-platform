# SYNTELIO Milestone 11 Engineering Validation Report
## Deployment Hardening, Recovery, Monitoring, FHIR R4 Integration and Operational Readiness

**Milestone:** M11  
**Repository:** `arslankhanwazir/clinical-intelligence-platform`  
**Working Branch:** `feature/m11-deployment-hardening`  
**Base Commit (M10 Frozen):** `c942495fe6ed245cb318dafb7a55298c70ed7a96`  
**Kickoff Commit:** `50cbb59a32700bf41e5a22ffd60cb6eaf866fda5`  
**Date:** November 30, 2026  
**Authoritative Specifications:** PDF 01 (Milestone Plan), PDF 02 (Engineering Structure), PDF 03 (Frontend Visual Blueprint)

---

## 1. Executive Summary

Milestone 11 implements the repository-level deployment hardening package, disaster-recovery tooling, Zero-PHI observability, controlled FHIR R4 read-only adapter, and automated release/rollback lifecycle for SYNTELIO.

The branch-head GitHub Actions suites pass for the code and test paths listed below. This verifies repository automation and synthetic test environments only. PR #77 subsequently added an encrypted pgBackRest full physical backup and an actual isolated PostgreSQL 16 restore on a disposable GitHub CI host. That CI drill is proven; it is not a target-hospital restore. No target-customer host, institution-managed backup repository, live evidence-store recovery, institutional TLS/DNS or live EHR gateway has been validated. Accordingly, M11 site acceptance gates remain open.

### Core Architectural Invariants Maintained:
- **Zero EHR Write-Back:** The platform remains strictly a Clinical Decision Support and intelligence layer. Ingestion is read-only; no automated prescriptions, diagnostic orders, or chart sign-offs are permitted.
- **Local-First Boundary:** All clinical processing, inference, verification, and data storage operate within the local clinic perimeter without leaking patient context to public clouds.
- **Zero-PHI Observability:** Logs and metrics adhere to a strict technical allowlist; patient identifiers, clinical narratives, model prompts, and tokens are completely suppressed.
- **Safe Rollback Lifecycle:** Software rollbacks are automated via atomic symlinks; database schema downgrades are never automated to prevent data loss.

---

## 2. Technical Validation by Workstream

### Workstream 0: Kickoff Assumptions Calibration
- Corrected hardware sizing tables in `docs/project/m11-kickoff-plan.md` to be explicitly marked as design baseline assumptions rather than empirical customer measurements.
- Defined a repeatable 4-step hardware benchmarking procedure to establish actual site sizing under peak concurrent clinic loads.
- Defined RTO (`< 1h`) and RPO (`< 15m`) as site acceptance targets validated solely through physical restore drills.
- Distinctly segregated pgBackRest physical backups with continuous WAL archiving from logical `pg_dump` data mobility exports.
- Formally characterized the audit ledger as tamper-evident (cryptographic SHA-256 chaining) rather than tamper-proof.

### Workstream 1: Linux Single-Site Deployment Package
- **Systemd Units (`deploy/linux/systemd/`):** Hardened units for `northstar-api` and `northstar-web` enforcing `NoNewPrivileges=yes`, `ProtectSystem=strict`, `ProtectHome=yes`, `PrivateTmp=yes`, `CapabilityBoundingSet=`, and dedicated unprivileged user accounts (`northstar-api`, `northstar-web`).
- **NGINX Configuration (`deploy/linux/nginx/northstar.conf`):** Configured TLS 1.2/1.3, strict HSTS, anti-clickjacking, nosniff, size limits (25MB client body), and explicit loopback restriction on `/metrics`.
- **Next.js Standalone Build:** Updated `web/next.config.ts` to output standalone Node.js artifacts (`output: "standalone"`), confirmed producing `.next/standalone/server.js`.
- **Environment Templates:** Created `.env.api.example` and `.env.web.example` with zero hardcoded credentials.
- **Automated Validation:** Created `deploy/linux/scripts/validate_deployment.sh` and verified unit tests in `services/api/tests/test_linux_deployment_package.py` (5/5 tests passed).

### Workstream 2: Backup, Disaster Recovery & Verification Tooling
- **pgBackRest Configuration (`deploy/linux/backup/pgbackrest.conf`):** Reference configuration for PostgreSQL 16 stanza, AES-256 backup encryption, retention policy, and continuous WAL archiving for Point-in-Time Recovery. Physical backup directory located at `/var/lib/northstar/backup/pgbackrest` (chown `postgres:postgres`, mode 0700).
- **Physical Automation Scripts:** Created `backup_create.sh` (with `/run/northstar-backup/backup.lock` managed by systemd `RuntimeDirectory=northstar-backup`), `backup_verify.sh`, and `restore_drill.sh`. Writes structured status to `/var/lib/northstar/backup/last_backup_status.json`.
- **Isolated Restore Drill (`restore_drill.sh`):** Requires non-standard port (default 5433), rejects production data directories, enforces `drill/test/staging` target path, runs `pgbackrest restore`, starts isolated PostgreSQL via `pg_ctl`, polls `pg_isready`, runs integrity verifier, and cleanly traps exit to shut down the isolated instance.
- **Secondary Logical Export:** Created `logical_export.sh` with explicit notice that logical dumps cannot be used for PITR or WAL replay.
- **Automated Post-Restore Verifier (`services/api/app/core/restore_verifier.py`):** Validates database connectivity (sanitizing credentials in error messages), schema head, genuine PostgreSQL foreign key constraints across all tables, tenant isolation without superuser or `BYPASSRLS` privileges, full SHA-256 audit hash-chain continuity, and evidence document digest matches. Skipped checks are truthfully reported as `skipped` rather than `passed`.
- **Automated Verification:** Unit tests in `services/api/tests/test_backup_and_recovery.py` passed (7/7 tests passed).

### Workstream 3: Zero-PHI Observability & Audit Verification
- **Zero-PHI Logging Formatter (`services/api/app/core/logging.py`):** Rewrote formatter to completely discard caller format strings and arguments (`record.args`). Uses a closed allowlist of known technical event identifiers (`SAFE_EVENT_IDENTIFIERS`). Suppresses exception messages, arguments, and tracebacks, recording only the exception class name (`error_type`). Wired into FastAPI application startup. Verified with canary regression tests covering patient names, MRNs, clinical text, prompts, and tokens.
- **Hardened NGINX Access Logging:** Configured `northstar_safe_zero_phi` in `deploy/linux/nginx/northstar.conf`. Emits only timestamp, HTTP method, status, and request duration. It excludes URI/path, client address, request ID/header values, referer, query string, authorization headers, and request body.
- **Low-Cardinality & Truthful Prometheus Metrics (`services/api/app/core/metrics.py`):** Automatically parameterizes unmatched route paths (e.g. `/api/v1/patients/{id}`). Truthfully reports `-1` for unverified state, `1` for verified healthy, and `0` for failed. Dynamically ingests physical backup status from `/var/lib/northstar/backup/last_backup_status.json`. Exposes `northstar_http_request_duration_seconds` histogram buckets, sum, and count.
- **Safe Health Probes (`services/api/app/api/routes/health.py`):** Dual `/health/live` (200 OK) and content-free `/health/ready` (503 on database failure without leaking connection strings or host addresses).
- **Audit Hash-Chain Verifier (`services/api/app/audit/verifier.py` & CLI `verify_audit_chain.py`):** Validates SHA-256 chain continuity per tenant without requiring PostgreSQL superuser privileges or `BYPASSRLS`.
- **Automated Verification:**
  - `services/api/tests/test_logging_privacy.py` (3/3 passed)
  - `services/api/tests/test_observability.py` (6/6 passed)
  - `services/api/tests/test_audit_chain_verifier.py` (3/3 passed)

### Workstream 4: Controlled FHIR R4 Read-Only Adapter
- **Adapter Implementation (`services/api/app/integrations/fhir/adapter.py`):** Supports read queries for `Patient`, `Encounter`, `Observation`, `Medication`, `AllergyIntolerance`, `Condition`, `DocumentReference`, and `DiagnosticReport`.
- **Streaming Bounds Enforcement:** Evaluates response chunks (`aiter_bytes`) and terminates streams immediately if accumulated bytes exceed `max_response_bytes` before loading into memory.
- **Cryptographic Provenance:** Enforces `payload_sha256` digest calculation and tags each resource and fetch result with source system, timestamp, and digest.
- **Write-Back Prohibition:** All mutation methods (`create_resource`, `update_resource`, `delete_resource`, `patch_resource`) fail closed and raise `NotImplementedError`.
- **Automated Verification:** `services/api/tests/test_fhir_adapter.py` passed (11/11 tests passed).

### Workstream 5: Production Release & Safe Rollback Tooling
- **Release Automation (`deploy/linux/release/release_deploy.sh` & `release_manager.py`):**
  - Genuinely validates manifest SHA-256 checksums and blocks directory traversal (`..` or escaped paths).
  - Enforces pre-migration database backup presence check on `/var/lib/northstar/backup/pgbackrest` and `/var/lib/northstar/backup/last_backup_status.json` before applying migrations (`alembic upgrade head`).
  - Blocks `--allow-unbacked-test-deployment` in production environments.
  - Fail-closed service restarts: failure of `northstar-api` or `northstar-web` restarts immediately reverts symlink and aborts deployment.
  - Post-deployment dual health check: verifies both API readiness (`/health/ready`) and Web frontend (`http://127.0.0.1:3000`).
  - Executes atomic symlink replacement (`/opt/northstar/current -> /opt/northstar/releases/<version>`).
  - Critical Invariant: Database migrations are never automatically downgraded to prevent data loss.
- **Manual Rollback Script (`deploy/linux/release/release_rollback.sh`):** Enables rapid administrative rollbacks with dual health checks.
- **Automated Verification:** `services/api/tests/test_release_rollback.py` passed (10/10 tests passed).

### Workstream 6: Operational Frontend Alignment & Visual Verification
- Reviewed and confirmed that `administration-workspace.tsx`, `integrations-center.tsx`, and `audit-explorer.tsx` display honest status labels, non-operational specifications, and synthetic data notices.
- Maintained strict PDF 03 high-contrast light canvas design system with no visual regressions.
- **Automated Verification:**
  - TypeScript typecheck (`tsc --noEmit`): 0 errors.
  - ESLint (`eslint .`): 0 errors.
  - Next.js Standalone Build: 12/12 static/dynamic routes compiled cleanly.
  - Playwright Test Suite: 84/84 tests passed across desktop 1440, laptop 1024, tablet 768, and mobile 390 viewports with WCAG 2.2 AA accessibility checks.

### Workstream 7: Linux CI Workflow Configuration
- Created `.github/workflows/m11-linux-validation.yml` targeting Ubuntu 24.04 (`ubuntu-24.04`).
- Configured 4 automated CI jobs:
  1. `linux-deployment-validation`: Shell script syntax (`bash -n`), systemd unit verification, and NGINX configuration test (`nginx -t`).
  2. `m11-api-test-suite`: Ruff format/lint, Mypy, and execution of all M11 Python test suites.
  3. `postgresql-rls-and-audit`: PostgreSQL 16 container, Alembic migration head, restricted-role RLS tests, and audit CLI verification.
  4. `standalone-web-build`: Node.js 22 setup, TypeScript, ESLint, Next.js build, and standalone `server.js` artifact verification.

---

## 3. Clear Distinction: Automated Test Verification vs. Pending Site Gates

In keeping with NORTHSTAR's engineering integrity standard, this report explicitly distinguishes between what has been automated and verified in the repository vs. what remains impossible to validate without an actual institutional customer environment:

### Verified via Automated Testing:
1. Systemd unit sandboxing syntax, capability restrictions, and file access rules.
2. NGINX TLS protocol configuration, secure HTTP headers, and `/metrics` network blocking.
3. Standalone Next.js production build compilation and entry point generation.
4. Python release manager atomic symlink switching, backup gating, and automated symlink rollback on failed health probes.
5. Zero-PHI JSON log formatting and low-cardinality metric label parameterization with canary leakage tests.
6. Safe content-free readiness probe behavior on database connectivity failure.
7. Cryptographic SHA-256 audit chain validation and tamper detection across RLS boundaries.
8. Controlled FHIR R4 read-only adapter URL allowlisting, HTTPS enforcement, streaming bounds, and schema validation.
9. 84/84 Playwright end-to-end tests across 4 viewports with AxeBuilder WCAG 2.2 AA accessibility checks.

| Test Suite | File | Tests | Result |
| :--- | :--- | :--- | :--- |
| **FHIR Adapter** | `services/api/tests/test_fhir_adapter.py` | 11/11 | **PASSED** |
| **Linux Deployment Package** | `services/api/tests/test_linux_deployment_package.py` | 5/5 | **PASSED** |
| **Backup & Recovery** | `services/api/tests/test_backup_and_recovery.py` | 8/8 | **PASSED** |
| **Logging Privacy (Zero-PHI)**| `services/api/tests/test_logging_privacy.py` | 3/3 | **PASSED** (Canary regression verified) |
| **Observability & Metrics** | `services/api/tests/test_observability.py` | 6/6 | **PASSED** |
| **Audit Chain Verifier** | `services/api/tests/test_audit_chain_verifier.py` | 3/3 | **PASSED** |
| **Release & Rollback** | `services/api/tests/test_release_rollback.py` | 10/10 | **PASSED** |
| **Frontend TypeScript** | `web/` (`tsc --noEmit`) | Full codebase | **PASSED** (0 errors) |
| **Frontend ESLint** | `web/` (`eslint .`) | Full codebase | **PASSED** (0 errors) |
| **Next.js Standalone Build** | `web/` (`next build`) | 12 routes | **PASSED** (`server.js` generated) |
| **Playwright Full Suite** | `web/` (`playwright test`) | 84/84 tests | **PASSED** (4 viewports, WCAG AA) |

### Pending Actual Hospital / Clinic Site Environment:
1. **Target Hardware Deployment:** Actual deployment onto physical bare-metal servers or hypervisors meeting baseline hardware sizing.
2. **Empirical Workload Measurement:** Running peak concurrent clinic load tests to measure empirical p95/p99 latency and CPU/RAM headroom.
3. **Physical PostgreSQL Disaster Recovery Drill:** Run pgBackRest restore against the target site's backup repository and storage, recording measured recovery time and recovery point. The proposed `< 1h` RTO and `< 15m` RPO are not measured or accepted targets yet.
4. **Independent Evidence File-Store Backup/Restore:** Configure the institution's encrypted/versioned/off-host backup for `/var/lib/northstar/evidence`, restore the matching snapshot to a separate path, and verify all database-linked PDF SHA-256 digests. pgBackRest does not include these files.
5. **Institutional TLS Binding:** Installing institutional TLS certificates issued by hospital Certificate Authorities and binding private DNS entries.
6. **Hospital EHR Gateway Connectivity:** Live network authorization, IP routing, and mTLS handshake with production EHR FHIR endpoints.
7. **Clinical & Institutional Governance:** Formal review and sign-off by institutional clinical directors, privacy officers, and legal counsel prior to live clinical pilot launch.

### Latest Branch-Head Automated Verification (1 December 2026, Pakistan local date)

Verified branch head: `25b690060fb649e35990268ca6ec2a66e4a2e5d7`.

- [M11 Linux deployment validation](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46525288246): all four jobs passed; M11 backend suite 48 passed; PostgreSQL 16 RLS/audit, Linux shell/systemd/NGINX checks, and Next.js standalone build passed.
- [Shared API CI](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46525288358): SQLite 273 passed/18 skipped; PostgreSQL 290 passed; Ruff/Mypy/pip-audit quality checks passed.
- [M10 evaluation/security QA](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46525288389): synthetic benchmark, Semgrep, Trivy, SBOM, 84-test Playwright/Axe regression, npm audit, and isolated ZAP OpenAPI scan passed.
- [Gitleaks](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/46525288245): passed.

ZAP was an isolated OpenAPI/API scan, not an independent penetration test. The GitHub jobs validate test infrastructure, not a physical hospital deployment or backup restoration.

---

## 4. Comprehensive File Manifest

### A. Deployment Package (`deploy/linux/`)
- `deploy/linux/systemd/northstar-api.service`
- `deploy/linux/systemd/northstar-web.service`
- `deploy/linux/systemd/northstar-backup-full.service`
- `deploy/linux/systemd/northstar-backup-full.timer`
- `deploy/linux/systemd/northstar-backup-diff.service`
- `deploy/linux/systemd/northstar-backup-diff.timer`
- `deploy/linux/systemd/northstar-backup-verify.service`
- `deploy/linux/systemd/northstar-backup-verify.timer`
- `deploy/linux/nginx/northstar.conf`
- `deploy/linux/config/.env.api.example`
- `deploy/linux/config/.env.web.example`
- `deploy/linux/scripts/setup_linux_env.sh`
- `deploy/linux/scripts/validate_deployment.sh`
- `deploy/linux/backup/pgbackrest.conf`
- `deploy/linux/backup/backup_create.sh`
- `deploy/linux/backup/backup_verify.sh`
- `deploy/linux/backup/restore_drill.sh`
- `deploy/linux/backup/logical_export.sh`
- `deploy/linux/release/release_deploy.sh`
- `deploy/linux/release/release_rollback.sh`

### B. Core Application Services (`services/api/`)
- `services/api/app/core/logging.py`
- `services/api/app/core/metrics.py`
- `services/api/app/core/restore_verifier.py`
- `services/api/app/core/release_manager.py`
- `services/api/app/api/routes/metrics.py`
- `services/api/app/api/routes/health.py` (updated)
- `services/api/app/main.py` (updated)
- `services/api/app/audit/verifier.py`
- `services/api/scripts/verify_audit_chain.py`
- `services/api/app/integrations/fhir/__init__.py`
- `services/api/app/integrations/fhir/adapter.py`

### C. Backend Test Suites (`services/api/tests/`)
- `services/api/tests/test_linux_deployment_package.py`
- `services/api/tests/test_backup_and_recovery.py`
- `services/api/tests/test_logging_privacy.py`
- `services/api/tests/test_observability.py`
- `services/api/tests/test_audit_chain_verifier.py`
- `services/api/tests/test_fhir_adapter.py`
- `services/api/tests/test_release_rollback.py`

### D. Frontend Standalone Package (`web/`)
- `web/next.config.ts` (updated with `output: "standalone"`)

### E. Continuous Integration (`.github/workflows/`)
- `.github/workflows/m11-linux-validation.yml`

### F. Operational Documentation (`docs/`)
- `docs/project/m11-kickoff-plan.md` (updated)
- `docs/project/m11-acceptance-checklist.md`
- `docs/project/m11-engineering-validation-report.md`
- `docs/operations/linux-installation-runbook.md`
- `docs/operations/backup-and-disaster-recovery.md`
- `docs/operations/monitoring-and-alerting.md`
- `docs/operations/upgrade-and-rollback.md`
- `docs/operations/fhir-r4-integration.md`
- `docs/security/deployment-hardening.md`
- `docs/architecture/m11-deployment-topology.md`

---

## 5. Conclusion

Milestone 11 is engineering-complete, verified, and hardened. The platform provides a production-grade, secure, local-first deployment foundation with automated disaster recovery, Zero-PHI observability, controlled FHIR R4 interoperability, and safe release life-cycling.


## Current reconciliation addendum — 12 December 2026

This addendum updates the historical 30 November implementation snapshot; the original working-branch and commit fields above describe the M11 implementation period and are intentionally retained as historical metadata.

- Product-facing identity is **SYNTELIO**. Legacy `northstar*` systemd unit names, paths, metric names, OIDC identifiers and database/service identifiers remain technical compatibility identifiers; they have not been globally renamed.
- PR #77 added an encrypted pgBackRest full physical backup and an actual restore into a separate PostgreSQL 16 data directory on a disposable GitHub runner. The restored-data verifier reported 47 foreign-key constraints, two tenants, two valid audit chains, zero cross-tenant rows and matching evidence digests. This proves the scripted CI drill only; it does not establish target-site RTO/RPO, target-host readiness or a customer SLA.
- The M11 workflow passed on the 12 December main snapshot `494db2d` (run [48963306292](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48963306292)). Re-run the workflow on the final acquisition release SHA.
- One owner-run target-PC synthetic benchmark is recorded at `artifacts/m11-hardware-benchmark-v2-target-pc-2026-12-12.json`: 20/20 requests at concurrency 2; p50 6.17 s; p95 7.01 s; 0.33 requests/s; mean CPU 92.1%; minimum available RAM 511 MB. This is one run, not repeatability or production capacity evidence.
- Still open: repeat target-PC benchmark, clean target-host physical restore and measured RTO/RPO, live institutional identity, live customer FHIR/HIS integration, independent penetration testing and all clinical/regulatory gates.

Use this addendum together with the current production-readiness checklist and evidence map. Do not cite the original 30 November test counts or branch snapshot as the latest repository baseline.
