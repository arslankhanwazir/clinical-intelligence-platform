#!/usr/bin/env bash
# NORTHSTAR Clinical Intelligence Platform - Safe Physical Backup Runner
# Executes physical base backups via pgBackRest with mutual exclusion locking.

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

# Acquire mutual exclusion lock
exec 200>"$LOCK_FILE"
if ! flock -n 200; then
    echo "ERROR: Another backup or restoration process is currently running. Exiting." >&2
    exit 1
fi

echo "=== Starting NORTHSTAR Physical Backup: Type=${BACKUP_TYPE} at $(date -u +"%Y-%m-%dT%H:%M:%SZ") ==="

# Source credentials if present
if [[ -f "/etc/northstar/backup.env" ]]; then
    # shellcheck disable=SC1091
    source /etc/northstar/backup.env
fi

START_TIME=$(date +%s)
mkdir -p "$(dirname "$STATUS_FILE")"

# Execute pgBackRest backup
if pgbackrest --stanza="$STANZA" --type="$BACKUP_TYPE" backup; then
    END_TIME=$(date +%s)
    ELAPSED=$((END_TIME - START_TIME))
    echo "=== Backup completed successfully in ${ELAPSED}s ==="

    cat <<EOF > "$STATUS_FILE"
{
  "timestamp": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
  "status": "success",
  "type": "$BACKUP_TYPE",
  "elapsed_seconds": $ELAPSED,
  "stanza": "$STANZA"
}
EOF
    chmod 0644 "$STATUS_FILE" || true
    exit 0
else
    END_TIME=$(date +%s)
    ELAPSED=$((END_TIME - START_TIME))
    echo "ERROR: pgBackRest backup failed!" >&2

    cat <<EOF > "$STATUS_FILE"
{
  "timestamp": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
  "status": "failed",
  "type": "$BACKUP_TYPE",
  "elapsed_seconds": $ELAPSED,
  "stanza": "$STANZA"
}
EOF
    chmod 0644 "$STATUS_FILE" || true
    exit 1
fi
