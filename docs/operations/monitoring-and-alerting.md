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
- **NGINX Access Logging:** Configured with `northstar_safe_zero_phi` format in `deploy/linux/nginx/northstar.conf`. Emits structured JSON containing `$uri` (path only), `$request_method`, `$status`, `$request_time`, and `$http_x_request_id`. Strictly excludes `$request`, `$query_string`, `$args`, `$http_referer`, and `$http_authorization`.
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
- **Response:** `200 OK` with `{"status": "live"}`.

### B. Readiness Probe (`/health/ready`)
- **Route:** `GET /health/ready`
- **Purpose:** Verifies that the application is ready to process clinical requests (database connectivity check).
- **Security Rule:** If database connectivity fails, the endpoint returns `503 Service Unavailable` with `{"status": "unready"}`. Under no circumstances are database error messages, connection strings, or host addresses leaked in the response.

---

## 3. Prometheus Metric Endpoints & Network Access

### A. Route & Access Control
- **Endpoint:** `GET /metrics`
- **Access Control:** Restricted strictly to loopback (`127.0.0.1`) or requests bearing the internal trusted header `X-Internal-Metrics-Key`.
- **NGINX Enforcement:** `deploy/linux/nginx/northstar.conf` explicitly blocks public network access to `/metrics`:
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
| `northstar_http_requests_total` | Counter | Total HTTP requests by method, route template, and status |
| `northstar_http_request_duration_seconds` | Histogram | Request latency distributions across endpoints |
| `northstar_audit_events_recorded_total` | Counter | Number of tamper-evident audit ledger writes |
| `northstar_fhir_requests_total` | Counter | Total read-only FHIR ingestion calls by resource & status |
| `northstar_fhir_request_duration_seconds` | Histogram | Ingestion adapter network latency |
| `northstar_db_connections_active` | Gauge | Active PostgreSQL connections in connection pool |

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
- **Condition:** No successful backup recorded in `/var/backups/northstar` within 26 hours.
- **Severity:** High (P2)
- **Action:** Check `systemctl status northstar-backup-verify.service` and pgBackRest logs.

### 4. Audit Chain Discontinuity (`NorthstarAuditTamperAlert`)
- **Condition:** `scripts/verify_audit_chain.py` exits with non-zero status.
- **Severity:** Critical (P1)
- **Action:** Immediately freeze write operations, isolate database replica, and conduct forensic audit.
