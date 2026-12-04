#!/usr/bin/env bash
# ==============================================================================
# NORTHSTAR Clinical Intelligence Platform — Production Release Deployment
# Target: Single-site Linux deployment (/opt/northstar)
# ==============================================================================
set -euo pipefail

RELEASE_BASE="/opt/northstar/releases"
CURRENT_SYMLINK="/opt/northstar/current"
BACKUP_REPO="${NORTHSTAR_BACKUP_REPO:-/var/lib/northstar/backup/pgbackrest}"
BACKUP_STATUS_FILE="${NORTHSTAR_BACKUP_STATUS:-/var/lib/northstar/backup/last_backup_status.json}"
API_HEALTH_URL="${NORTHSTAR_API_HEALTH_URL:-http://127.0.0.1:8000/health/ready}"
WEB_HEALTH_URL="${NORTHSTAR_WEB_HEALTH_URL:-http://127.0.0.1:3000}"
MAX_HEALTH_ATTEMPTS=15
HEALTH_INTERVAL_SEC=2
ALLOW_UNBACKED=false
APP_ENV="${APP_ENV:-${NODE_ENV:-${NORTHSTAR_ENV:-production}}}"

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
    echo "Usage: $0 <VERSION> [--allow-unbacked-test-deployment]"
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
        --allow-unbacked-test-deployment|--skip-backup-check)
            ALLOW_UNBACKED=true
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
    if command -v python3 >/dev/null 2>&1; then
        python3 -c "
import json, sys, hashlib, os
from pathlib import Path

target_dir = Path('${TARGET_DIR}').resolve()
manifest_path = target_dir / 'manifest.json'
with open(manifest_path, 'r', encoding='utf-8') as f:
    manifest = json.load(f)

checksums = manifest.get('checksums', {})
if not checksums:
    print('ERROR: manifest.json contains no checksums', file=sys.stderr)
    sys.exit(1)

for rel_path, expected_hash in checksums.items():
    p = Path(rel_path)
    if p.is_absolute() or '..' in p.parts:
        print(f'ERROR: Illegal path traversal in manifest: {rel_path}', file=sys.stderr)
        sys.exit(1)
    target_file = (target_dir / rel_path).resolve()
    try:
        target_file.relative_to(target_dir)
    except ValueError:
        print(f'ERROR: Path escapes release directory: {rel_path}', file=sys.stderr)
        sys.exit(1)
    if not target_file.is_file():
        print(f'ERROR: Missing release file specified in manifest: {rel_path}', file=sys.stderr)
        sys.exit(1)
    h = hashlib.sha256()
    with open(target_file, 'rb') as f:
        while chunk := f.read(65536):
            h.update(chunk)
    actual_hash = h.hexdigest()
    if actual_hash.lower() != str(expected_hash).lower():
        print(f'ERROR: Checksum mismatch for {rel_path}: expected {expected_hash}, got {actual_hash}', file=sys.stderr)
        sys.exit(1)
print('Manifest checksum verification succeeded.')
"
        log "Release manifest checksums successfully validated."
    else
        err "Python 3 is required to verify release manifest checksums. Refusing deployment."
        exit 1
    fi
fi

# ------------------------------------------------------------------------------
# 2. Pre-Migration Database Backup Verification
# ------------------------------------------------------------------------------
if [[ "${ALLOW_UNBACKED}" == "true" ]]; then
    if [[ "${APP_ENV}" == "production" || "${APP_ENV}" == "prod" ]]; then
        err "CRITICAL: --allow-unbacked-test-deployment is strictly forbidden in ${APP_ENV} environment."
        exit 1
    fi
    warn "Bypassing pre-migration backup verification for non-production environment (${APP_ENV})."
else
    log "Verifying recent pre-migration database backup..."
    BACKUP_FOUND=false

    # 1. Check /var/lib/northstar/backup/last_backup_status.json
    if [[ -f "${BACKUP_STATUS_FILE}" ]] && command -v python3 >/dev/null 2>&1; then
        if python3 -c "
import json, sys, time
with open('${BACKUP_STATUS_FILE}', 'r', encoding='utf-8') as f:
    st = json.load(f)
completed = st.get('completed_at')
if (
    st.get('status') == 'success'
    and st.get('stanza') == 'northstar'
    and st.get('type') in ('full', 'diff', 'incr')
    and isinstance(completed, (int, float))
    and not isinstance(completed, bool)
    and 0 <= time.time() - float(completed) <= 86400
):
    sys.exit(0)
sys.exit(1)
" >/dev/null 2>&1; then
            BACKUP_FOUND=true
            log "Verified recent successful backup recorded in ${BACKUP_STATUS_FILE}."
        fi
    fi

    # 2. Check pgBackRest info if available, with the local encrypted-repository secret.
    if [[ "${BACKUP_FOUND}" != "true" ]] && command -v pgbackrest >/dev/null 2>&1 && command -v python3 >/dev/null 2>&1; then
        if [[ -r /etc/northstar/backup.env ]]; then
            set -a
            # shellcheck disable=SC1091
            source /etc/northstar/backup.env
            set +a
        fi
        if [[ -n "${PGBACKREST_REPO1_CIPHER_PASS:-}" && "${PGBACKREST_REPO1_CIPHER_PASS}" != REPLACE_* ]] && python3 -c "
import json, sys, subprocess, time
res = subprocess.run(['pgbackrest', '--stanza=northstar', '--output=json', 'info'], capture_output=True, text=True)
if res.returncode == 0:
    data = json.loads(res.stdout)
    now = time.time()
    for stanza in data:
        for backup in stanza.get('backup', []):
            stop_time = backup.get('timestamp', {}).get('stop', 0)
            if (now - stop_time) <= 86400:
                sys.exit(0)
