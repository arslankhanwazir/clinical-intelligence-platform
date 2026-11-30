# NORTHSTAR Monitoring, Observability & Zero-PHI Alerting Runbook

**Milestone:** M11 — Deployment Hardening, Recovery, Monitoring, FHIR R4 Integration and Operational Readiness  
**Metrics Standard:** Prometheus exposition format (`/metrics`)  
**Logging Policy:** Strict Zero-PHI Technical Allowlist (JSON structured)  
**Health Probes:** Dual `/health/live` and safe `/health/ready` endpoints

---

## 1. Zero-PHI Observability Policy

NORTHSTAR operates in sensitive clinical intelligence environments. In accordance with clinical privacy standards, logs and metrics must never contain Protected Health Information (PHI) or Personally Identifiable Information (PII).

### A. Logging Rules & Formatter
Logging is implemented via `services/api/app/core/logging.py` using `ZeroPHIJsonFormatter`.
- **Safe Event Allowlist:** Format strings and caller arguments (`record.args`) are completely suppressed. The logger resolves messages against a closed allowlist of known technical event identifiers (`SAFE_EVENT_IDENTIFIERS`).
- **Exception Sanitization:** Raw exception messages, arguments, and tracebacks are never serialized; only the exception class name (`error_type`) is recorded.
- **NGINX Access Logging:** Configured with `northstar_safe_zero_phi` format in `deploy/linux/nginx/northstar.conf`. Emits only timestamp, HTTP method, status code and request duration. It deliberately excludes the URI/path (which may contain patient IDs), client address, all client-supplied headers, referer, query strings and request bodies.
- **Prohibited Data:** The logger automatically suppresses all patient names, dates of birth, MRNs, clinical notes, LLM prompts, model completions, tokens, and raw database query text.

### B. Low-Cardinality Metric Labels
Metric collection (`services/api/app/core/metrics.py`) strictly enforces low-cardinality route templates:
- Unmatched paths with IDs or tokens (e.g. `/api/v1/patients/SYNTH-P-1042`) are automatically parameterized to `/api/v1/patients/{id}` before entering Prometheus label values.
- No patient IDs, user names, or clinical terms may appear in Prometheus metric labels.
- Truthful state reporting: `northstar_db_connected`, `northstar_audit_chain_valid`, and `northstar_backup_last_status` gauges report `1` for verified healthy/valid, `0` for failed/tampered, and `-1` for unverified/unknown.
- Latency exposition: provides `northstar_http_request_duration_seconds` histogram buckets, sum, and count per method and route template.

---

## 2. Health & Readiness Probes

### A. Liveness Probe (`/health/live`)
- **Route:** `GET /health/live`
- **Purpose:** Verifies that the FastAPI process is alive and accepting connections.
- **Response:** `200 OK` with `{"status": "alive"}`.

### B. Readiness Probe (`/health/ready`)
- **Route:** `GET /health/ready`
- **Purpose:** Verifies that the application is ready to process clinical requests (database connectivity check).
- **Healthy Response:** `200 OK` with service status and `database: reachable`.
- **Failure Response:** `503 Service Unavailable` with `{"detail": "Core dependency unavailable"}`.
- **Security Rule:** Database error messages, connection strings, credentials and host addresses are never returned to the caller.

---

## 3. Prometheus Metric Endpoints & Network Access

### A. Route & Access Control
- **Endpoint:** `GET /metrics`
- **API Access Control:** The application accepts loopback requests or a configured internal monitoring header (`X-Internal-Monitoring`).
- **NGINX Enforcement:** The supplied NGINX configuration restricts `/metrics` to loopback only and denies other network clients:
```nginx
location = /metrics {
    allow 127.0.0.1;
    allow ::1;
    deny all;
    proxy_pass http://api_backend/metrics;
}
```

### B. Exported Core Metrics
| Metric | Type | Description |
| :--- | :--- | :--- |
| `northstar_http_requests_total` | Counter | HTTP requests by method, normalized route template and status |
| `northstar_http_request_duration_seconds` | Histogram | Observed request duration samples by method and normalized route template |
| `northstar_db_connected` | Gauge | Database reachability: 1 healthy, 0 failed, -1 unverified |
| `northstar_audit_chain_valid` | Gauge | Audit-chain verification: 1 valid, 0 failed, -1 unverified |
| `northstar_backup_last_status` | Gauge | Last recorded physical backup result: 1 success, 0 failed/stale, -1 unverified |

---

## 4. Alerting Rules & Operational Thresholds

The following alert conditions should be configured in Prometheus Alertmanager or site monitoring systems:

### 1. Database Unhealthy (`NorthstarDatabaseDown`)
- **Condition:** `http_status{route="/health/ready"} == 503` for > 1 minute.
- **Severity:** Critical (P1)
- **Action:** Inspect PostgreSQL cluster status and connection pools using `systemctl status postgresql`.

### 2. High Error Rate (`NorthstarHighErrorRate`)
- **Condition:** Rate of HTTP 5xx responses > 1% over 5 minutes.
- **Severity:** Warning / High (P2)
- **Action:** Inspect API journal logs (`journalctl -u northstar-api -n 100`).

### 3. Backup Failure (`NorthstarBackupStale`)
- **Condition:** `northstar_backup_last_status` is 0 (failed/stale), or `/var/lib/northstar/backup/last_backup_status.json` has no recent successful numeric completion timestamp within 26 hours.
- **Severity:** High (P2)
- **Action:** Check `systemctl status northstar-backup-full.service northstar-backup-diff.service northstar-backup-verify.service`, inspect the status file, and review pgBackRest logs.

### 4. Audit Chain Discontinuity (`NorthstarAuditTamperAlert`)
- **Condition:** `scripts/verify_audit_chain.py` exits with non-zero status.
- **Severity:** Critical (P1)
- **Action:** Immediately freeze write operations, isolate database replica, and conduct forensic audit.
