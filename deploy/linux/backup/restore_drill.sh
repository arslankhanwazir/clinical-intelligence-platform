#!/usr/bin/env bash
# ==============================================================================
# NORTHSTAR Clinical Intelligence Platform — Disaster Recovery Restore Drill
# Executes a genuine, non-destructive physical restore drill using pgBackRest
# into an isolated data directory and temporary PostgreSQL instance.
#
# DANGER: Never execute destructive operations against the live production cluster.
# ==============================================================================
set -euo pipefail

STANZA="northstar"
TARGET_DIR="/var/lib/postgresql/drill_data"
PORT=5433
RECOVERY_TARGET_TIME=""
DB_NAME="northstar_production"
DB_USER="northstar_app"
DB_PASSWORD="${NORTHSTAR_DB_PASSWORD:-}"
EVIDENCE_DIR="/var/lib/northstar/evidence"
TENANT_IDS=()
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
  --evidence-dir=<path>         Path to evidence document repository for digest verification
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
# Disallow port 5432 (default production port)
if [[ "${PORT}" == "5432" ]]; then
    err "Port 5432 is reserved for the live production cluster. Restore drill must use an isolated port (e.g. 5433)."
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
        if command -v pg_ctl >/dev/null 2>&1; then
            su -s /bin/bash postgres -c "pg_ctl -D '${CANONICAL_TARGET}' -m fast stop" 2>/dev/null || true
        elif [[ -x "/usr/lib/postgresql/16/bin/pg_ctl" ]]; then
            su -s /bin/bash postgres -c "/usr/lib/postgresql/16/bin/pg_ctl -D '${CANONICAL_TARGET}' -m fast stop" 2>/dev/null || true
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

    # Execute restore as postgres user
    if command -v pgbackrest >/dev/null 2>&1; then
        su -s /bin/bash postgres -c "${RESTORE_CMD[*]}"
        log "pgBackRest physical block restore and WAL preparation completed."
    else
        err "pgbackrest binary not found in PATH."
        exit 1
    fi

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
    su -s /bin/bash postgres -c "${PG_CTL_BIN} -D '${CANONICAL_TARGET}' -o '-p ${PORT} -c listen_addresses=127.0.0.1' -w start"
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
if [[ -n "${DB_PASSWORD}" ]]; then
    DB_URL="postgresql+psycopg://${DB_USER}:${DB_PASSWORD}@127.0.0.1:${PORT}/${DB_NAME}"
else
    DB_URL="postgresql+psycopg://${DB_USER}@127.0.0.1:${PORT}/${DB_NAME}"
fi

log "Running automated post-restore verification suite..."
VERIFIER_ARGS=(--database-url "${DB_URL}")
if [[ -n "${EVIDENCE_DIR}" && -d "${EVIDENCE_DIR}" ]]; then
    VERIFIER_ARGS+=(--evidence-dir "${EVIDENCE_DIR}")
fi
for tenant_id in "${TENANT_IDS[@]}"; do
    VERIFIER_ARGS+=(--tenant-id "${tenant_id}")
done

if python3 -m app.core.restore_verifier "${VERIFIER_ARGS[@]}"; then
    DRILL_DURATION=$(( $(date +%s) - DRILL_STARTED_AT ))
    log "=== Disaster Recovery Drill PASSED in ${DRILL_DURATION}s (Target RTO: <3600s) ==="
    exit 0
else
    err "Post-restore verifier reported integrity check failures!"
    exit 1
fi
