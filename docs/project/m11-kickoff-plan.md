# NORTHSTAR Milestone 11 — Deployment Hardening, Operational Readiness & Pilot Preparation Kickoff Plan

**Milestone:** M11 (Deployment Hardening, Operational Readiness & Pilot Preparation)
**Base:** Frozen M10 engineering commit `c942495fe6ed245cb318dafb7a55298c70ed7a96`
**Branch:** `feature/m11-deployment-hardening`
**Reference Authoritative Specifications:**
- `01_clinical_intelligence_milestone_plan.pdf` (M11, Weeks 18–20)
- `02_clinical_intelligence_engineering_structure.pdf` (Architecture, Production Security, RLS & Deployment Contracts)
- `03_clinical_intelligence_frontend_visual_blueprint.pdf` (Clinical Workspace & Monitoring Interfaces)

---

## 1. Executive Summary & Purpose

Milestone 11 transitions NORTHSTAR from workstation-bounded feature development (M0–M10) into a hardened, production-ready operational architecture. The core objective is to establish an enterprise-grade Linux on-premises or private cloud deployment topology, automated disaster recovery, zero-PHI production observability, verified immutable audit preservation, and safe, fail-closed integration boundaries.

In accordance with NORTHSTAR governance principles, all initial deployment fixtures, test suites, and staging instances remain **strictly synthetic** (Jurisdiction `ZZ`). Real patient health information (PHI), live EHR write-back, and automated prescribing remain completely prohibited until formal clinical, regulatory, and institutional approvals are obtained.

---

## 2. Target Deployment Model: Linux Single-Site & Private Cloud

### 2.1 Contrast with Developer Windows Workstation
Development and milestone verification (M0–M10) occurred on Windows developer workstations using loopback networking (`127.0.0.1`), local virtual environments, and developer-mode toolchains. M11 establishes the target deployment topology for enterprise Linux hosts:

| Operational Dimension | Developer Workstation (M0–M10) | Production Target (M11) |
|---|---|---|
| **Operating System** | Windows 11 Workstation | Linux (Ubuntu 24.04 LTS / Rocky Linux 9 Enterprise) |
| **Execution Context** | Interactive terminal / user session | Headless dedicated system accounts (`northstar-api`, `northstar-web`) with `nologin` shell |
| **Process Supervision** | Foreground shell / ad-hoc tasks | `systemd` hardened services with auto-restart, sandbox directives, and cgroup limits |
| **Network Boundary** | Unrestricted loopback ports | Reverse proxy (NGINX / Caddy) terminating TLS 1.3, HSTS, strict CORS, isolated network namespaces |
| **Storage & File System** | NTFS single disk | NVMe with LUKS encryption at rest, POSIX least-privilege permissions (`0700` / `0600`) |
| **Database Engine** | Ephemeral SQLite / local dev PostgreSQL | Hardened PostgreSQL 16 with restricted roles, RLS enforcement, and continuous WAL archiving |

### 2.2 Security Sandboxing in Systemd Units
Target Linux service definitions mandate systemd security hardening directives:
- `NoNewPrivileges=yes`
- `ProtectSystem=strict`
- `ProtectHome=yes`
- `PrivateTmp=yes`
- `ProtectKernelTunables=yes`
- `ProtectControlGroups=yes`
- `RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX`
- `CapabilityBoundingSet=` (empty or minimal capability set)

---

## 3. Target Hardware Sizing Assumptions & Inference Benchmark Procedure

### 3.1 Proposed Hardware Sizing Assumptions (Design Baseline, Not Measured Guarantees)

> [!NOTE]
> The hardware tiers and latency figures below represent proposed architectural sizing assumptions and design targets for planning purposes, **not measured benchmark guarantees on customer-target hardware**. Performance benchmarks must be measured empirically on the customer's actual hardware using the M11 benchmark procedure before making operational commitments.

