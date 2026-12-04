#!/usr/bin/env bash
# NORTHSTAR Clinical Intelligence Platform - Linux Environment Provisioning Script
# Target: Ubuntu 24.04 LTS / Rocky Linux 9
# Idempotent script for user creation and least-privilege directory hierarchy.

set -euo pipefail

echo "=== Provisioning NORTHSTAR Linux Host Environment ==="

if [[ $EUID -ne 0 ]]; then
   echo "ERROR: This script must be run as root (or with sudo)." >&2
   exit 1
fi

# 1. Create the groups referenced by systemd and the shared backup-read group.
ensure_group() {
    local group_name="$1"
    if ! getent group "$group_name" >/dev/null 2>&1; then
        groupadd --system "$group_name"
    fi
}

ensure_group northstar
ensure_group northstar-api
ensure_group northstar-web

# Dedicated service users have matching primary groups and shared northstar membership.
if ! id -u northstar-api >/dev/null 2>&1; then
    echo "Creating system user 'northstar-api'..."
    useradd --system --no-create-home --gid northstar-api --groups northstar --shell /usr/sbin/nologin northstar-api
else
    usermod --gid northstar-api --append --groups northstar northstar-api
fi

if ! id -u northstar-web >/dev/null 2>&1; then
    echo "Creating system user 'northstar-web'..."
    useradd --system --no-create-home --gid northstar-web --groups northstar --shell /usr/sbin/nologin northstar-web
else
    usermod --gid northstar-web --append --groups northstar northstar-web
fi

# 2. Establish directory hierarchy
echo "Setting up secure directory hierarchy..."
mkdir -p /opt/northstar/releases
mkdir -p /etc/northstar/tls
mkdir -p /var/lib/northstar/evidence
mkdir -p /var/lib/northstar/backup/pgbackrest
mkdir -p /run/northstar-backup
mkdir -p /var/log/northstar/api
mkdir -p /var/log/northstar/web
mkdir -p /var/log/northstar/backup

# Parent path is traversable; sensitive subdirectories carry their own restrictive permissions.
chown root:root /var/lib/northstar
chmod 0755 /var/lib/northstar

# 3. Apply least-privilege POSIX ownership and permissions
chown -R root:root /opt/northstar
chmod 0755 /opt/northstar
chmod 0755 /opt/northstar/releases

# The parent directory is traversable; each environment file is individually restricted.
chown root:root /etc/northstar
chmod 0755 /etc/northstar

if [[ -f /etc/northstar/api.env ]]; then
    chown root:northstar-api /etc/northstar/api.env
    chmod 0640 /etc/northstar/api.env
fi
if [[ -f /etc/northstar/web.env ]]; then
    chown root:northstar-web /etc/northstar/web.env
    chmod 0640 /etc/northstar/web.env
fi
if [[ -f /etc/northstar/backup.env ]]; then
    chown root:postgres /etc/northstar/backup.env
    chmod 0640 /etc/northstar/backup.env
fi

chown -R root:root /etc/northstar/tls
chmod 0700 /etc/northstar/tls

chown -R northstar-api:northstar-api /var/lib/northstar/evidence
chmod 0700 /var/lib/northstar/evidence

# Backup repository & runtime lock ownership (PostgreSQL service account)
chown -R postgres:northstar /var/lib/northstar/backup
chmod 0750 /var/lib/northstar/backup
chown -R postgres:postgres /var/lib/northstar/backup/pgbackrest
chmod 0700 /var/lib/northstar/backup/pgbackrest

chown -R postgres:postgres /run/northstar-backup
chmod 0755 /run/northstar-backup

chown -R postgres:postgres /var/log/northstar/backup
chmod 0750 /var/log/northstar/backup

chown -R northstar-api:northstar-api /var/log/northstar/api
chmod 0700 /var/log/northstar/api

chown -R northstar-web:northstar-web /var/log/northstar/web
chmod 0700 /var/log/northstar/web

echo "Environment provisioning completed successfully."
