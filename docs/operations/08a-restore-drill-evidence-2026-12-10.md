# Restore drill evidence: sandbox run, 10 December 2026

Status: **INCOMPLETE. The drill did not pass.** The physical restore and the database checks passed. Two integrity checks could not run because the sandbox has no second tenant with audit history and no stored evidence files. The script correctly treats an incomplete result as a failure.

## Environment
- Host: Ubuntu 24.04.5 LTS sandbox (clean Linux). Not the clinic target host.
- PostgreSQL 16 (Ubuntu package); pgBackRest 2.50.
- Stanza: northstar. Full backup: 20261210-150839F, then a second full backup taken for the final run.

## What passed (from the drill output)
- pgBackRest restore into an isolated data directory: completed, 41.7 MB, 1,900 files, about 1.2 s.
- WAL archiving and archive-get during recovery: completed.
- Isolated instance started on port 5433 and recovered to a consistent state.
- Database connection: true. Schema version present (alembic 0015_m12_model_digest): true.
- Foreign-key integrity: true (45 constraints checked, 0 unvalidated).
- Tenant records exist: true (1 tenant supplied).
- Audit hash chain valid for the supplied tenant: true.
- Connecting role is not a superuser and does not bypass row-level security: true.
- Production cluster stayed up during and after the drill (checked by query).

## What did not pass
- Tenant isolation: skipped. Requires two tenants with audit rows.
- Evidence manifest digest: skipped. Requires stored evidence blobs or a manifest.
- Overall status: incomplete, so the script exit code is 1 (correct).

## Script fixes made in this run (branch fix/drill-ubuntu-config)
1. Ubuntu/Debian keep postgresql.conf outside the data directory. The isolated instance now uses /etc/postgresql/<version>/main when the restored directory has none.
2. The isolated instance now forces data_directory to the drill target. The Debian configuration sets the production data directory, which would otherwise let the drill instance try to attach to production.
3. The isolated instance now forces archive_mode=off and archive_command=/bin/false, so the drill can never write WAL into the production backup repository.

## Measured recovery time
Not a valid RTO for a clinic. The restore step took about 1.2 s on this sandbox. The full drill took under a minute, mainly on verification. The clinic target host must be measured separately.

## To complete the drill (owner or engineering)
- Seed two tenants with real audit history (written by the application, not inserted by hand).
- Store at least one evidence blob and its manifest, then rerun with both tenant IDs.
- Record the result on the target host, with RTO and RPO measured there.

**Approval:** [TO FILL: owner, date]. Not a pass.
