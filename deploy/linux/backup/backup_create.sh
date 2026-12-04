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

BACKUP_ENV="/etc/northstar/backup.env"
if [[ ! -r "${BACKUP_ENV}" ]]; then
    echo "ERROR: Required pgBackRest secret file is missing or unreadable: ${BACKUP_ENV}" >&2
    exit 1
fi

# Export the configured encryption passphrase to pgBackRest.
set -a
# shellcheck disable=SC1091
source "${BACKUP_ENV}"
set +a

if [[ -z "${PGBACKREST_REPO1_CIPHER_PASS:-}" || "${PGBACKREST_REPO1_CIPHER_PASS}" == REPLACE_* ]]; then
    echo "ERROR: PGBACKREST_REPO1_CIPHER_PASS must be configured before backup operations." >&2
    exit 1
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
    chown postgres:postgres "$tmp_file"
    chmod 0644 "$tmp_file"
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
