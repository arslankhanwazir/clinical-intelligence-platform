#!/usr/bin/env bash
# NORTHSTAR Clinical Intelligence Platform - Backup & WAL Archive Health Verifier
# Verifies repository consistency and WAL streaming without impacting production queries.

set -euo pipefail

STANZA="northstar"

echo "=== Verifying NORTHSTAR Physical Backup Repository ==="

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
    echo "ERROR: PGBACKREST_REPO1_CIPHER_PASS must be configured before backup verification." >&2
    exit 1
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