| Component | Minimum Sizing (On-Premises / Private Cloud VM) | Recommended Sizing (Dedicated Clinical Pilot) |
|---|---|---|
| **CPU** | 8 Physical Cores (x86_64, AVX2 support) | 16 Physical Cores (AMD EPYC or Intel Xeon scalable) |
| **RAM** | 32 GB ECC DDR4/DDR5 | 64 GB ECC DDR5 |
| **Storage (OS/App)** | 100 GB NVMe SSD | 250 GB Enterprise NVMe (RAID-1) |
| **Storage (Database/WAL)**| 250 GB NVMe SSD | 500 GB Enterprise NVMe (Dedicated volume, RAID-10) |
| **Inference Accelerator** | CPU-only (quantized models) | NVIDIA L4 (24GB VRAM) or RTX 4090 / A10G (16GB+ VRAM) |

### 3.2 Proposed Inference Latency Budgets & Target Parameters

| Model Tier & Task | Hardware Context | Target Latency (p50) | Target Latency (p95) | Gateway Timeout Budget | Verifier Status |
|---|---|---|---|---|---|
| **Llama 3.2 1B** (Draft synthesis) | CPU-only (8 cores AVX2) | ~8,500 ms (assumed) | ~14,000 ms (assumed) | 60,000 ms | Synchronous |
| **Llama 3.2 1B** (Draft synthesis) | NVIDIA GPU (CUDA) | ~800 ms (assumed) | ~1,800 ms (assumed) | 30,000 ms | Synchronous |
| **Llama 3.1 8B** (Extended synthesis) | NVIDIA GPU (16GB+ VRAM)| ~1,800 ms (assumed) | ~3,500 ms (assumed) | 45,000 ms | Synchronous |

*Note: In the event of inference timeout or service failure, the application fails closed with `decision: "abstain"`, reason code `service_timeout`, and logs a structured operational event. Client threads are never blocked indefinitely.*

### 3.3 Repeatable Hardware Benchmark Procedure
Milestone 11 provides a standardized benchmark procedure (`services/api/scripts/run_m11_hardware_benchmark.py`) that executes on the host environment and records:
1. CPU model, physical and logical core inventory, and instruction set extensions (AVX2/AVX-512).
2. Physical and available system memory (RAM).
3. Storage volume type, total capacity, and available space for database/WAL.
4. GPU accelerator presence, model, driver version, CUDA compute capability, and VRAM capacity.
5. Model loading time and memory footprint for local Ollama models.
6. Empirical latency distribution (p50, p90, p95, p99) across fixed synthetic, non-clinical test requests.
7. Peak and steady-state resource utilization (CPU %, RAM MB, GPU VRAM MB).
8. Gateway API response durations, error rates, and timeout counts under synthetic load.

---

## 4. Production PostgreSQL Backup & Disaster Recovery Strategy

### 4.1 Configurable Site Acceptance Targets (RTO / RPO)
- **Target RTO (Recovery Time Objective):** `< 1 hour` (Configurable site acceptance target; actual recovery time is established only via empirical restore drills on host infrastructure).
- **Target RPO (Recovery Point Objective):** `< 15 minutes` (Configurable site acceptance target; continuous WAL archiving targets minimal data loss, validated through drill recovery points).

### 4.2 Backup Architecture: Reference Physical PITR Design
1. **Physical Base Backups with pgBackRest:**
   - PostgreSQL 16 with **pgBackRest physical base backups and continuous WAL archiving** serves as the primary reference point-in-time recovery (PITR) architecture.
   - Dedicated physical backup repository with stanza initialization, full and differential/incremental backup scheduling, and repository verification (`pgbackrest check`).
   - Repository encryption using AES-256 with an externally managed passphrase (external to Git and database host).
   - Clear architectural distinction between:
     - **Local Protected Repository:** Dedicated local volume with restricted ownership (`postgres:postgres`, permissions `0700`).
     - **Off-Host / Immutable (WORM) Storage:** S3-compatible air-gapped private bucket with Object Lock for off-site disaster recovery.
