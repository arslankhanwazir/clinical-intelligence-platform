# NORTHSTAR Backup, Point-in-Time Recovery & Disaster Recovery Runbook

**Milestone:** M11 — Deployment Hardening, Recovery, Monitoring, FHIR R4 Integration and Operational Readiness  
**Target Database:** PostgreSQL 16 on Ubuntu 24.04 LTS / Debian 12  
**Primary Backup Engine:** pgBackRest (Physical Backup + Continuous WAL Archiving)  
**Secondary Data Portability:** pg_dump logical exports (Demonstration/Portability Only)

---

## 1. Recovery Objectives & SLA Governance

The following recovery targets represent baseline operational objectives. In clinical deployments, compliance with these targets must be empirically demonstrated and audited through periodic restore drills:

- **Recovery Point Objective (RPO):** `< 15 minutes` (achieved via continuous PostgreSQL WAL archiving).
- **Recovery Time Objective (RTO):** `< 1 hour` (achieved via physical pgBackRest block restore + WAL replay).
- **Audit Ledger Integrity:** Zero tolerance for cryptographic hash-chain discontinuity across restores.
- **Evidence Preservation:** 100% SHA-256 match between restored database metadata and `/var/lib/northstar/evidence` document files.

> [!IMPORTANT]
> **Physical vs. Logical Backups:**  
> Logical exports (`pg_dump`) cannot be used for Point-in-Time Recovery (PITR) or incremental WAL replay. All disaster recovery, replication, and failover operations must be executed against pgBackRest physical backups.

---

## 2. Backup Architecture & Automated Schedules

### A. Automation Schedules via Systemd Timers
NORTHSTAR installs dedicated systemd timers in `deploy/linux/systemd/`:

| Unit | Schedule | Purpose |
| :--- | :--- | :--- |
| `northstar-backup-full.timer` | Sunday at 01:00 UTC | Full physical cluster backup with AES-256 encryption |
| `northstar-backup-diff.timer` | Mon–Sat at 01:00 UTC | Differential physical backup of modified blocks |
| `northstar-backup-verify.timer` | Daily at 04:00 UTC | Automated stanza checksum verification (`pgbackrest verify`) |
| Continuous Archiving | Real-time on WAL fill/timeout | Continuous WAL segment archiving to backup storage |

All backup services run under user `postgres` with `RuntimeDirectory=northstar-backup` managing `/run/northstar-backup` runtime locks. The physical backup repository is hosted at `/var/lib/northstar/backup/pgbackrest` (chown `postgres:postgres`, mode 0700). Backup execution writes structured status output to `/var/lib/northstar/backup/last_backup_status.json` with permissions 0644 for observability consumption.

### B. Manual Backup Creation
To trigger an immediate physical backup (e.g. prior to an application upgrade):
```bash
sudo deploy/linux/backup/backup_create.sh full
# or for differential:
sudo deploy/linux/backup/backup_create.sh diff
```
The script uses file locking (`/run/northstar-backup/backup.lock`) to prevent concurrent backup runs.

---

## 3. Disaster Recovery & Automated Restore Drills

Disaster recovery readiness is not theoretical: it is validated using the automated restore drill runner (`deploy/linux/backup/restore_drill.sh`).

### A. Executing a Restore Drill
The drill restores into an isolated target cluster or temporary PostgreSQL instance, mounts the backup files, and applies WAL logs up to the specified target timestamp.

**Safety Invariants Enforced by Script:**
- Port 5432 is strictly prohibited (must use non-standard port, default 5433).
- Production data directories (`/var/lib/postgresql/16/main`, `/var/lib/postgresql/data`) are strictly rejected.
- Target directory path must contain `drill`, `test`, or `staging`.

```bash
sudo deploy/linux/backup/restore_drill.sh \
  --stanza=northstar \
  --target-dir=/var/lib/postgresql/drill_data \
  --port=5433 \
  --recovery-target-time="2026-11-30 01:00:00 UTC" \
  --evidence-dir=/var/lib/northstar/evidence
```

### B. Automated Post-Restore Integrity Verification
Once the database is restored and isolated instance started via `pg_ctl`, the automated Python restore verifier (`services/api/app/core/restore_verifier.py`) inspects the restored database across six critical integrity dimensions:

```bash
cd /opt/northstar/current/services/api
python -m app.core.restore_verifier \
  --db-url "postgresql+psycopg://northstar_app:password@localhost:5433/northstar_production" \
  --evidence-dir "/var/lib/northstar/evidence"
```

The verifier executes and records:
1. **Connectivity Check:** Validates network handshake and read permissions. Error messages sanitize passwords and credentials.
2. **Schema & Migration Head:** Confirms current Alembic revision matches release expectation.
3. **Foreign Key Integrity:** Executes genuine foreign key constraint validation checking for orphaned child rows across all tables.
4. **Tenant Isolation:** Verifies tenant schema boundaries and confirms that query role does not possess `SUPERUSER` or `BYPASSRLS` privileges.
5. **Audit Hash-Chain Continuity:** Iterates all tenant audit events in sequence, recalculating SHA-256 hashes from the genesis record to the latest event to verify zero tampering or missed writes.
6. **Evidence Manifest Verification:** Checks stored document SHA-256 hashes against on-disk files and `manifest.json`. Skipped checks are truthfully reported as `skipped` rather than `passed`.

---

## 4. Logical Portability Exports

For data mobility, archival compliance, and tenant migration, logical exports are supported via:
```bash
sudo deploy/linux/backup/logical_export.sh --tenant tenant_demo_01
```

> [!WARNING]
> Logical exports strip low-level transaction metadata. They cannot be used to restore cluster state or recover from operational corruption. Do not rely on `pg_dump` for primary disaster recovery.
