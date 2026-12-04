from __future__ import annotations

from pathlib import Path
import re


REPO_ROOT = Path(__file__).resolve().parents[3]
DEPLOY_DIR = REPO_ROOT / "deploy" / "linux"


def test_systemd_service_hardening_directives():
    api_service = (DEPLOY_DIR / "systemd" / "northstar-api.service").read_text(encoding="utf-8")
    web_service = (DEPLOY_DIR / "systemd" / "northstar-web.service").read_text(encoding="utf-8")

    required_directives = (
        "NoNewPrivileges=yes",
        "ProtectSystem=strict",
        "ProtectHome=yes",
        "PrivateTmp=yes",
        "ProtectKernelTunables=yes",
        "ProtectControlGroups=yes",
        "RestrictSUIDSGID=yes",
        "LockPersonality=yes",
        "CapabilityBoundingSet=",
        "RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX",
    )

    for directive in required_directives:
        assert directive in api_service, f"northstar-api.service missing {directive}"
        assert directive in web_service, f"northstar-web.service missing {directive}"

    # Verify dedicated system users
    assert "User=northstar-api" in api_service
    assert "User=northstar-web" in web_service
    # Verify loopback binds
    assert "127.0.0.1" in api_service
    assert "127.0.0.1" in web_service


def test_nginx_configuration_hardening_and_endpoints():
    nginx_conf = (DEPLOY_DIR / "nginx" / "northstar.conf").read_text(encoding="utf-8")

    assert "ssl_protocols TLSv1.2 TLSv1.3;" in nginx_conf
    assert "Strict-Transport-Security" in nginx_conf
    assert 'X-Content-Type-Options "nosniff"' in nginx_conf
    assert 'X-Frame-Options "DENY"' in nginx_conf
    assert 'Referrer-Policy "strict-origin-when-cross-origin"' in nginx_conf
    assert "client_max_body_size 25M;" in nginx_conf

    # Internal metrics blocked from public network
    assert "location = /metrics {" in nginx_conf
    assert "allow 127.0.0.1;" in nginx_conf
    assert "deny all;" in nginx_conf

    # Verify loopback upstreams
    assert "127.0.0.1:8000" in nginx_conf
    assert "127.0.0.1:3000" in nginx_conf

    # Safe Zero-PHI access logging
    assert "log_format northstar_safe_zero_phi escape=json" in nginx_conf
    assert "access_log /var/log/nginx/northstar_access.log northstar_safe_zero_phi;" in nginx_conf

    # Verify log_format definition itself does not interpolate sensitive NGINX variables
    log_format_start = nginx_conf.find("log_format northstar_safe_zero_phi")
    log_format_end = nginx_conf.find(";", log_format_start)
    log_format_body = nginx_conf[log_format_start:log_format_end]

    assert "$query_string" not in log_format_body
    assert "$args" not in log_format_body
    assert "$http_referer" not in log_format_body
    assert "$http_authorization" not in log_format_body
    assert "$http_x_request_id" not in log_format_body
    assert "$request " not in log_format_body
    # URI paths and client-supplied headers can contain identifiers.
    assert "$uri" not in log_format_body
    assert "$remote_addr" not in log_format_body


def test_linux_provisioning_creates_systemd_service_groups():
    setup_script = (DEPLOY_DIR / "scripts" / "setup_linux_env.sh").read_text(encoding="utf-8")

    assert "ensure_group northstar" in setup_script
    assert "ensure_group northstar-api" in setup_script
    assert "ensure_group northstar-web" in setup_script
    assert "--gid northstar-api --groups northstar" in setup_script
    assert "--gid northstar-web --groups northstar" in setup_script


def test_production_config_templates_conform_to_security_contracts():
    api_template = (DEPLOY_DIR / "config" / ".env.api.example").read_text(encoding="utf-8")
    web_template = (DEPLOY_DIR / "config" / ".env.web.example").read_text(encoding="utf-8")

    assert "APP_ENV=production" in api_template
    assert "AI_GATEWAY_ENABLED=false" in api_template
    assert "postgresql+psycopg://" in api_template
    assert "OIDC_ISSUER=" in api_template
    assert "EVIDENCE_STORAGE_DIR=/var/lib/northstar/evidence" in api_template

    assert "NODE_ENV=production" in web_template
    assert "127.0.0.1" in web_template


def test_no_hardcoded_secrets_in_deployment_package():
    secret_patterns = (
        re.compile(r"-----BEGIN (RSA|EC|OPENSSH|PRIVATE) KEY-----"),
        re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),  # JWT
    )

    for file_path in DEPLOY_DIR.rglob("*"):
        if file_path.is_file():
            content = file_path.read_text(encoding="utf-8", errors="ignore")
            for pattern in secret_patterns:
                assert not pattern.search(content), f"Potential secret found in {file_path}"


def test_release_scripts_structure_and_safety():
    deploy_script = (DEPLOY_DIR / "release" / "release_deploy.sh").read_text(encoding="utf-8")
    rollback_script = (DEPLOY_DIR / "release" / "release_rollback.sh").read_text(encoding="utf-8")

    assert "set -euo pipefail" in deploy_script
    assert "set -euo pipefail" in rollback_script

    # Atomic symlink switch
    assert "ln -sfn" in deploy_script
    assert "mv -Tf" in deploy_script
    assert "ln -sfn" in rollback_script
    assert "mv -Tf" in rollback_script

    # Pre-migration backup check in deploy script
    assert "BACKUP_REPO" in deploy_script
    assert "backup_create.sh" in deploy_script or "pgbackrest" in deploy_script

    # Health check verification
    assert "/health/ready" in deploy_script
    assert "/health/ready" in rollback_script

    # Schema warning
    assert "Database schema migrations were NOT automatically reversed" in deploy_script
    assert "NOTICE REGARDING DATABASE SCHEMA" in rollback_script
