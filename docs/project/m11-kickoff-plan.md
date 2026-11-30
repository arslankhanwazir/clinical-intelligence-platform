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

## 3. Target Hardware Specifications & Inference Latency Profiles

### 3.1 Hardware Sizing Recommendations

| Component | Minimum Sizing (On-Premises / Private Cloud VM) | Recommended Sizing (Dedicated Clinical Pilot) |
|---|---|---|
| **CPU** | 8 Physical Cores (x86_64, AVX2 support) | 16 Physical Cores (AMD EPYC or Intel Xeon scalable) |
| **RAM** | 32 GB ECC DDR4/DDR5 | 64 GB ECC DDR5 |
| **Storage (OS/App)** | 100 GB NVMe SSD | 250 GB Enterprise NVMe (RAID-1) |
| **Storage (Database/WAL)**| 250 GB NVMe SSD | 500 GB Enterprise NVMe (Dedicated volume, RAID-10) |
| **Inference Accelerator** | CPU-only (quantized models) | NVIDIA L4 (24GB VRAM) or RTX 4090 / A10G (16GB+ VRAM) |

### 3.2 Expected Inference Latency Budgets (Local Ollama Gateway)

The AI Gateway implements strict client timeout budgets and fail-closed non-blocking behavior:

| Model Tier & Task | Hardware Context | Expected Latency (p50) | Expected Latency (p95) | Gateway Timeout Budget | Verifier Status |
|---|---|---|---|---|---|
| **Llama 3.2 1B** (Draft synthesis) | CPU-only (8 cores AVX2) | 8,500 ms | 14,000 ms | 60,000 ms | Synchronous |
| **Llama 3.2 1B** (Draft synthesis) | NVIDIA GPU (CUDA) | 800 ms | 1,800 ms | 30,000 ms | Synchronous |
| **Llama 3.1 8B** (Extended synthesis) | NVIDIA GPU (16GB+ VRAM)| 1,800 ms | 3,500 ms | 45,000 ms | Synchronous |

*Note: In the event of inference timeout or service failure, the application fails closed with `decision: "abstain"`, reason code `service_timeout`, and logs a structured operational event. Client threads are never blocked indefinitely.*

---

## 4. Production PostgreSQL Backup & Disaster Recovery Strategy

### 4.1 RTO and RPO Objectives
- **RTO (Recovery Time Objective):** `< 1 hour` (Time to restore full operational service from backup).
- **RPO (Recovery Point Objective):** `< 15 minutes` (Maximum acceptable data loss window during catastrophic hardware failure, with continuous WAL archiving targeting `< 1 minute`).

### 4.2 Backup Architecture
1. **Full Physical Baseline Backups:**
   - Daily scheduled automated baseline snapshot using `pgBackRest` or `pg_dump` with consistency locks.
   - Encrypted at rest using AES-256 and replicated to an off-host immutable object store (e.g., S3-compatible air-gapped private bucket with Object Lock / WORM).
2. **Continuous WAL (Write-Ahead Log) Archiving:**
   - PostgreSQL `archive_mode = on` with `archive_command` streaming compressed WAL segments to backup repository every 60 seconds or per segment completion.
   - Enables Point-In-Time Recovery (PITR) to any second within the retention window.
3. **Automated Restoration Drills:**
   - Weekly automated dry-run restoration drill into an isolated, ephemeral staging container.
   - Automatic execution of database consistency checks (`pg_isready`, foreign key integrity, audit hash chain validation) following restore.

---

## 5. Production Monitoring & Observability (Zero PHI Leakage Standard)

### 5.1 Observability Principles
Under Document 02 specifications, production logs, performance metrics, and distributed traces must maintain a strict **Zero-PHI Standard**.

### 5.2 Metrics Architecture (Prometheus / OpenTelemetry)
- **Allowed Metrics:**
  - HTTP request volume, status code distribution (2xx, 4xx, 5xx), and duration histograms.
  - PostgreSQL connection pool saturation, query latency, active transactions, and deadlocks.
  - AI Gateway inference elapsed milliseconds, cache hit ratios, and verifier outcome rates (passed vs. rejected).
  - Background worker queue depth, task execution time, and retry counts.
- **Prohibited Metrics:**
  - Any patient identifier, MRN, clinician name, free-text query, or clinical parameter value.

### 5.3 Structured Logging & PHI Scrubbing Pipeline
- All application components log structured JSON to `stdout` captured by `systemd-journald` or Fluent Bit.
- **Automated Scrubbing:**
  - Request and response body logging is **disabled by default** on all clinical, patient, and encounter routes.
  - If diagnostic logging is elevated to DEBUG in pre-production, an automated regex-based masking filter redacts MRNs, names, phone numbers, and dates of birth before serializing to log output.
  - Authentication tokens, passwords, and API keys are permanently masked (`Bearer [REDACTED]`).

---

## 6. Immutable Audit Log Integrity & Cross-Deployment Verification

### 6.1 Cryptographic Hash Chaining
The `audit_events` ledger maintains a cryptographic SHA-256 hash chain:
$$\text{hash}_n = \text{SHA256}(\text{hash}_{n-1} \,\|\, \text{timestamp} \,\|\, \text{tenant\_id} \,\|\, \text{actor\_id} \,\|\, \text{action} \,\|\, \text{payload\_sha256})$$

### 6.2 Deployment-Cycle Preservation
- Schema migrations (`alembic`) must never alter or recreate the `audit_events` table structure or modify historic rows.
- Database triggers strictly enforce immutability:
  - `REVOKE UPDATE, DELETE ON audit_events FROM PUBLIC;`
  - Explicit PostgreSQL trigger raising an exception on any attempted `UPDATE` or `DELETE`.
- An independent audit verification daemon executes at startup and on recurring schedules to verify that the entire chain from the genesis block to HEAD remains mathematically unbroken.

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
