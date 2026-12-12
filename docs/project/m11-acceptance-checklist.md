# M11 Acceptance Checklist — Deployment Hardening, Recovery, Monitoring & Operational Readiness

**Plan:** PDF 01, M11 (weeks 18–20), especially pages 6 and 9.  
**Engineering structure:** PDF 02, especially pages 8–10.  
**Frontend visual baseline:** PDF 03, especially pages 7–11.  
**Working branch:** `feature/m11-deployment-hardening`.  
**Frozen M10 base:** `c942495fe6ed245cb318dafb7a55298c70ed7a96`.  
**M11 kickoff commit:** `50cbb59a32700bf41e5a22ffd60cb6eaf866fda5`.  

---

## 1. Engineering Implementation & Artifacts

- [x] **Workstream 0 — Kickoff Assumptions Corrected:**
  - Labeled hardware sizing tables as baseline engineering design models rather than empirical customer measurements.
  - Defined repeatable hardware benchmark procedure to measure p95/p99 latency, CPU, memory, and IOPS under peak concurrent chart opens.
  - Documented RTO (`< 1h`) and RPO (`< 15m`) as configurable site acceptance targets proven only via restore drills.
  - Documented PostgreSQL 16 with pgBackRest physical backups and continuous WAL archiving as reference PITR.
  - Distinctly segregated physical backups from logical `pg_dump` data portability exports.
  - Characterized audit ledger as tamper-evident rather than tamper-proof.
  - Defined Zero-PHI logging via source data minimization rather than fragile regex masking.

- [x] **Workstream 1 — Linux Single-Site Deployment Package (`deploy/linux/`):**
  - Created hardened systemd service unit `deploy/linux/systemd/northstar-api.service` (`User=northstar-api`, `ProtectSystem=strict`, `NoNewPrivileges=yes`, `CapabilityBoundingSet=`, loopback bind `127.0.0.1:8000`).
  - Created hardened systemd service unit `deploy/linux/systemd/northstar-web.service` (`User=northstar-web`, `ProtectSystem=strict`, loopback bind `127.0.0.1:3000`).
  - Configured standalone Next.js server (`output: "standalone"` in `web/next.config.ts`), generating `.next/standalone/server.js`.
  - Created hardened NGINX configuration `deploy/linux/nginx/northstar.conf` with TLS 1.2/1.3, HSTS, security headers, request limits, and public network block on `/metrics`.
  - Created production environment templates `deploy/linux/config/.env.api.example` and `deploy/linux/config/.env.web.example` with zero hardcoded secrets.
  - Created host environment provisioning script `deploy/linux/scripts/setup_linux_env.sh` and verification runner `deploy/linux/scripts/validate_deployment.sh`.

- [x] **Workstream 2 — Production Backup & Disaster Recovery Tooling:**
  - Created pgBackRest configuration `deploy/linux/backup/pgbackrest.conf` supporting AES-256 encrypted physical backups, retention, and continuous WAL archiving.
  - Created physical backup automation script `deploy/linux/backup/backup_create.sh` with `flock` mutual exclusion locking.
  - Created backup integrity verification script `deploy/linux/backup/backup_verify.sh`.
  - Created disaster recovery drill script `deploy/linux/backup/restore_drill.sh`.
  - Created secondary data portability export script `deploy/linux/backup/logical_export.sh` with prominent warning that logical exports cannot be used for PITR.
  - Created systemd timers & services for full backups, differential backups, and daily verification.
  - Created automated post-restore verification runner `services/api/app/core/restore_verifier.py` inspecting DB connectivity, schema head, foreign keys, tenant boundaries, audit hash chains, and evidence document digests.

- [x] **Workstream 3 — Zero-PHI Observability & Audit Verification:**
  - Created Zero-PHI logging formatter `services/api/app/core/logging.py` (`ZeroPHIJsonFormatter`) with strict technical key allowlist; suppresses patient names, DOBs, notes, tokens, prompts, and raw queries.
  - Created Prometheus metric collector `services/api/app/core/metrics.py` enforcing low-cardinality route templates (e.g. `/api/v1/patients/{id}`); zero patient values in metric labels.
  - Created loopback/internal-header restricted `/metrics` endpoint `services/api/app/api/routes/metrics.py`.
  - Hardened health endpoints in `services/api/app/api/routes/health.py`: `/health/live` (200 OK) and content-free `/health/ready` (503 without leaking connection strings on DB failure).
  - Created cryptographic SHA-256 audit ledger verifier `services/api/app/audit/verifier.py` and CLI `services/api/scripts/verify_audit_chain.py` respecting RLS and tenant boundaries without superuser privilege bypass.

- [x] **Workstream 4 — Controlled FHIR R4 Read-Only Adapter:**
  - Created read-only FHIR ingestion adapter `services/api/app/integrations/fhir/adapter.py` supporting `Patient`, `Encounter`, `Observation`, `Medication`, `AllergyIntolerance`, `Condition`, `DocumentReference`, and `DiagnosticReport`.
  - Enforced strict base URL allowlisting and HTTPS protocol enforcement for remote endpoints.
  - Enforced strict 15-second request timeouts and 2 MB maximum response sizes.
  - Enforced cryptographic provenance tagging (source system, timestamp, payload SHA-256).
  - Guaranteed Zero EHR write-back (all mutation methods rejected).
  - Recorded Zero-PHI metrics for adapter operations.

