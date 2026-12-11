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

## Automated CI integrity verification

The M11 GitHub Actions workflow also runs the post-restore integrity verifier against an isolated PostgreSQL 16 test database as the restricted application role. It seeds two synthetic tenants with separate audit ledgers and a separately stored synthetic evidence PDF plus checksum manifest. The verifier must confirm database/schema/foreign-key integrity, restricted-role tenant isolation, both audit hash chains and the evidence file/database blob digests.

This is **automated verifier coverage, not a physical pgBackRest restore**. It does not produce the owner's target-host RTO/RPO or replace the physical restore runbook above. The owner/operations team must still run `restore_drill.sh` against a real isolated restore and record the target-host evidence.
## Latest automated CI integrity verification (11 December 2026)

PR #64 adds a repeatable PostgreSQL 16 verifier fixture with:
- Two synthetic tenants, each with application-written audit history.
- Both tenant audit hash chains checked independently.
- Restricted application role with row-level security enabled.
- A synthetic evidence PDF and checksum manifest stored and verified.
- Zero cross-tenant rows visible to the restricted role.

The M11 CI workflow passed these checks. This proves the verifier and its isolation/integrity checks under the test fixture. It **does not** prove that a physical pgBackRest backup was restored on the target host, that the restored service became usable within the proposed RTO, or that the target host met the proposed RPO. The incomplete sandbox drill recorded in [08a-restore-drill-evidence-2026-12-10.md](08a-restore-drill-evidence-2026-12-10.md) remains an incomplete physical-drill record; it is not upgraded to PASS by CI.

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