2. **Continuous WAL (Write-Ahead Log) Archiving:**
   - PostgreSQL `archive_mode = on` with `archive_command = 'pgbackrest --stanza=northstar archive-push %p'`.
   - Continuous physical WAL archiving enables recovery to any consistent synthetic recovery target point.
3. **Logical Exports (`pg_dump`) Distinguished from Physical Backups:**
   - Logical `pg_dump` exports are provided separately for portable data export, migration, and development fixtures.
   - **Crucial Safety Rule:** A logical `pg_dump` must **never** be presented or relied upon as a physical base backup for WAL replay or point-in-time recovery.
4. **Automated Restoration Drills:**
   - Repeatable synthetic recovery drill against an isolated target PostgreSQL instance (`deploy/linux/backup/restore_drill.sh`).
   - Automatic post-restore verification of database connectivity, Alembic schema revision, synthetic records, foreign key integrity, restricted-role RLS isolation, and audit hash-chain continuity.
   - Actual elapsed recovery time is recorded from the drill. Destructive restoration against live databases is strictly forbidden.

---

## 5. Production Monitoring & Observability (Zero PHI Leakage Standard)

### 5.1 Observability Principles: Data Minimization
Under Document 02 specifications, production logs, performance metrics, and distributed traces must maintain a strict **Zero-PHI Standard** through **data minimization at source**:
- Primary safety control: Sensitive data (patient identifiers, names, MRNs, clinical values, prompts, retrieved clinical passages, authorization tokens, raw headers, query strings) are **prevented from entering logs entirely**.
- **Important Distinction:** Regex masking filters are not an acceptable substitute for preventing sensitive data from entering logs. The application logger only serializes an explicit allowlist of non-sensitive technical metadata.

### 5.2 Metrics Architecture (Prometheus / OpenTelemetry)
- **Allowed Metrics (Low-Cardinality Technical Telemetry):**
  - HTTP request volume, status code distribution (2xx, 4xx, 5xx), and duration histograms labeled only by route template.
  - PostgreSQL connection pool saturation, query latency, active transactions, and deadlocks.
  - AI Gateway inference elapsed milliseconds, cache hit ratios, and verifier outcome rates (passed vs. rejected).
  - Background worker queue depth, task execution time, and retry counts.
- **Prohibited Metrics:**
  - Any patient identifier, MRN, clinician name, free-text query, clinical parameter value, prompt text, or citation snippet.
- **Access Control:** Scraping is restricted to loopback (`127.0.0.1`) or the dedicated internal monitoring network; the metrics endpoint is never exposed publicly.

### 5.3 Structured Logging Pipeline
- All application components log structured JSON to `stdout` captured by `systemd-journald`.
- **Allowed Log Fields (Minimal Allowlist):**
  - `timestamp`, `level`, `service`, `version`
  - `request_id`, `correlation_id`
  - `route_template` (e.g., `/api/v1/encounters/{id}`, NOT the raw URL or query parameters)
  - `http_method`, `status_code_class` (2xx, 4xx, 5xx)
  - `duration_ms`
  - `error_code` (predefined safe enum, never arbitrary exception strings or stack traces containing clinical payloads)

---

## 6. Immutable Audit Log Integrity & Cross-Deployment Verification

### 6.1 Cryptographic Hash Chaining: Tamper-Evident Ledger
The `audit_events` ledger maintains a cryptographic SHA-256 hash chain:
$$\text{hash}_n = \text{SHA256}(\text{hash}_{n-1} \,\|\, \text{timestamp} \,\|\, \text{tenant\_id} \,\|\, \text{actor\_id} \,\|\, \text{action} \,\|\, \text{payload\_sha256})$$

> [!IMPORTANT]
> The audit ledger is **tamper-evident**, not absolute tamper-proof against offline raw storage corruption. Any modification, omission, reordering, or truncation of historic audit events mathematically breaks the SHA-256 hash chain and is immediately flagged by the verification tool.

