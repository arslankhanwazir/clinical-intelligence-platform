#!/usr/bin/env bash
# ==============================================================================
# NORTHSTAR Clinical Intelligence Platform — Production Release Rollback
# Target: Single-site Linux deployment (/opt/northstar)
# ==============================================================================
set -euo pipefail

RELEASE_BASE="/opt/northstar/releases"
CURRENT_SYMLINK="/opt/northstar/current"
API_HEALTH_URL="${NORTHSTAR_API_HEALTH_URL:-http://127.0.0.1:8000/health/ready}"
WEB_HEALTH_URL="${NORTHSTAR_WEB_HEALTH_URL:-http://127.0.0.1:3000}"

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
    echo "Usage: $0 [TARGET_VERSION]"
    echo "Example: $0 1.1.0"
    echo "If TARGET_VERSION is not provided, the script lists available releases."
    exit 1
}

TARGET_VERSION="${1:-}"

if [[ -z "${TARGET_VERSION}" ]]; then
    echo "Available releases in ${RELEASE_BASE}:"
    ls -1 "${RELEASE_BASE}" || true
    echo ""
    read -rp "Enter release version to roll back to: " TARGET_VERSION
fi

TARGET_DIR="${RELEASE_BASE}/${TARGET_VERSION}"

if [[ ! -d "${TARGET_DIR}" ]]; then
    err "Target release directory does not exist: ${TARGET_DIR}"
    exit 1
fi

CURRENT_ACTIVE=$(readlink -f "${CURRENT_SYMLINK}" || echo "unknown")
log "Current active release: ${CURRENT_ACTIVE}"
log "Rolling back to: ${TARGET_DIR}"

# Symlink switch
TMP_SYMLINK="${CURRENT_SYMLINK}_rollback_${$}"
ln -sfn "${TARGET_DIR}" "${TMP_SYMLINK}"
mv -Tf "${TMP_SYMLINK}" "${CURRENT_SYMLINK}"

# Restart services
log "Restarting systemd services..."
if command -v systemctl >/dev/null 2>&1; then
    systemctl restart northstar-api || warn "Failed to restart northstar-api"
    systemctl restart northstar-web || warn "Failed to restart northstar-web"
fi

# Verify health
log "Verifying health after rollback..."
sleep 2
if command -v curl >/dev/null 2>&1; then
    API_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "${API_HEALTH_URL}" || true)
    if [[ "${API_STATUS}" == "200" ]]; then
        log "API health check succeeded (HTTP 200) after rollback."
    else
        warn "API health check returned status ${API_STATUS}. Inspect service logs using journalctl."
    fi

    WEB_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "${WEB_HEALTH_URL}" || true)
    if [[ "${WEB_STATUS}" =~ ^(200|301|302|307|308)$ ]]; then
        log "Web health check succeeded (HTTP ${WEB_STATUS}) after rollback."
    else
        warn "Web health check returned status ${WEB_STATUS}. Inspect service logs using journalctl."
    fi
fi

echo "=============================================================================="
echo "ROLLBACK COMPLETE"
echo "Active release is now: ${TARGET_DIR}"
echo ""
echo "NOTICE REGARDING DATABASE SCHEMA:"
echo "This script only switched the application release symlink."
echo "Any database migrations applied during the failed release remain in effect."
echo "If backward-incompatible schema changes occurred, perform a point-in-time"
echo "recovery using deploy/linux/backup/restore_drill.sh or consult"
echo "docs/operations/upgrade-and-rollback.md."
echo "=============================================================================="
