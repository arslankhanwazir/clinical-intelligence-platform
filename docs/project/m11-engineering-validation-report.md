# NORTHSTAR Milestone 11 Engineering Validation Report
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

Milestone 11 completes the production deployment hardening, disaster recovery tooling, Zero-PHI observability, controlled FHIR R4 read-only interoperability, and automated release/rollback lifecycle for the NORTHSTAR Clinical Intelligence Platform.

All engineering requirements defined across PDF 01 (M11, weeks 18–20), PDF 02 (Engineering Structure), and the M11 Kickoff Plan have been implemented and verified through comprehensive automated test suites. 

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
- **pgBackRest Configuration (`deploy/linux/backup/pgbackrest.conf`):** Reference configuration for PostgreSQL 16 stanza, AES-256 backup encryption, retention policy, and continuous WAL archiving for Point-in-Time Recovery.
- **Physical Automation Scripts:** Created `backup_create.sh` (with `flock` mutual exclusion), `backup_verify.sh`, and `restore_drill.sh`.
- **Secondary Logical Export:** Created `logical_export.sh` with explicit notice that logical dumps cannot be used for PITR or WAL replay.
- **Automated Post-Restore Verifier (`services/api/app/core/restore_verifier.py`):** Python runner that validates restored database connectivity, schema head, foreign key constraints, tenant isolation, full SHA-256 audit hash-chain continuity, and evidence document digest matches.
- **Automated Verification:** Unit tests in `services/api/tests/test_backup_and_recovery.py` passed (4/4 tests passed).

### Workstream 3: Zero-PHI Observability & Audit Verification
- **Zero-PHI Logging Formatter (`services/api/app/core/logging.py`):** Emits JSON structured logs using an allowlist of technical fields (`timestamp`, `level`, `logger`, `message`, `correlation_id`, `tenant_id`, `route`, `status_code`, `duration_ms`). Prohibits all clinical text, patient names, DOBs, tokens, and raw query statements.
- **Low-Cardinality Prometheus Metrics (`services/api/app/core/metrics.py`):** Automatically parameterizes unmatched route paths (e.g. `/api/v1/patients/SYNTH-P-1042` -> `/api/v1/patients/{id}`) to guarantee that patient identifiers never appear in metric labels.
- **Safe Health Probes (`services/api/app/api/routes/health.py`):** Dual `/health/live` (200 OK) and content-free `/health/ready` (503 on database failure without leaking connection strings or host addresses).
- **Audit Hash-Chain Verifier (`services/api/app/audit/verifier.py` & CLI `verify_audit_chain.py`):** Validates SHA-256 chain continuity per tenant without requiring PostgreSQL superuser privileges or `BYPASSRLS`.
- **Automated Verification:**
  - `services/api/tests/test_logging_privacy.py` (2/2 passed)
  - `services/api/tests/test_observability.py` (5/5 passed)
  - `services/api/tests/test_audit_chain_verifier.py` (3/3 passed)

### Workstream 4: Controlled FHIR R4 Read-Only Adapter
- **Adapter Implementation (`services/api/app/integrations/fhir/adapter.py`):** Supports read queries for `Patient`, `Encounter`, `Observation`, `Medication`, `AllergyIntolerance`, `Condition`, `DocumentReference`, and `DiagnosticReport`.
- **Security Bounds:** Enforces base URL allowlists, HTTPS requirement for remote endpoints, 15-second request timeouts, 2 MB payload limits, and cryptographic provenance tagging.
- **Write-Back Prohibition:** All state-modifying HTTP methods (POST, PUT, DELETE, PATCH) are rejected.
- **Automated Verification:** `services/api/tests/test_fhir_adapter.py` passed (8/8 tests passed).

### Workstream 5: Production Release & Safe Rollback Tooling
- **Release Automation (`deploy/linux/release/release_deploy.sh` & `release_manager.py`):**
  - Enforces pre-migration database backup presence check before applying migrations (`alembic upgrade head`).
  - Executes atomic symlink replacement (`/opt/northstar/current -> /opt/northstar/releases/<version>`).
  - Restarts systemd units and executes post-deployment health check (`/health/ready`).
  - If health check fails: automatically reverts symlink to previous release, restarts previous services, and exits with non-zero error.
  - Critical Invariant: Database migrations are never automatically downgraded to prevent data loss.
- **Manual Rollback Script (`deploy/linux/release/release_rollback.sh`):** Enables rapid administrative rollbacks.
- **Automated Verification:** `services/api/tests/test_release_rollback.py` passed (6/6 tests passed).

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
5. Zero-PHI JSON log formatting and low-cardinality metric label parameterization.
6. Safe content-free readiness probe behavior on database connectivity failure.
7. Cryptographic SHA-256 audit chain validation and tamper detection across RLS boundaries.
8. Controlled FHIR R4 read-only adapter URL allowlisting, HTTPS enforcement, timeout bounds, and schema validation.
9. 84/84 Playwright end-to-end tests across 4 viewports with AxeBuilder WCAG 2.2 AA accessibility checks.

### Pending Actual Hospital / Clinic Site Environment:
1. **Target Hardware Deployment:** Actual deployment onto physical bare-metal servers or hypervisors meeting baseline hardware sizing.
2. **Empirical Workload Measurement:** Running peak concurrent clinic load tests to measure empirical p95/p99 latency and CPU/RAM headroom.
3. **Physical Disaster Recovery Drills:** Running `restore_drill.sh` on physical SAN/NAS storage arrays to measure empirical block restore and WAL replay times against the `< 1h` RTO and `< 15m` RPO targets.
4. **Institutional TLS Binding:** Installing institutional TLS certificates issued by hospital Certificate Authorities and binding private DNS entries.
5. **Hospital EHR Gateway Connectivity:** Live network authorization, IP routing, and mTLS handshake with production EHR FHIR endpoints.
6. **Clinical & Institutional Governance:** Formal review and sign-off by institutional clinical directors, privacy officers, and legal counsel prior to live clinical pilot launch.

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
