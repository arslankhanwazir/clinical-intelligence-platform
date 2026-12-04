#!/usr/bin/env bash
# NORTHSTAR Clinical Intelligence Platform - Logical Database Export Utility
# WARNING: This script generates a logical pg_dump export.
# IMPORTANT ARCHITECTURAL DISTINCTION:
# A logical pg_dump export CANNOT be used as a physical base backup for continuous WAL replay
# or Point-In-Time Recovery (PITR). For disaster recovery and PITR, use pgBackRest (backup_create.sh).
# Logical exports are used exclusively for migrations, offline analysis, and test fixtures.

set -euo pipefail

DB_NAME="${1:-northstar_db}"
EXPORT_DIR="/var/lib/northstar/backup/logical"
TIMESTAMP=$(date -u +"%Y%m%d_%H%M%SZ")
EXPORT_FILE="${EXPORT_DIR}/${DB_NAME}_logical_${TIMESTAMP}.sql.gz"

mkdir -p "$EXPORT_DIR"
chmod 0700 "$EXPORT_DIR"

echo "=== Creating Logical Database Export for '$DB_NAME' ==="
echo "Target file: $EXPORT_FILE"

pg_dump -Fc -Z 6 -d "$DB_NAME" -f "$EXPORT_FILE"
chmod 0600 "$EXPORT_FILE"

# Generate SHA-256 integrity checksum
sha256sum "$EXPORT_FILE" > "${EXPORT_FILE}.sha256"

echo "Logical export completed: $(ls -lh "$EXPORT_FILE")"
echo "Checksum: $(cat "${EXPORT_FILE}.sha256")"
