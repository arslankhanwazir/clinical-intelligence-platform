#!/usr/bin/env bash
# ==============================================================================
# NORTHSTAR Clinical Intelligence Platform — Disaster Recovery Restore Drill
# Executes a genuine, non-destructive physical restore drill using pgBackRest
# into an isolated data directory and temporary PostgreSQL instance.
#
# DANGER: Never execute destructive operations against the live production cluster.
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
NORTHSTAR_ROOT="$(cd -- "${SCRIPT_DIR}/../../.." && pwd -P)"
API_DIR="${NORTHSTAR_API_DIR:-${NORTHSTAR_ROOT}/services/api}"
PYTHON_BIN="${NORTHSTAR_PYTHON_BIN:-${API_DIR}/.venv/bin/python}"
API_ENV_FILE="${NORTHSTAR_API_ENV_FILE:-/etc/northstar/api.env}"

STANZA="northstar"
TARGET_DIR="/var/lib/postgresql/drill_data"
PORT=5433
RECOVERY_TARGET_TIME=""
DB_NAME="northstar_production"
DB_USER="northstar_app"
DB_PASSWORD="${NORTHSTAR_DB_PASSWORD:-}"
EVIDENCE_DIR=""
TENANT_IDS=()
APP_ENV="${APP_ENV:-production}"
SKIP_PGBACKREST_RESTORE=false

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*"
}

err() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ERROR: $*" >&2
}

usage() {
    cat <<EOF
Usage: $0 [OPTIONS]

Options:
  --stanza=<name>               pgBackRest stanza name (default: northstar)
  --target-dir=<path>           Isolated target data directory (default: /var/lib/postgresql/drill_data)
  --port=<port>                 Non-production port for isolated cluster (default: 5433)
  --recovery-target-time=<time> Optional Point-in-Time Recovery target (e.g. '2026-11-30 18:00:00')
  --db-name=<name>              Database name to verify (default: northstar_production)
  --db-user=<user>              Database user role (default: northstar_app)
  --evidence-dir=<path>         Required separately restored evidence snapshot (not live evidence path)
  --tenant-id=<id>              Tenant ID from the authorized site registry (repeat for each tenant)
  --skip-pgbackrest-restore     Skip pgBackRest binary restore step (testing/CI only)
  --help                        Display this help message
EOF
    exit 1
}

# Parse named arguments
while [[ $# -gt 0 ]]; do
    case "$1" in
        --stanza=*)
            STANZA="${1#*=}"
            shift
            ;;
        --target-dir=*)
            TARGET_DIR="${1#*=}"
            shift
            ;;
        --port=*)
            PORT="${1#*=}"
            shift
            ;;
        --recovery-target-time=*)
            RECOVERY_TARGET_TIME="${1#*=}"
            shift
            ;;
        --db-name=*)
            DB_NAME="${1#*=}"
            shift
            ;;
        --db-user=*)
            DB_USER="${1#*=}"
            shift
            ;;
        --evidence-dir=*)
            EVIDENCE_DIR="${1#*=}"
            shift
            ;;
        --tenant-id=*)
            TENANT_IDS+=("${1#*=}")
            shift
            ;;
        --skip-pgbackrest-restore)
            SKIP_PGBACKREST_RESTORE=true
            shift
            ;;
        --help)
            usage
            ;;
        *)
            err "Unknown option: $1"
            usage
            ;;
    esac
done

# ------------------------------------------------------------------------------
# 1. Critical Safety Guards: Prevent Accidental Overwrite of Production
# ------------------------------------------------------------------------------
# Validate an isolated non-privileged TCP port.
if [[ ! "${PORT}" =~ ^[0-9]+$ ]] || (( PORT < 1024 || PORT > 65535 )); then
    err "Restore drill port must be a numeric TCP port between 1024 and 65535."
    exit 2
fi
if [[ "${PORT}" == "5432" ]]; then
    err "Port 5432 is reserved for the live production cluster. Restore drill must use an isolated port (e.g. 5433)."
    exit 2
