# NORTHSTAR Backup, Point-in-Time Recovery & Disaster Recovery Runbook

**Milestone:** M11 — Deployment Hardening, Recovery, Monitoring, FHIR R4 Integration and Operational Readiness  
**Target Database:** PostgreSQL 16 on Ubuntu 24.04 LTS / Debian 12  
**Primary Backup Engine:** pgBackRest (Physical Backup + Continuous WAL Archiving)  
**Secondary Data Portability:** pg_dump logical exports (Demonstration/Portability Only)

---

## 1. Recovery Objectives & SLA Governance

The following recovery targets represent baseline operational objectives. In clinical deployments, compliance with these targets must be empirically demonstrated and audited through periodic restore drills:

- **Recovery Point Objective (RPO):** `< 15 minutes` (proposed site acceptance target; actual recovery point must be measured from archived WAL during a restore drill).
- **Recovery Time Objective (RTO):** `< 1 hour` (proposed site acceptance target; actual recovery time must be measured during a physical restore drill).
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
| `northstar-backup-full.timer` | Sunday at 02:00 UTC | Full physical cluster backup with AES-256 encryption |
| `northstar-backup-diff.timer` | Mon–Sat at 03:00 UTC | Differential physical backup of modified blocks |
| `northstar-backup-verify.timer` | Hourly at 15 minutes past the hour | Automated stanza/archive health verification |
| Continuous Archiving | Real-time on WAL fill/timeout | Continuous WAL segment archiving to backup storage |

All backup services run under user `postgres` with `RuntimeDirectory=northstar-backup` managing `/run/northstar-backup` runtime locks. The physical backup repository is hosted at `/var/lib/northstar/backup/pgbackrest` (owner `postgres:postgres`, mode 0700). A secret passphrase must be configured in `/etc/northstar/backup.env` before enabling backup timers. Backup execution writes only technical status metadata to `/var/lib/northstar/backup/last_backup_status.json` (owner `postgres:postgres`, mode 0644) for observability consumption.

### B. Manual Backup Creation
To trigger an immediate physical backup (e.g. prior to an application upgrade):
```bash
sudo -u postgres deploy/linux/backup/backup_create.sh full
# or for differential:
sudo -u postgres deploy/linux/backup/backup_create.sh diff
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
# Confirm /etc/northstar/api.env contains the site's DATABASE_URL; keep it root-owned, mode 0640.
# The drill reuses its credential but rewrites only the host/port to the isolated local cluster.
# Obtain every tenant ID from the institution's authorized tenant registry first.
sudo deploy/linux/backup/restore_drill.sh \
  --stanza=northstar \
  --target-dir=/var/lib/postgresql/drill_data \
  --port=5433 \
  --recovery-target-time="2026-11-30 01:00:00 UTC" \
  --evidence-dir=/var/lib/northstar/evidence \
  --tenant-id="$TENANT_ID_1" \
  --tenant-id="$TENANT_ID_2"
```

### B. Automated Post-Restore Integrity Verification
Once the database is restored and isolated instance started via `pg_ctl`, the automated Python restore verifier (`services/api/app/core/restore_verifier.py`) inspects the restored database across six critical integrity dimensions:

```bash
cd /opt/northstar/current/services/api
python -m app.core.restore_verifier \
  --database-url "$NORTHSTAR_RESTORE_DATABASE_URL" \
  --evidence-dir "/var/lib/northstar/evidence" \
  --tenant-id "$TENANT_ID_1" \
  --tenant-id "$TENANT_ID_2"
```

The verifier executes and records:
1. **Connectivity Check:** Validates network handshake and read permissions. Error messages sanitize passwords and credentials.
2. **Schema & Migration Head:** Confirms current Alembic revision matches release expectation.
3. **Foreign Key Integrity:** On PostgreSQL, confirms every foreign-key constraint in the public schema is marked validated; on SQLite, executes `PRAGMA foreign_key_check`.
4. **Tenant Isolation:** Requires a non-superuser, non-`BYPASSRLS` role and explicit tenant IDs. Cross-tenant visibility is tested only when two supplied tenants have audit rows; otherwise the check is marked incomplete.
5. **Audit Hash-Chain Continuity:** Verifies the ordered audit chain separately for each supplied tenant ID using transaction-local tenant context. A restricted role cannot enumerate every tenant, so omitting tenant IDs makes the check incomplete.
6. **Evidence Manifest Verification:** Checks manifest file digests and database evidence-blob SHA-256 metadata against files under the evidence storage root. Unavailable tenant scopes or skipped checks are never reported as passed.

---

## 4. Logical Portability Exports

For data mobility, archival compliance, and tenant migration, logical exports are supported via:
```bash
sudo deploy/linux/backup/logical_export.sh --tenant tenant_demo_01
```

> [!WARNING]
> Logical exports strip low-level transaction metadata. They cannot be used to restore cluster state or recover from operational corruption. Do not rely on `pg_dump` for primary disaster recovery.
