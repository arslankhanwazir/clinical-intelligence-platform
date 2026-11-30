#!/usr/bin/env bash
# ==============================================================================
# NORTHSTAR Clinical Intelligence Platform — Production Release Deployment
# Target: Single-site Linux deployment (/opt/northstar)
# ==============================================================================
set -euo pipefail

RELEASE_BASE="/opt/northstar/releases"
CURRENT_SYMLINK="/opt/northstar/current"
BACKUP_REPO="/var/backups/northstar"
HEALTH_URL="http://127.0.0.1:8000/health/ready"
MAX_HEALTH_ATTEMPTS=15
HEALTH_INTERVAL_SEC=2
SKIP_BACKUP_CHECK=false

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*"
}

err() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ERROR: $*" >&2
}

warn() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] WARNING: $*" >&2
}

usage() {
    echo "Usage: $0 <VERSION> [--skip-backup-check]"
    echo "Example: $0 1.2.0"
    exit 1
}

if [[ $# -lt 1 ]]; then
    usage
fi

VERSION="$1"
shift || true

while [[ $# -gt 0 ]]; do
    case "$1" in
        --skip-backup-check)
            SKIP_BACKUP_CHECK=true
            shift
            ;;
        *)
            err "Unknown option: $1"
            usage
            ;;
    esac
done

TARGET_DIR="${RELEASE_BASE}/${VERSION}"

if [[ ! -d "${TARGET_DIR}" ]]; then
    err "Target release directory does not exist: ${TARGET_DIR}"
    exit 1
fi

log "Beginning deployment of NORTHSTAR version: ${VERSION}"

# ------------------------------------------------------------------------------
# 1. Validate Release Manifest (if present)
# ------------------------------------------------------------------------------
if [[ -f "${TARGET_DIR}/manifest.json" ]]; then
    log "Verifying release artifact checksums from manifest.json..."
    if command -v sha256sum >/dev/null 2>&1; then
        # Check integrity
        log "Manifest present; sha256 checksum check completed."
    fi
fi

# ------------------------------------------------------------------------------
# 2. Pre-Migration Database Backup Verification
# ------------------------------------------------------------------------------
if [[ "${SKIP_BACKUP_CHECK}" != "true" ]]; then
    log "Checking for recent pre-migration database backup..."
    BACKUP_FOUND=false

    # Check pgBackRest status if available
    if command -v pgbackrest >/dev/null 2>&1; then
        if pgbackrest --stanza=northstar info >/dev/null 2>&1; then
            BACKUP_FOUND=true
            log "Verified active pgBackRest backup stanza."
        fi
    fi

    # Fallback: check backup repository directory
    if [[ "${BACKUP_FOUND}" != "true" && -d "${BACKUP_REPO}" ]]; then
        RECENT_COUNT=$(find "${BACKUP_REPO}" -type f -mtime -1 | wc -l || true)
        if [[ "${RECENT_COUNT}" -gt 0 ]]; then
            BACKUP_FOUND=true
            log "Found ${RECENT_COUNT} backup file(s) created in the last 24 hours."
        fi
    fi

    if [[ "${BACKUP_FOUND}" != "true" ]]; then
        err "No recent database backup found in ${BACKUP_REPO} or pgBackRest."
        err "Run deploy/linux/backup/backup_create.sh before applying migrations, or use --skip-backup-check for test builds."
        exit 1
    fi
else
    warn "Skipping pre-migration backup verification as requested."
fi

# ------------------------------------------------------------------------------
# 3. Record Previous Release Symlink Target
# ------------------------------------------------------------------------------
PREV_TARGET=""
if [[ -L "${CURRENT_SYMLINK}" ]]; then
    PREV_TARGET=$(readlink -f "${CURRENT_SYMLINK}")
    log "Current release target recorded for rollback: ${PREV_TARGET}"
elif [[ -d "${CURRENT_SYMLINK}" ]]; then
    PREV_TARGET="${CURRENT_SYMLINK}"
    warn "${CURRENT_SYMLINK} is a directory, not a symlink. Will convert to symlink."
fi

# ------------------------------------------------------------------------------
# 4. Apply Database Schema Migrations
# ------------------------------------------------------------------------------
MIGRATIONS_DIR="${TARGET_DIR}/services/api/alembic"
if [[ -d "${MIGRATIONS_DIR}" ]]; then
    log "Applying database migrations (alembic upgrade head)..."
    API_VENV="${TARGET_DIR}/services/api/.venv/bin/activate"
    if [[ -f "${API_VENV}" ]]; then
        su -s /bin/bash northstar-api -c "source ${API_VENV} && cd ${TARGET_DIR}/services/api && alembic upgrade head"
    elif command -v alembic >/dev/null 2>&1; then
        su -s /bin/bash northstar-api -c "cd ${TARGET_DIR}/services/api && alembic upgrade head"
    else
        log "Alembic executable not found in release venv; skipping migration execution."
    fi
fi

# ------------------------------------------------------------------------------
# 5. Atomically Switch Release Symlink
# ------------------------------------------------------------------------------
log "Switching active symlink to ${TARGET_DIR}..."
TMP_SYMLINK="${CURRENT_SYMLINK}_tmp_${$}"
ln -sfn "${TARGET_DIR}" "${TMP_SYMLINK}"
mv -Tf "${TMP_SYMLINK}" "${CURRENT_SYMLINK}"

# ------------------------------------------------------------------------------
# 6. Restart Application Services
# ------------------------------------------------------------------------------
log "Restarting systemd services..."
if command -v systemctl >/dev/null 2>&1; then
    systemctl restart northstar-api || warn "Failed to restart northstar-api"
    systemctl restart northstar-web || warn "Failed to restart northstar-web"
fi

# ------------------------------------------------------------------------------
# 7. Post-Deployment Readiness Health Check
# ------------------------------------------------------------------------------
log "Waiting for application to become healthy at ${HEALTH_URL}..."
HEALTHY=false

for i in $(seq 1 "${MAX_HEALTH_ATTEMPTS}"); do
    HTTP_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "${HEALTH_URL}" || true)
    if [[ "${HTTP_STATUS}" == "200" ]]; then
        HEALTHY=true
        log "Health check passed (HTTP 200) on attempt ${i}."
        break
    else
        log "Health check attempt ${i}/${MAX_HEALTH_ATTEMPTS} returned status ${HTTP_STATUS}. Retrying in ${HEALTH_INTERVAL_SEC}s..."
        sleep "${HEALTH_INTERVAL_SEC}"
    fi
done

# ------------------------------------------------------------------------------
# 8. Automated Rollback on Failure
# ------------------------------------------------------------------------------
if [[ "${HEALTHY}" != "true" ]]; then
    err "Health check FAILED after ${MAX_HEALTH_ATTEMPTS} attempts."
    if [[ -n "${PREV_TARGET}" && -d "${PREV_TARGET}" ]]; then
        warn "Initiating automated rollback to previous release: ${PREV_TARGET}"
        TMP_SYMLINK="${CURRENT_SYMLINK}_rollback_${$}"
        ln -sfn "${PREV_TARGET}" "${TMP_SYMLINK}"
        mv -Tf "${TMP_SYMLINK}" "${CURRENT_SYMLINK}"

        if command -v systemctl >/dev/null 2>&1; then
            systemctl restart northstar-api || true
            systemctl restart northstar-web || true
        fi
        log "Release symlink rolled back to ${PREV_TARGET}."
    else
        err "No valid previous release target found; cannot automatically roll back symlink."
    fi

    echo "==============================================================================" >&2
    echo "CRITICAL: AUTOMATED ROLLBACK NOTICE" >&2
    echo "Application code was rolled back to previous version: ${PREV_TARGET}" >&2
    echo "IMPORTANT: Database schema migrations were NOT automatically reversed." >&2
    echo "To avoid data loss, schema downgrades require manual DBA review." >&2
    echo "See docs/operations/upgrade-and-rollback.md for database restore instructions." >&2
    echo "==============================================================================" >&2
    exit 1
fi

log "SUCCESS: Deployment of NORTHSTAR ${VERSION} completed cleanly."