fi

if [[ ! "${DB_NAME}" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]] || [[ ! "${DB_USER}" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]]; then
    err "Database name and user must contain only safe SQL identifier characters."
    exit 2
fi

if [[ "${SKIP_PGBACKREST_RESTORE}" == "true" && "${APP_ENV}" =~ ^(production|prod)$ ]]; then
    err "--skip-pgbackrest-restore is prohibited in production."
    exit 2
fi

# Disallow standard production data paths
CANONICAL_TARGET=$(realpath -m "${TARGET_DIR}")
if [[ "${CANONICAL_TARGET}" =~ ^/(var/lib/postgresql/[0-9]+/main|var/lib/postgresql/data|etc/postgresql) ]]; then
    err "Target directory '${CANONICAL_TARGET}' conflicts with production data directories! Aborting drill."
    exit 2
fi

if [[ ! "${CANONICAL_TARGET}" =~ (drill|test|staging) ]]; then
    err "Target directory '${CANONICAL_TARGET}' must explicitly contain 'drill', 'test', or 'staging' in its path for safety."
    exit 2
fi

if [[ -d "${CANONICAL_TARGET}" ]] && [[ -n "$(find "${CANONICAL_TARGET}" -mindepth 1 -maxdepth 1 -print -quit)" ]]; then
    err "Restore target is not empty: ${CANONICAL_TARGET}. No files were removed; select a fresh isolated drill directory."
    exit 2
fi

# Validate separately restored evidence directory before any restore or DB operations
if [[ -z "${EVIDENCE_DIR}" ]]; then
    err "--evidence-dir is required. Restore the evidence PDF store separately from pgBackRest first."
    exit 2
fi

if [[ ! -d "${EVIDENCE_DIR}" ]]; then
    err "Separately restored evidence directory is unavailable: ${EVIDENCE_DIR}"
    exit 2
fi

RESTORED_EVIDENCE_DIR="$(realpath -e -- "${EVIDENCE_DIR}")"
ACTIVE_EVIDENCE_DIR="$(realpath -m -- "${EVIDENCE_STORAGE_DIR:-/var/lib/northstar/evidence}")"
if [[ "${RESTORED_EVIDENCE_DIR}" == "${ACTIVE_EVIDENCE_DIR}" ]]; then
    err "Evidence restore path resolves to the active production evidence directory. Use a separate restored snapshot."
    exit 2
fi
EVIDENCE_DIR="${RESTORED_EVIDENCE_DIR}"

log "=== Starting NORTHSTAR Disaster Recovery Restore Drill ==="
log "Stanza: ${STANZA}"
log "Isolated Target Directory: ${CANONICAL_TARGET}"
log "Isolated Target Port: ${PORT}"
if [[ -n "${RECOVERY_TARGET_TIME}" ]]; then
    log "Recovery Target Timestamp: ${RECOVERY_TARGET_TIME}"
fi

DRILL_STARTED_AT=$(date +%s)
ISOLATED_PG_RUNNING=false

cleanup() {
    if [[ "${ISOLATED_PG_RUNNING}" == "true" ]]; then
        log "Shutting down isolated temporary PostgreSQL instance on port ${PORT}..."
        PG_CTL_STOP_BIN="$(command -v pg_ctl || true)"
        if [[ -z "${PG_CTL_STOP_BIN}" && -x "/usr/lib/postgresql/16/bin/pg_ctl" ]]; then
            PG_CTL_STOP_BIN="/usr/lib/postgresql/16/bin/pg_ctl"
        fi
        if [[ -n "${PG_CTL_STOP_BIN}" ]]; then
            printf -v PG_CTL_STOP_CMD '%q -D %q -m fast stop' "${PG_CTL_STOP_BIN}" "${CANONICAL_TARGET}"
            su -s /bin/bash postgres -c "${PG_CTL_STOP_CMD}" 2>/dev/null || true
        fi
    fi
}
trap cleanup EXIT

