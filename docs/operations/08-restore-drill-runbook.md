# Restore drill runbook (DRAFT, not yet performed)

> **DRAFT.** Engineering template. The drill is not done until the owner runs it on a clean Linux host and records the results below. Do not report a restore as tested until the evidence file exists.

## Purpose
Prove that the database and the evidence files can be restored from backup on a clean host, and measure the real recovery time (RTO) and recovery point (RPO).

## Targets (from the existing operations document)
- RPO target: under 15 minutes (proposed site acceptance target).
- RTO target: under 1 hour (proposed site acceptance target).
These are targets to test against, not results. The measured values are what the drill records.

## Before you start
1. A clean Linux host, not the development PC. Record its OS version and hardware.
2. A current backup set created by `deploy/linux/backup/backup_create.sh`, and a passing `backup_verify.sh` run.
3. The database credentials supplied through the environment, never written in a file or a chat.
4. Read the script's own help: run `deploy/linux/backup/restore_drill.sh --help`. Use only the options it prints.

## Steps
1. Note the start time (UTC) and record the backup set identifier.
2. Run `restore_drill.sh` as its header describes. It restores into an isolated data directory and a temporary PostgreSQL instance, never the live cluster.
3. When the temporary instance accepts connections, note the time.
4. Check tenant data: run the tenant-scoped checks the script reports. Record the counts.
5. Restore the evidence files from the separate off-host copy. Verify each document hash against the recorded value. Record any mismatch.
6. Note the end time. Calculate RTO (start to service usable) and RPO (time of the last restorable transaction against the failure time).

## Automated CI verification

The M11 workflow retains a PostgreSQL 16 verifier integration job. It seeds two synthetic tenants, separate audit chains and a synthetic evidence PDF with a checksum manifest, then runs the comprehensive restore verifier as a restricted, non-superuser application role. It verifies the restored schema, foreign keys, tenant isolation, audit chains and evidence digests.

## Automated physical pgBackRest restore CI (11 December 2026)

PR #77 adds a separate disposable Ubuntu 24.04 job that exercises the same `deploy/linux/backup/restore_drill.sh` used by the operations runbook:

1. Installs PostgreSQL 16 and pgBackRest on an ephemeral GitHub-hosted runner.
2. Configures a local encrypted pgBackRest repository using a CI-only passphrase.
3. Creates a synthetic PostgreSQL database, two tenant audit ledgers and a database-linked synthetic evidence PDF plus checksum manifest.
4. Takes an encrypted full physical backup and archives WAL.
5. Runs the real restore-drill script to restore into a fresh, separate PostgreSQL data directory on port 5433.
6. Starts the restored cluster with an isolated PID file/socket and verifies the restored data through the restricted application role.
7. Uploads the raw restore log and machine-readable CI summary as a GitHub Actions artifact.

**Latest successful PR #77 run (11 December 2026):**

- Physical backup completed successfully; backup data was 31.4 MB with 1,434 files.
- Physical restore completed successfully in 0.582 seconds in the latest run.
- The entire disposable CI drill completed in 19 seconds. This is a hosted-runner measurement only.
- Post-restore verifier returned `status: passed` in 0.121 seconds.
- All 47 foreign-key constraints were validated.
- The connecting application role was neither a superuser nor permitted to bypass RLS.
- Two tenants and both audit chains were verified; one event per tenant was valid.
- Cross-tenant leaked rows: zero.
- Evidence manifest and database blob digest checks passed; two evidence files were verified.

This proves the scripted encrypted backup/physical restore and restored-data integrity path in the disposable CI environment. It **does not** measure performance on the customer's target host, establish the site's actual recovery point, or close the owner-run RTO/RPO drill. The proposed RPO (<15 minutes) and RTO (<1 hour) remain unaccepted test targets until the owner runs the procedure on the intended clean host and records the actual values.

## Evidence to keep
| Field | Value |
|---|---|
| Host OS and hardware | [TO FILL] |
| Backup set identifier | [TO FILL] |
| Start time (UTC) | [TO FILL] |
| Database usable (UTC) | [TO FILL] |
| Measured RTO | [TO FILL] |
| Measured RPO | [TO FILL] |
| Evidence files restored and hash-checked | [TO FILL: count, mismatches] |
| Result | [TO FILL: pass / fail, against the targets above] |
| Operator and reviewer | [TO FILL] |

## Pass rule
Pass only if the measured RTO and RPO are within the targets the owner has accepted, the tenant checks match, and every evidence hash matches. If any value is outside the target, record the fail and open an incident (see document 06).

**Approval:** [TO FILL: owner, date] (not yet performed)
