#!/usr/bin/env bash
# Disposable CI-only pgBackRest physical restore exercise. Never run outside GitHub CI.
set -Eeuo pipefail

if [[ "${APP_ENV:-}" != "test" || "${CI:-}" != "true" ]]; then
  echo "Refusing physical restore CI drill outside APP_ENV=test and CI=true." >&2
  exit 2
fi

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../../.." && pwd -P)"
API_DIR="${ROOT}/services/api"
PYTHON_BIN="${NORTHSTAR_PYTHON_BIN:-${API_DIR}/.venv/bin/python}"
PGDATA="/var/lib/postgresql/16/main"
REPO_DIR="/var/lib/northstar/backup/pgbackrest"
EVIDENCE_DIR="${RUNNER_TEMP:-/tmp}/northstar-pgbackrest-evidence"
LOG_FILE="${RUNNER_TEMP:-/tmp}/northstar-pgbackrest-physical-restore.log"
SUMMARY_FILE="${RUNNER_TEMP:-/tmp}/northstar-pgbackrest-physical-restore-summary.json"
CI_CIPHER_PASS="northstar-ci-only-restore-key"
ADMIN_PASSWORD="northstar_admin_ci"
APP_PASSWORD="northstar_app_ci"
DB_NAME="northstar_test"
STARTED_AT="$(date +%s)"

for command in apt-get pg_ctlcluster pgbackrest psql sudo; do
  command -v "${command}" >/dev/null 2>&1 || { echo "Missing required command: ${command}" >&2; exit 2; }
done
[[ -x "${PYTHON_BIN}" ]] || { echo "API virtualenv Python is missing: ${PYTHON_BIN}" >&2; exit 2; }
[[ -f "${PGDATA}/PG_VERSION" ]] || { echo "PostgreSQL 16 cluster is missing at ${PGDATA}." >&2; exit 2; }

install -d -m 0750 /etc/pgbackrest /etc/northstar /var/lib/northstar/backup "${REPO_DIR}"
install -d -m 0750 /var/lib/northstar/evidence
chown root:postgres /etc/northstar
chmod 0750 /etc/northstar
chown -R postgres:postgres /etc/pgbackrest /var/lib/northstar/backup

cat > /etc/pgbackrest/pgbackrest.conf <<EOF
[global]
repo1-path=${REPO_DIR}
repo1-type=posix
repo1-cipher-type=aes-256-cbc
repo1-cipher-pass=${CI_CIPHER_PASS}
repo1-retention-full=2
process-max=2
start-fast=y
log-level-console=info

[northstar]
pg1-path=${PGDATA}
pg1-user=postgres
pg1-port=5432
EOF
chown postgres:postgres /etc/pgbackrest/pgbackrest.conf
chmod 0640 /etc/pgbackrest/pgbackrest.conf

cat > /etc/northstar/backup.env <<EOF
PGBACKREST_REPO1_CIPHER_PASS=${CI_CIPHER_PASS}
EOF
chown postgres:postgres /etc/northstar/backup.env
chmod 0640 /etc/northstar/backup.env

# Ensure the disposable source PostgreSQL cluster is online.
pg_ctlcluster 16 main status >/dev/null 2>&1 || pg_ctlcluster 16 main start

# Enable archiving first; create the pgBackRest stanza only after PostgreSQL restarts with archive_mode=on.
sudo -u postgres psql -v ON_ERROR_STOP=1 -d postgres <<SQL
ALTER SYSTEM SET archive_mode = 'on';
ALTER SYSTEM SET archive_command = 'pgbackrest --stanza=northstar archive-push %p';
ALTER SYSTEM SET archive_timeout = '5s';
ALTER SYSTEM SET listen_addresses = '127.0.0.1';
ALTER SYSTEM SET password_encryption = 'scram-sha-256';
SQL
pg_ctlcluster 16 main restart
sudo -u postgres pgbackrest --stanza=northstar stanza-create

