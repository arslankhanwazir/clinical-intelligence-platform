#!/usr/bin/env bash
# NORTHSTAR Clinical Intelligence Platform - Synthetic Disaster Recovery Drill Runner
# Executes a non-destructive recovery drill against an isolated staging target database.
# DANGER: Never execute destructive recovery drills against live production databases.

set -euo pipefail

TARGET_DB_URL="${1:-}"
if [[ -z "$TARGET_DB_URL" ]]; then
    echo "Usage: $0 <target_isolated_database_url>" >&2
    echo "Example: $0 postgresql+psycopg://northstar_test:test@127.0.0.1:5433/northstar_drill_target" >&2
    exit 1
fi

# Guard: Ensure target is not production
if [[ "$TARGET_DB_URL" =~ 5432/northstar_db ]]; then
    echo "CRITICAL SAFETY ERROR: Target appears to be production database (port 5432 / northstar_db). Aborting drill!" >&2
    exit 2
fi

echo "=== Executing NORTHSTAR Disaster Recovery Validation Drill ==="
echo "Target isolated database: $TARGET_DB_URL"

START_TIME=$(date +%s)

# Execute Python restore drill verifier
python3 -m app.core.restore_verifier --database-url "$TARGET_DB_URL"

END_TIME=$(date +%s)
ELAPSED=$((END_TIME - START_TIME))
echo "=== DR Drill completed successfully in ${ELAPSED}s (RTO Target: <3600s) ==="
