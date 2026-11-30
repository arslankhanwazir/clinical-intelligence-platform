#!/usr/bin/env bash
# NORTHSTAR Clinical Intelligence Platform - Backup & WAL Archive Health Verifier
# Verifies repository consistency and WAL streaming without impacting production queries.

set -euo pipefail

STANZA="northstar"

echo "=== Verifying NORTHSTAR Physical Backup Repository ==="

# Source credentials if present
if [[ -f "/etc/northstar/backup.env" ]]; then
    # shellcheck disable=SC1091
    source /etc/northstar/backup.env
fi

# 1. Verify stanza and WAL archiving health
echo "Checking stanza configuration and archive connectivity..."
if pgbackrest --stanza="$STANZA" check; then
    echo "✓ pgBackRest stanza check passed."
else
    echo "ERROR: pgBackRest stanza check failed!" >&2
    exit 1
fi

# 2. Verify repository status
echo "Fetching backup repository status..."
pgbackrest --stanza="$STANZA" info

echo "Backup verification completed successfully."