sudo -u postgres psql -v ON_ERROR_STOP=1 -d postgres <<SQL
CREATE ROLE northstar_admin LOGIN SUPERUSER PASSWORD '${ADMIN_PASSWORD}';
CREATE DATABASE ${DB_NAME} OWNER northstar_admin;
SQL

export PYTHONPATH="${API_DIR}"
export APP_ENV=test
export DATABASE_URL="postgresql+psycopg://northstar_admin:${ADMIN_PASSWORD}@127.0.0.1:5432/${DB_NAME}"
"${PYTHON_BIN}" -m alembic -c "${API_DIR}/alembic.ini" upgrade head

sudo -u postgres psql -v ON_ERROR_STOP=1 -d "${DB_NAME}" <<SQL
CREATE ROLE northstar_app LOGIN PASSWORD '${APP_PASSWORD}'
  NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
GRANT CONNECT ON DATABASE ${DB_NAME} TO northstar_app;
GRANT USAGE ON SCHEMA public TO northstar_app;
GRANT SELECT ON tenants, sites, user_memberships, alembic_version TO northstar_app;
GRANT SELECT ON audit_events, evidence_source_versions, evidence_document_blobs TO northstar_app;
SQL

mkdir -p "${EVIDENCE_DIR}"
APP_ENV=test NORTHSTAR_TEST_ADMIN_DATABASE_URL="${DATABASE_URL}" \
  "${PYTHON_BIN}" "${API_DIR}/scripts/seed_m11_restore_verifier_fixture.py" \
  --evidence-dir "${EVIDENCE_DIR}"

# Ensure the latest fixture transaction is in an archived WAL segment before taking the backup.
sudo -u postgres psql -v ON_ERROR_STOP=1 -d postgres -c 'SELECT pg_switch_wal();'
sleep 3
sudo -u postgres pgbackrest --stanza=northstar check
sudo -u postgres pgbackrest --stanza=northstar --type=full backup
sudo -u postgres pgbackrest --stanza=northstar info

cat > /etc/northstar/api.env <<EOF
APP_ENV=test
DATABASE_URL=postgresql+psycopg://northstar_app:${APP_PASSWORD}@127.0.0.1:5432/${DB_NAME}
EVIDENCE_STORAGE_DIR=/var/lib/northstar/evidence
EOF
chmod 0600 /etc/northstar/api.env

# Exercise the same guarded restore script used for a customer target, but only on ephemeral CI data.
set +e
env APP_ENV=test CI=true \
  NORTHSTAR_API_DIR="${API_DIR}" \
  NORTHSTAR_PYTHON_BIN="${PYTHON_BIN}" \
  NORTHSTAR_API_ENV_FILE=/etc/northstar/api.env \
  EVIDENCE_STORAGE_DIR=/var/lib/northstar/evidence \
  bash "${ROOT}/deploy/linux/backup/restore_drill.sh" \
    --stanza=northstar \
    --target-dir=/var/lib/postgresql/drill_data \
    --port=5433 \
    --db-name="${DB_NAME}" \
    --db-user=northstar_app \
    --evidence-dir="${EVIDENCE_DIR}" \
    --tenant-id=northstar-ci-tenant \
    --tenant-id=northstar-ci-tenant-secondary 2>&1 | tee "${LOG_FILE}"
DRILL_STATUS=${PIPESTATUS[0]}
set -e

if [[ "${DRILL_STATUS}" -ne 0 ]]; then
  echo "Physical pgBackRest restore drill failed. See ${LOG_FILE}." >&2
  exit "${DRILL_STATUS}"
fi

ELAPSED=$(( $(date +%s) - STARTED_AT ))
printf '{"status":"passed","scope":"ephemeral_github_runner_only","restore_drill_elapsed_seconds":%s,"rto_target_seconds":3600,"target_host_rto_rpo":"not_measured"}\n' "${ELAPSED}" > "${SUMMARY_FILE}"
echo "Physical pgBackRest restore and two-tenant/evidence integrity checks passed on the disposable CI host in ${ELAPSED}s."
echo "This does not measure target-hospital hardware RTO/RPO."