### 6.2 Deployment-Cycle Preservation
- Existing append-only PostgreSQL triggers and RLS policies are preserved without modification. Historic audit rows and table structure are never altered or dropped.
- Database triggers strictly enforce immutability:
  - `REVOKE UPDATE, DELETE ON audit_events FROM PUBLIC;`
  - Existing PostgreSQL trigger raising an exception on any attempted `UPDATE` or `DELETE`.
- An independent audit verification CLI tool (`services/api/scripts/verify_audit_chain.py`) executes across tenant scopes without requiring superuser `BYPASSRLS` privileges, validating the unbroken hash sequence from the genesis block to HEAD.

---

## 7. Graceful Upgrade & Rollback Strategy

### 7.1 Zero-Downtime Database Migrations (Expand/Contract Model)
1. **Expand Phase:**
   - New columns must be added as `NULLABLE` or with default values.
   - Never rename or drop existing active columns or tables in use by the running release.
2. **Migrate Phase:**
   - Deploy new application binaries that write to both old and new columns if necessary, reading from the new schema.
3. **Contract Phase (Subsequent Release):**
   - After verification of stable operations, deploy migration dropping deprecated columns.

### 7.2 Rule Pack and Model Version Pinning
- Candidate rule packs remain immutable in registry tables.
- Rollback of clinical rule logic requires only updating the active tenant rule-pack pointer to the previous verified pack SHA.
- AI Gateway model versions are explicitly pinned in configuration (`llama3.2:1b`, `llama3.1:8b`); untagged `:latest` references are rejected at startup.

---

## 8. Safe Integration Boundaries & External Governance Gates

### 8.1 Safe Integration Contracts (FHIR R4 Read-First)
- **Ingestion Mode:** Read-only pull from upstream clinical sources using SMART-on-FHIR / FHIR R4 REST APIs.
- **Fail-Closed Parser:** Malformed JSON, missing mandatory fields (e.g. observation code or value), or unlisted units trigger immediate rejection and quarantine in the integration queue; malformed records are never passed to the clinical kernel.
- **No Automated Write-Back:** The platform acts strictly as an extractive, deterministic draft assistant. Automated order entry, medication modification, or EHR write-back is physically impossible at the code level without dual-clinician authenticated sign-off.

### 8.2 External Release Gates (Mandatory Prerequisites for Live Clinical Use)
Before any transition to pilot with real patient data or active clinical environments, the following gates remain legally and procedurally mandatory:

1. **Clinical Adjudication Sign-Off:** Qualified clinician review and signature on intended-use expected outputs and clinical accuracy thresholds.
2. **Independent Penetration Testing:** Third-party security assessment and full remediation of any high/critical vulnerabilities.
3. **Source Rights & IP Clearance:** Formal copyright and licensing permissions for all clinical guideline texts and protocols.
4. **Regulatory & Intended-Use Classification:** Formal regulatory opinion regarding SaMD (Software as a Medical Device) / CDS classification under local healthcare authorities.
5. **Institutional Review Board (IRB) / Ethics & Pilot Approval:** Institutional governance sign-off for single-site pilot deployment.

---

## 9. Implementation Workstream Checklist for Milestone 11

- [ ] **Workstream 1: Production Linux Packaging & Systemd Units**
  - Package FastAPI backend and Next.js frontend for Linux daemon deployment.
  - Implement systemd unit files with least-privilege security sandboxing.
- [ ] **Workstream 2: Database Backup & DR Automation**
  - Implement automated PostgreSQL backup and WAL archiving scripts.
  - Implement automated restoration test drill script and document RTO/RPO verification.
- [ ] **Workstream 3: Zero-PHI Observability & Audit Verification**
  - Configure Prometheus metric exporters and structured JSON logging.
  - Implement automated audit hash-chain continuity verifier tool.
- [ ] **Workstream 4: Deployment Documentation & Runbooks**
  - Author complete Linux Installation Runbook, Disaster Recovery Manual, and Security Hardening Guide.
  - Maintain all synthetic boundaries until external gates are cleared.