# ------------------------------------------------------------------------------
# 2. Physical Restore via pgBackRest (into isolated target)
# ------------------------------------------------------------------------------
if [[ "${SKIP_PGBACKREST_RESTORE}" != "true" ]]; then
    log "Invoking pgBackRest to restore cluster into ${CANONICAL_TARGET}..."
    mkdir -p "${CANONICAL_TARGET}"
    chown -R postgres:postgres "${CANONICAL_TARGET}"
    chmod 0700 "${CANONICAL_TARGET}"

    RESTORE_CMD=(pgbackrest --stanza="${STANZA}" --pg1-path="${CANONICAL_TARGET}" --delta restore)
    if [[ -n "${RECOVERY_TARGET_TIME}" ]]; then
        RESTORE_CMD+=(--type=time "--target=${RECOVERY_TARGET_TIME}")
    fi

    # Execute restore as postgres user with shell-safe argument quoting.
    PGBACKREST_BIN="$(command -v pgbackrest || true)"
    if [[ -z "${PGBACKREST_BIN}" ]]; then
        err "pgbackrest binary not found in PATH."
        exit 1
    fi
    RESTORE_CMD[0]="${PGBACKREST_BIN}"
    RESTORE_CMD_ESCAPED=""
    printf -v RESTORE_CMD_ESCAPED '%q ' "${RESTORE_CMD[@]}"
    RESTORE_WRAPPER="set -euo pipefail; set -a; source /etc/northstar/backup.env; set +a; if [[ -z \"\${PGBACKREST_REPO1_CIPHER_PASS:-}\" || \"\${PGBACKREST_REPO1_CIPHER_PASS}\" == REPLACE_* ]]; then echo 'ERROR: pgBackRest encryption passphrase is not configured.' >&2; exit 1; fi; exec ${RESTORE_CMD_ESCAPED}"
    su -s /bin/bash postgres -c "${RESTORE_WRAPPER}"
    log "pgBackRest physical block restore and WAL preparation completed."

    # --------------------------------------------------------------------------
    # 3. Start Isolated PostgreSQL Cluster on Dedicated Non-Production Port
    # --------------------------------------------------------------------------
    PG_CTL_BIN="pg_ctl"
    if ! command -v pg_ctl >/dev/null 2>&1; then
        if [[ -x "/usr/lib/postgresql/16/bin/pg_ctl" ]]; then
            PG_CTL_BIN="/usr/lib/postgresql/16/bin/pg_ctl"
        fi
    fi

    log "Starting isolated temporary PostgreSQL instance on port ${PORT}..."
    # Debian/Ubuntu keep postgresql.conf outside PGDATA. Point the isolated instance at those files when
    # the restored data directory has none. Archiving is forced off so the drill can never write WAL into
    # the production pgBackRest repository.
    DEBIAN_CONF_DIR=""
    for candidate in /etc/postgresql/*/main; do
        if [[ -f "${candidate}/postgresql.conf" ]]; then DEBIAN_CONF_DIR="${candidate}"; fi
    done
    EXTRA_PG_OPTS=""
    if [[ ! -f "${CANONICAL_TARGET}/postgresql.conf" && -n "${DEBIAN_CONF_DIR}" ]]; then
        log "Configuration lives outside PGDATA (Debian/Ubuntu layout); using ${DEBIAN_CONF_DIR}."
        EXTRA_PG_OPTS="-c config_file=${DEBIAN_CONF_DIR}/postgresql.conf -c hba_file=${DEBIAN_CONF_DIR}/pg_hba.conf -c ident_file=${DEBIAN_CONF_DIR}/pg_ident.conf"
    fi
    printf -v PG_CTL_START_CMD '%q -D %q -o %q -w start' "${PG_CTL_BIN}" "${CANONICAL_TARGET}" "-p ${PORT} -c data_directory=${CANONICAL_TARGET} -c listen_addresses=127.0.0.1 -c archive_mode=off -c archive_command=/bin/false -c external_pid_file=${CANONICAL_TARGET}.pid -c unix_socket_directories=/var/run/postgresql -c ssl=off ${EXTRA_PG_OPTS}"
    PG_CTL_START_WRAPPER="set -euo pipefail; set -a; source /etc/northstar/backup.env; set +a; exec ${PG_CTL_START_CMD}"
    su -s /bin/bash postgres -c "${PG_CTL_START_WRAPPER}"
    ISOLATED_PG_RUNNING=true

    # Wait for cluster readiness
    READY=false
    for _ in $(seq 1 30); do
        if pg_isready -h 127.0.0.1 -p "${PORT}" >/dev/null 2>&1; then
            READY=true
            break
        fi
        sleep 1
    done

    if [[ "${READY}" != "true" ]]; then
        err "Isolated PostgreSQL instance on port ${PORT} failed to become ready."
        exit 1
    fi
    log "Isolated cluster is online and accepting connections."
else
    log "Skipping pgBackRest physical restore execution (--skip-pgbackrest-restore enabled)."
fi

# ------------------------------------------------------------------------------
# 4. Execute Automated Post-Restore Integrity Verifier
# ------------------------------------------------------------------------------
if [[ ! -x "${PYTHON_BIN}" ]]; then
    err "NORTHSTAR API virtualenv Python is unavailable: ${PYTHON_BIN}"
    exit 1
fi

# The protected API environment file is the source of restored database credentials.
# It is root-owned and mode 0640; never put its URL or password on the process command line.
if [[ -r "${API_ENV_FILE}" ]]; then
    set -a
    # shellcheck disable=SC1090
    source "${API_ENV_FILE}"
    set +a
fi

if [[ -n "${DATABASE_URL:-}" ]]; then
    DB_URL="$(
        DATABASE_URL="${DATABASE_URL}" RESTORE_PORT="${PORT}" \
        "${PYTHON_BIN}" -c '
import os
from sqlalchemy.engine import make_url

url = make_url(os.environ["DATABASE_URL"])
if url.drivername != "postgresql+psycopg":
    raise SystemExit("Configured API DATABASE_URL must use postgresql+psycopg")
restored = url.set(
    host="127.0.0.1",
    port=int(os.environ["RESTORE_PORT"]),
)
print(restored.render_as_string(hide_password=False))
'
    )"
elif [[ -n "${DB_PASSWORD}" ]]; then
    DB_PASSWORD_URLENCODED="$("${PYTHON_BIN}" -c 'from urllib.parse import quote; import sys; print(quote(sys.argv[1], safe=""))' "${DB_PASSWORD}")"
    DB_URL="postgresql+psycopg://${DB_USER}:${DB_PASSWORD_URLENCODED}@127.0.0.1:${PORT}/${DB_NAME}"
else
    err "Database credentials are missing. Configure DATABASE_URL in ${API_ENV_FILE}."
    exit 1
fi

log "Running post-restore verification against isolated evidence snapshot: ${EVIDENCE_DIR}..."
VERIFIER_ARGS=(--evidence-dir "${EVIDENCE_DIR}")
for tenant_id in "${TENANT_IDS[@]}"; do
    VERIFIER_ARGS+=(--tenant-id "${tenant_id}")
done

export NORTHSTAR_RESTORE_DATABASE_URL="${DB_URL}"
cd "${API_DIR}"
if "${PYTHON_BIN}" -m app.core.restore_verifier "${VERIFIER_ARGS[@]}"; then
    DRILL_DURATION=$(( $(date +%s) - DRILL_STARTED_AT ))
    log "=== Disaster Recovery Drill PASSED in ${DRILL_DURATION}s (Target RTO: <3600s) ==="
    exit 0
else
    err "Post-restore verifier reported integrity check failures!"
    exit 1
fi