sys.exit(1)
" >/dev/null 2>&1; then
            BACKUP_FOUND=true
            log "Verified recent pgBackRest backup completed within 24 hours."
        fi
    fi

    if [[ "${BACKUP_FOUND}" != "true" ]]; then
        err "No verified database backup from the last 24 hours was found."
        err "Checked status file (${BACKUP_STATUS_FILE}), pgbackrest stanza, and repo (${BACKUP_REPO})."
        err "Run deploy/linux/backup/backup_create.sh before deploying migrations."
        err "For non-production development environments, use --allow-unbacked-test-deployment."
        exit 1
    fi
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
API_DIR="${TARGET_DIR}/services/api"
API_VENV="${API_DIR}/.venv/bin/activate"

if [[ ! -d "${MIGRATIONS_DIR}" || ! -f "${API_DIR}/alembic.ini" ]]; then
    err "Required Alembic migration directory or alembic.ini is missing from the release. Deployment aborted."
    exit 1
fi

API_ENV_FILE="/etc/northstar/api.env"
if [[ ! -r "${API_ENV_FILE}" ]]; then
    err "Required API environment file is missing or unreadable: ${API_ENV_FILE}"
    exit 1
fi

log "Applying database migrations (alembic upgrade head)..."
if [[ -f "${API_VENV}" ]]; then
    if ! su -s /bin/bash northstar-api -c "set -a; source ${API_ENV_FILE}; set +a; source ${API_VENV} && cd ${API_DIR} && alembic upgrade head"; then
        err "Alembic migration failed. Deployment aborted before switching the active release."
        exit 1
    fi
elif command -v alembic >/dev/null 2>&1; then
    if ! su -s /bin/bash northstar-api -c "set -a; source ${API_ENV_FILE}; set +a; cd ${API_DIR} && alembic upgrade head"; then
        err "Alembic migration failed. Deployment aborted before switching the active release."
        exit 1
    fi
else
    err "Alembic executable is unavailable. Refusing to skip required database migrations."
    exit 1
fi

# ------------------------------------------------------------------------------
# 5. Atomically Switch Release Symlink
# ------------------------------------------------------------------------------
log "Switching active symlink to ${TARGET_DIR}..."
TMP_SYMLINK="${CURRENT_SYMLINK}_tmp_${$}"
ln -sfn "${TARGET_DIR}" "${TMP_SYMLINK}"
mv -Tf "${TMP_SYMLINK}" "${CURRENT_SYMLINK}"

# ------------------------------------------------------------------------------
# 6. Restart Application Services (Fail-closed)
# ------------------------------------------------------------------------------
log "Restarting systemd services..."
RESTART_FAILED=false
if command -v systemctl >/dev/null 2>&1; then
    if ! systemctl restart northstar-api; then
        err "Failed to restart northstar-api service."
        RESTART_FAILED=true
    fi
    if ! systemctl restart northstar-web; then
        err "Failed to restart northstar-web service."
        RESTART_FAILED=true
    fi
fi

if [[ "${RESTART_FAILED}" == "true" ]]; then
    err "Service restart failed. Triggering immediate rollback..."
    if [[ -n "${PREV_TARGET}" && -d "${PREV_TARGET}" ]]; then
        TMP_SYMLINK="${CURRENT_SYMLINK}_rollback_${$}"
        ln -sfn "${PREV_TARGET}" "${TMP_SYMLINK}"
        mv -Tf "${TMP_SYMLINK}" "${CURRENT_SYMLINK}"
        if command -v systemctl >/dev/null 2>&1; then
            systemctl restart northstar-api || true
            systemctl restart northstar-web || true
        fi
        log "Release symlink reverted to previous release: ${PREV_TARGET}"
    fi
    exit 1
fi

# ------------------------------------------------------------------------------
# 7. Post-Deployment Readiness Health Checks (API and Web)
# ------------------------------------------------------------------------------
log "Waiting for application to become healthy at ${API_HEALTH_URL} and ${WEB_HEALTH_URL}..."
API_HEALTHY=false
WEB_HEALTHY=false

for i in $(seq 1 "${MAX_HEALTH_ATTEMPTS}"); do
    if [[ "${API_HEALTHY}" != "true" ]]; then
        HTTP_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "${API_HEALTH_URL}" || true)
        if [[ "${HTTP_STATUS}" == "200" ]]; then
            API_HEALTHY=true
            log "API health check passed (HTTP 200) on attempt ${i}."
        fi
    fi

    if [[ "${WEB_HEALTHY}" != "true" ]]; then
        WEB_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "${WEB_HEALTH_URL}" || true)
        if [[ "${WEB_STATUS}" =~ ^(200|301|302|307|308)$ ]]; then
            WEB_HEALTHY=true
            log "Web health check passed (HTTP ${WEB_STATUS}) on attempt ${i}."
        fi
    fi

    if [[ "${API_HEALTHY}" == "true" && "${WEB_HEALTHY}" == "true" ]]; then
        break
    fi

    log "Health check attempt ${i}/${MAX_HEALTH_ATTEMPTS} (API: ${API_HEALTHY}, Web: ${WEB_HEALTHY}). Retrying in ${HEALTH_INTERVAL_SEC}s..."
    sleep "${HEALTH_INTERVAL_SEC}"
done

# ------------------------------------------------------------------------------
# 8. Automated Rollback on Failure
# ------------------------------------------------------------------------------
if [[ "${API_HEALTHY}" != "true" || "${WEB_HEALTHY}" != "true" ]]; then
    err "Health check FAILED (API: ${API_HEALTHY}, Web: ${WEB_HEALTHY}) after ${MAX_HEALTH_ATTEMPTS} attempts."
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