- [x] **Workstream 5 — Production Release & Safe Rollback Tooling:**
  - Created `deploy/linux/release/release_deploy.sh` and Python runner `services/api/app/core/release_manager.py`.
  - Enforced pre-migration backup gate: migrations (`alembic upgrade head`) are blocked unless a recent valid backup exists.
  - Enforced atomic symbolic link switching (`/opt/northstar/current -> /opt/northstar/releases/<version>`).
  - Implemented automated rollback to previous release symlink upon failed post-deployment health check (`/health/ready`).
  - Created `deploy/linux/release/release_rollback.sh` for administrative rollback.
  - Explicitly documented that database migrations are not automatically reverted to prevent data corruption.

- [x] **Workstream 6 — Aligned Operational Frontend Interfaces:**
  - Confirmed `web/src/components/administration-workspace.tsx`, `integrations-center.tsx`, and `audit-explorer.tsx` display honest status indicators, non-operational specifications, and synthetic data disclaimers.
  - Retained strict PDF 03 high-contrast light canvas design system with zero visual redesign.
  - Frontend typecheck (`npm run typecheck`), lint (`npm run lint`), and production standalone build (`npm run build`) pass cleanly.

- [x] **Workstream 7 — Configured M11 Linux CI Workflow:**
  - Created `.github/workflows/m11-linux-validation.yml` targeting Ubuntu 24.04 (`ubuntu-24.04`).
  - Added bash syntax validation for all deployment shell scripts (`bash -n`).
  - Added systemd unit syntax verification (`systemd-analyze verify`).
  - Added NGINX reverse-proxy syntax verification (`nginx -t`).
  - Added PostgreSQL 16 service container with Alembic migrations, restricted-role RLS tests, and audit CLI verification.
  - Added full M11 backend Python test suite execution.
  - Added Next.js standalone package compilation and `.next/standalone/server.js` validation.

- [x] **Workstream 8 — Operations Documentation & Runbooks:**
  - Authored `docs/operations/linux-installation-runbook.md`.
  - Authored `docs/operations/backup-and-disaster-recovery.md`.
  - Authored `docs/operations/monitoring-and-alerting.md`.
  - Authored `docs/operations/upgrade-and-rollback.md`.
  - Authored `docs/operations/fhir-r4-integration.md`.
  - Authored `docs/security/deployment-hardening.md`.
  - Authored `docs/architecture/m11-deployment-topology.md`.
  - Authored `docs/project/m11-engineering-validation-report.md`.

---

## 2. Automated Test Verification Evidence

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

---

## 3. Site-Specific & External Acceptance Gates (Pending Live Hospital Environment)

The following items are site-specific operational gates that require deployment onto actual institutional hospital hardware and infrastructure; they cannot and must not be represented as completed within a developer environment:

- [ ] **Physical Server Provisioning:** Installation on target physical bare-metal or private VM host meeting the benchmarked sizing baseline.
- [ ] **Empirical Workload Sizing:** Execution of the hardware benchmark under live clinic concurrent user loads.
- [ ] **Physical Restore Drill on Live Storage:** Execution of `restore_drill.sh` against target SAN/NAS/NVMe storage infrastructure to empirically record actual RTO/RPO metrics.
- [ ] **Independent Evidence File-Store Backup/Restore:** Configure the institution's encrypted/versioned/off-host backup for `/var/lib/northstar/evidence`, restore a matching snapshot to a separate path, and verify every database-linked PDF digest. pgBackRest database/WAL backups do not include these files.
- [ ] **Hospital Perimeter TLS & DNS:** Binding of institutional wildcard/SAN TLS certificates and private DNS resolution to NGINX.
- [ ] **Live EHR FHIR Gateway Handshake:** Network authorization, mTLS configuration, and allowlisting with hospital FHIR endpoint.
- [ ] **Clinical & Governance Board Sign-Off:** Clinical director and compliance officer sign-off on local backup retention, audit schedules, and break-glass procedures.

---

## 4. Milestone Boundary Invariant

All fixtures, configurations, and test data remain synthetic (`SYNTH-*`, Jurisdiction `ZZ`). No live patient records (PHI), customer secrets, unvetted clinical rules, autonomous prescribing, or live EHR write-backs have been introduced in M11.

**Engineering Status:** Complete and verified by automated test suites. Site-specific operational gates remain pending live institutional deployment.


## Post-merge evidence reconciliation — 12 December 2026

The implementation checklist above records the M11 workstream build-out and keeps its historical branch identifiers. The current merged evidence is:

- **Encrypted physical restore:** PR #77's M11 CI performs an encrypted pgBackRest full backup and an actual restore into a separate PostgreSQL 16 data directory on a disposable GitHub runner. The verifier confirms 47 foreign-key constraints, two tenants, two valid tenant audit chains, zero cross-tenant rows and matching evidence digests. This is disposable CI evidence, not a target-customer restore or measured site RTO/RPO.
- **M11 workflow:** passed on the 12 December `494db2d` main snapshot; [run 48963306292](https://github.com/arslankhanwazir/clinical-intelligence-platform/actions/runs/48963306292). Re-run it on the final acquisition release commit.
- **Target-PC benchmark:** one owner-run v2 report exists at `artifacts/m11-hardware-benchmark-v2-target-pc-2026-12-12.json`: 20/20 synthetic requests at concurrency 2, p50 6.17 s, p95 7.01 s, 0.33 requests/s, mean CPU 92.1%, minimum available RAM 511 MB. Repeat same-configuration runs and capacity assessment remain open.
- **Still open:** target-host restore/RTO/RPO, live identity-provider verification, real customer FHIR/HIS integration, independent security testing and clinical/regulatory acceptance. No M11 code package or CI run authorises use with patient data.
