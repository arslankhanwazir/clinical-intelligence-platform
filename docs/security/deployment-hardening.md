# NORTHSTAR Deployment Security Hardening Specification

**Milestone:** M11 — Deployment Hardening, Recovery, Monitoring, FHIR R4 Integration and Operational Readiness  
**Target Architecture:** Linux Single-Site Hardened Deployment  
**Standard Compliance:** Defense-in-depth, Principle of Least Privilege, Zero-Trust Credential Handling

---

## 1. Systemd Process Sandboxing

NORTHSTAR isolates application processes from the underlying host kernel using standard Linux namespaces and systemd security directives. Both `northstar-api.service` and `northstar-web.service` enforce:

```ini
# Process Privilege & User Isolation
User=northstar-api
Group=northstar-api
NoNewPrivileges=yes
CapabilityBoundingSet=

# Filesystem Isolation
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
ReadOnlyPaths=/opt/northstar /etc/northstar
ReadWritePaths=/var/lib/northstar /var/log/northstar

# Kernel & System Hardening
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictSUIDSGID=yes
LockPersonality=yes
MemoryDenyWriteExecute=no
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
```

### Directives Analysis
- **`NoNewPrivileges=yes`:** Prevents processes or children from gaining new privileges via `setuid` or `setgid` binaries.
- **`ProtectSystem=strict`:** Mounts the entire OS filesystem (`/usr`, `/boot`, `/etc`) read-only for the process, allowing writes strictly to explicitly allowlisted paths (`/var/lib/northstar`, `/var/log/northstar`).
- **`CapabilityBoundingSet=`:** Strips all Linux capabilities (e.g. `CAP_SYS_ADMIN`, `CAP_NET_RAW`), reducing privilege escalation avenues to zero.
- **`RestrictAddressFamilies=`:** Disallows raw sockets and packet capture; permits only IPv4, IPv6, and Unix domain sockets.

---

## 2. NGINX Reverse-Proxy & Transport Hardening

NGINX serves as the single TLS termination and reverse-proxy gateway. Direct external access to the loopback ports (`8000` and `3000`) is prohibited.

### A. TLS Transport Security
- **Protocols:** Strictly TLS 1.2 and TLS 1.3 (`ssl_protocols TLSv1.2 TLSv1.3;`).
- **Ciphers:** High-strength forward-secret cipher suites only.
- **HSTS:** Strict Transport Security with 1-year max age and preload (`max-age=31536000; includeSubDomains; preload`).

### B. HTTP Response Headers
Every response emitted through NGINX includes strict security headers:
- `X-Content-Type-Options "nosniff"`: Disables MIME sniffing.
- `X-Frame-Options "DENY"`: Prevents clickjacking and iframe embedding.
- `Referrer-Policy "strict-origin-when-cross-origin"`: Protects internal routing metadata.
- `Permissions-Policy "camera=(), microphone=(), geolocation=()"`: Restricts device hardware access.

### C. Perimeter Route Protection
Internal operational routes are blocked from external access:
```nginx
location = /metrics {
    allow 127.0.0.1;
    allow ::1;
    deny all;
    proxy_pass http://api_backend/metrics;
}
```

---

## 3. Secret Management & Credential Minimization

1. **Zero Hardcoded Secrets:** No secrets, passwords, private keys, or API tokens are checked into git.
2. **Dedicated Environment Files:** Configuration is stored in `/etc/northstar/api.env` (`root:northstar-api`, mode 0640) and `/etc/northstar/web.env` (`root:northstar-web`, mode 0640). The separate backup passphrase file `/etc/northstar/backup.env` is owned by `root:postgres`, mode 0640, and readable only by root and the PostgreSQL service group.
3. **Frontend Omission:** Client-side Next.js code never receives database connection strings, service account tokens, or internal keys.
4. **Health Probe Safety:** Database connection failures return `503 Service Unavailable` with `{"detail": "Core dependency unavailable"}` without leaking tracebacks, usernames, or database hostnames.

---

## 4. Tamper-Evident Audit Ledger Verification

Audit logs in NORTHSTAR use cryptographic SHA-256 hash chaining to provide tamper-evidence.

### A. Verification Engine
The verifier (`services/api/app/audit/verifier.py`) operates within standard tenant session boundaries and Row-Level Security policies. It does **not** require database superuser credentials (`BYPASSRLS`).

### B. Running Verification
```bash
cd /opt/northstar/current/services/api
# Obtain the tenant ID from the authorized institutional tenant registry.
python scripts/verify_audit_chain.py --tenant-id "$TENANT_ID"
```

A tenant-scoped database role cannot enumerate all tenant identifiers under forced RLS. Supply one authorized tenant ID per invocation; the verifier sets the transaction-local tenant context before reading that tenant's audit events.

The script computes:
$H_i = \text{SHA256}(H_{i-1} \parallel \text{canonical\_json}(E_i))$
If any row was inserted, deleted, modified, or reordered out of band, the verification reports the chain failure.
