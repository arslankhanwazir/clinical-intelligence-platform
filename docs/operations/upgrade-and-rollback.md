# NORTHSTAR Release Upgrade & Safe Rollback Runbook

**Milestone:** M11 — Deployment Hardening, Recovery, Monitoring, FHIR R4 Integration and Operational Readiness  
**Deployment Model:** Atomic symbolic link switching (`/opt/northstar/current`)  
**Database Migration Engine:** Alembic (PostgreSQL 16)  
**Safety Invariant:** Zero automated schema downgrade; database rollback requires deliberate DBA review

---

## 1. Release Lifecycle & Architecture

NORTHSTAR uses immutable versioned directories and atomic filesystem symlink transitions to eliminate downtime during upgrades:

```
/opt/northstar/
├── releases/
│   ├── 1.0.0/             # Previous stable release
│   └── 1.1.0/             # New release candidate
└── current -> releases/1.1.0  # Atomic symlink
```

---

## 2. Upgrade Procedure

All production deployments must be executed through `deploy/linux/release/release_deploy.sh` or the Python release runner (`services/api/app/core/release_manager.py`).

### Step 1: Stage Release Artifacts
Extract the new release package into `/opt/northstar/releases/<new-version>`:
```bash
sudo mkdir -p /opt/northstar/releases/1.1.0
sudo tar -xzf northstar-1.1.0.tar.gz -C /opt/northstar/releases/1.1.0/
```

### Step 2: Execute Deployment
```bash
sudo /opt/northstar/releases/1.1.0/deploy/linux/release/release_deploy.sh 1.1.0
```

The script performs the following ordered pipeline:
1. **Manifest & Checksum Verification:** Verifies SHA-256 digests of release binaries and assets against `manifest.json`. Strictly blocks any path traversal (`..` or absolute paths escaping the release directory).
2. **Pre-Migration Backup Gate:** Verifies that a successful physical backup was completed within the last 24 hours by inspecting `/var/lib/northstar/backup/last_backup_status.json`, running `pgbackrest --stanza=northstar info`, or checking `/var/lib/northstar/backup/pgbackrest`. If no recent backup is detected, **the upgrade aborts immediately before running migrations**. The bypass `--allow-unbacked-test-deployment` is strictly barred in production environments.
3. **Database Schema Migration:** Executes `alembic upgrade head` under the unprivileged `northstar-api` user.
4. **Atomic Symlink Switch:** Points `/opt/northstar/current` to `/opt/northstar/releases/1.1.0` using `ln -sfn` and `mv -Tf`.
5. **Service Restart (Fail-closed):** Restarts `northstar-api` and `northstar-web` systemd services. If restart of either service fails, the symlink is immediately rolled back to the previous release and deployment exits non-zero.
6. **Readiness Probe Validation (Dual API & Web):** Polls both API readiness (`http://127.0.0.1:8000/health/ready`) and Web frontend (`http://127.0.0.1:3000`) for up to 15 attempts. If either component fails to become ready, automated rollback is triggered.

---

## 3. Rollback Automation & Database Schema Safety

### A. Automatic Software Rollback
If the post-deployment health check fails for either the API or the Web frontend within the timeout period, `release_deploy.sh` automatically:
1. Reverts the `/opt/northstar/current` symbolic link back to the previous release directory (`$PREV_TARGET`).
2. Restarts the previous application services via `systemctl restart northstar-api northstar-web`.
3. Issues a critical administrative rollback notice.
4. Exits with non-zero error code.

### B. Database Schema Safety Notice
> [!CRITICAL]
> **Why Database Migrations Are Never Automatically Reverted:**  
> Automatic execution of `alembic downgrade` or table alterations upon deployment failure risks irreversible data loss (e.g. dropping newly populated columns, invalidating audit records, or breaking referential integrity).
> 
> When an automated software rollback occurs:
> - Application code and Next.js static assets are safely reverted to the prior release.
> - Database schema remains at the migrated revision.
> - If the previous software version is incompatible with the new schema, the DBA must either:
>   1. Perform a point-in-time restore from the verified pre-migration backup using `deploy/linux/backup/restore_drill.sh`.
>   2. Manually apply a non-destructive downward migration script after clinical review.

---

## 4. Manual Emergency Rollback

If an operational defect is discovered after a successful health check, an administrator can manually roll back to any prior release:

```bash
sudo /opt/northstar/current/deploy/linux/release/release_rollback.sh 1.0.0
```

The rollback script:
- Verifies existence of target version `/opt/northstar/releases/1.0.0`.
- Atomically replaces the `/opt/northstar/current` symlink.
- Restarts `northstar-api` and `northstar-web`.
- Confirms readiness on `/health/ready`.
- Emits reminder regarding database migration status.
