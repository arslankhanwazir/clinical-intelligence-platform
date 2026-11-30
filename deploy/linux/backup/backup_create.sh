#!/usr/bin/env bash
# NORTHSTAR Clinical Intelligence Platform - Safe Physical Backup Runner
# Executes pgBackRest physical backups with mutual exclusion and machine-readable status.

set -euo pipefail

STANZA="northstar"
LOCK_DIR="${NORTHSTAR_BACKUP_LOCK_DIR:-/run/northstar-backup}"
LOCK_FILE="${LOCK_DIR}/backup.lock"
STATUS_FILE="/var/lib/northstar/backup/last_backup_status.json"
BACKUP_TYPE="${1:-diff}"

if [[ ! "$BACKUP_TYPE" =~ ^(full|diff|incr)$ ]]; then
    echo "ERROR: Invalid backup type '$BACKUP_TYPE'. Must be 'full', 'diff', or 'incr'." >&2
    exit 1
fi

mkdir -p "$LOCK_DIR"
mkdir -p "$(dirname "$STATUS_FILE")"

# Acquire a shared lock across full, differential and incremental backup jobs.
exec 200>"$LOCK_FILE"
if ! flock -n 200; then
    echo "ERROR: Another backup or restoration process is currently running. Exiting." >&2
    exit 1
fi

if [[ -f "/etc/northstar/backup.env" ]]; then
    # shellcheck disable=SC1091
    source "/etc/northstar/backup.env"
fi

START_TIME=$(date +%s)

write_status() {
    local outcome="$1"
    local completed_epoch="$2"
    local elapsed="$3"
    local completed_utc
    local tmp_file

    completed_utc=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
    tmp_file="${STATUS_FILE}.tmp.$$"

    cat > "$tmp_file" <<EOF
{
  "status": "$outcome",
  "stanza": "$STANZA",
  "type": "$BACKUP_TYPE",
  "completed_at": $completed_epoch,
  "timestamp": "$completed_utc",
  "elapsed_seconds": $elapsed
}
EOF
    chown postgres:northstar "$tmp_file"
    chmod 0640 "$tmp_file"
    mv -f "$tmp_file" "$STATUS_FILE"
}

echo "=== Starting NORTHSTAR Physical Backup: Type=${BACKUP_TYPE} at $(date -u +"%Y-%m-%dT%H:%M:%SZ") ==="

if pgbackrest --stanza="$STANZA" --type="$BACKUP_TYPE" backup; then
    END_TIME=$(date +%s)
    ELAPSED=$((END_TIME - START_TIME))
    write_status "success" "$END_TIME" "$ELAPSED"
    echo "=== Backup completed successfully in ${ELAPSED}s ==="
    exit 0
else
    END_TIME=$(date +%s)
    ELAPSED=$((END_TIME - START_TIME))
    echo "ERROR: pgBackRest backup failed!" >&2
    if ! write_status "failed" "$END_TIME" "$ELAPSED"; then
        echo "ERROR: Could not persist backup failure status." >&2
    fi
    exit 1
fi
