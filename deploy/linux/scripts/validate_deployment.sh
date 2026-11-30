#!/usr/bin/env bash
# NORTHSTAR Clinical Intelligence Platform - Deployment Configuration Validator
# Validates systemd unit files, NGINX configuration, and environment templates.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEPLOY_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

echo "=== Validating NORTHSTAR Linux Deployment Package ==="

# 1. Validate Systemd Service Definitions
echo "[1/4] Checking systemd service hardening directives..."
for service in "${DEPLOY_DIR}/systemd/"*.service; do
    echo "  Checking $(basename "$service")..."
    # Check for required isolation directives
    grep -q "NoNewPrivileges=yes" "$service" || { echo "ERROR: Missing NoNewPrivileges in $service" >&2; exit 1; }
    grep -q "ProtectSystem=strict" "$service" || { echo "ERROR: Missing ProtectSystem in $service" >&2; exit 1; }
    grep -q "ProtectHome=yes" "$service" || { echo "ERROR: Missing ProtectHome in $service" >&2; exit 1; }
    grep -q "PrivateTmp=yes" "$service" || { echo "ERROR: Missing PrivateTmp in $service" >&2; exit 1; }
    grep -q "ProtectKernelTunables=yes" "$service" || { echo "ERROR: Missing ProtectKernelTunables in $service" >&2; exit 1; }
    grep -q "ProtectControlGroups=yes" "$service" || { echo "ERROR: Missing ProtectControlGroups in $service" >&2; exit 1; }
    grep -q "RestrictSUIDSGID=yes" "$service" || { echo "ERROR: Missing RestrictSUIDSGID in $service" >&2; exit 1; }
    grep -q "LockPersonality=yes" "$service" || { echo "ERROR: Missing LockPersonality in $service" >&2; exit 1; }
done
echo "  ✓ All systemd service hardening directives verified."

# 2. Validate NGINX Configuration Directives
echo "[2/4] Checking NGINX configuration rules..."
NGINX_CONF="${DEPLOY_DIR}/nginx/northstar.conf"
grep -q "ssl_protocols TLSv1.2 TLSv1.3;" "$NGINX_CONF" || { echo "ERROR: Missing TLS 1.2/1.3 in NGINX config" >&2; exit 1; }
grep -q "Strict-Transport-Security" "$NGINX_CONF" || { echo "ERROR: Missing HSTS in NGINX config" >&2; exit 1; }
grep -q "X-Content-Type-Options \"nosniff\"" "$NGINX_CONF" || { echo "ERROR: Missing nosniff in NGINX config" >&2; exit 1; }
grep -q "location = /metrics {" "$NGINX_CONF" || { echo "ERROR: Missing metrics access restriction" >&2; exit 1; }
grep -q "deny all;" "$NGINX_CONF" || { echo "ERROR: Missing metrics deny all rule" >&2; exit 1; }
echo "  ✓ NGINX security rules verified."

# 3. Validate Environment Templates
echo "[3/4] Checking environment configuration templates..."
API_ENV="${DEPLOY_DIR}/config/.env.api.example"
WEB_ENV="${DEPLOY_DIR}/config/.env.web.example"
grep -q "APP_ENV=production" "$API_ENV" || { echo "ERROR: Missing APP_ENV in API config template" >&2; exit 1; }
grep -q "AI_GATEWAY_ENABLED=false" "$API_ENV" || { echo "ERROR: Production API config template must disable AI gateway" >&2; exit 1; }
grep -q "postgresql+psycopg://" "$API_ENV" || { echo "ERROR: Production API must specify postgresql+psycopg://" >&2; exit 1; }
grep -q "NODE_ENV=production" "$WEB_ENV" || { echo "ERROR: Missing NODE_ENV in Web config template" >&2; exit 1; }
grep -q "127.0.0.1" "$WEB_ENV" || { echo "ERROR: Web template must bind internal loopback URL" >&2; exit 1; }
echo "  ✓ Environment templates verified."

# 4. Check for Hardcoded Secrets
echo "[4/4] Checking for hardcoded secrets or credentials in deployment files..."
if grep -riE "(password|secret|private_key|token)[ =:][^$\n]*[A-Za-z0-9]{16,}" "${DEPLOY_DIR}" | grep -v "CUSTOMER_GENERATED_PASSWORD" | grep -v "example"; then
    echo "ERROR: Potential hardcoded secret found in deployment package!" >&2
    exit 1
fi
echo "  ✓ No hardcoded secrets found."

echo "All deployment package validation checks passed successfully."
