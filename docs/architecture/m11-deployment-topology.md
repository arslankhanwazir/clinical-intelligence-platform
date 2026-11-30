# NORTHSTAR Single-Site Production Deployment Topology

**Milestone:** M11 — Deployment Hardening, Recovery, Monitoring, FHIR R4 Integration and Operational Readiness  
**Target Topology:** On-premises or private cloud single-node dedicated Linux host  
**Design Philosophy:** Local-first, private network boundary, defense-in-depth

---

## 1. Physical & Logical Architecture

```mermaid
graph TD
    subgraph Client Network
        Browser["Clinician Browser (Desktop / Tablet)"]
        Prometheus["Prometheus Monitoring Server"]
    end

    subgraph Linux Production Host ["Dedicated Linux Server (/opt/northstar)"]
        subgraph Perimeter Gateway
            NGINX["NGINX 1.24+ Reverse Proxy<br/>Port 443 (TLS 1.2 / 1.3)<br/>HSTS, Security Headers, Rate Limiting"]
        end

        subgraph Application Services
            NextJS["Next.js Standalone Server<br/>Port 3000 (127.0.0.1)<br/>User: northstar-web (sandboxed)"]
            FastAPI["FastAPI API Backend<br/>Port 8000 (127.0.0.1)<br/>User: northstar-api (sandboxed)"]
        end

        subgraph Local Ingestion & Storage
            PG16[("PostgreSQL 16 Cluster<br/>Port 5432 (127.0.0.1)<br/>Row-Level Security (RLS)<br/>Tamper-Evident Audit Ledger")]
            EvidenceStore["Evidence PDF Repository<br/>/var/lib/northstar/evidence<br/>Immutable SHA-256 Manifests"]
            LocalOllama["Local Ollama Engine<br/>Port 11434 (127.0.0.1)<br/>Isolated Loopback AI Gateway"]
        end

        subgraph Backup & Recovery Subsystem
            pgBackRest["pgBackRest Daemon<br/>Continuous WAL Archiving<br/>Scheduled Full & Diff Timers<br/>/var/backups/northstar"]
        end
    end

    subgraph External Clinical Systems ["External Systems (Read-Only)"]
        EHR["Hospital EHR / LIS<br/>FHIR R4 Server (HTTPS)"]
    end

    Browser -->|HTTPS 443| NGINX
    Prometheus -->|HTTP 443 (Internal Header)| NGINX
    NGINX -->|Reverse Proxy /| NextJS
    NGINX -->|Reverse Proxy /api| FastAPI
    NGINX -.->|Loopback Only /metrics| FastAPI

    FastAPI -->|psycopg3 / RLS| PG16
    FastAPI -->|File I/O (SHA-256)| EvidenceStore
    FastAPI -->|Loopback HTTP| LocalOllama
    FastAPI -->|Read-Only HTTPS GET| EHR

    PG16 -->|Continuous WAL Push| pgBackRest
```

---

## 2. Network Boundaries & Port Isolation

| Component | Port | Network Interface | Access Rule |
| :--- | :--- | :--- | :--- |
| **NGINX (HTTPS)** | 443 | Public / Clinical LAN | Inbound HTTPS from authorized clinical workstations |
| **NGINX (HTTP)** | 80 | Public / Clinical LAN | Permanent 301 redirect to HTTPS |
| **Next.js Standalone** | 3000 | `127.0.0.1` (Loopback) | Reverse proxy from NGINX only |
| **FastAPI Backend** | 8000 | `127.0.0.1` (Loopback) | Reverse proxy from NGINX only |
| **PostgreSQL 16** | 5432 | `127.0.0.1` (Loopback) | Local socket / loopback connections from `northstar-api` |
| **Local Ollama** | 11434 | `127.0.0.1` (Loopback) | Internal AI gateway requests only |
| **Prometheus Metrics**| `/metrics` | `127.0.0.1` / Header | Blocked by NGINX from external public network |

---

## 3. Storage & Persistence Layout

```
/
├── opt/northstar/
│   ├── releases/           # Versioned, immutable application releases
│   │   ├── 1.0.0/
│   │   └── 1.1.0/
│   └── current -> ...      # Atomic symlink pointing to active release
├── etc/northstar/          # Environment configuration (0600 root:northstar)
│   ├── api.env
│   └── web.env
├── var/lib/northstar/
│   └── evidence/           # Clinical guideline PDFs and SHA-256 manifests
├── var/log/northstar/      # Application operational logs (Zero-PHI JSON)
└── var/backups/northstar/  # Dedicated physical backup repository (pgBackRest)
```

---

## 4. Failure Modes & Resilience Characteristics

1. **Database Outage:**
   - FastAPI `/health/ready` immediately returns `503 Service Unavailable`.
   - NGINX returns standard 502/503 without exposing backend connection strings or stack traces.
   - Point-in-time recovery can be initiated within `< 1 hour` using pgBackRest.
2. **Application Process Crash:**
   - Systemd automatically restarts `northstar-api` or `northstar-web` after 5 seconds (`Restart=always`, `RestartSec=5s`).
3. **Failed Upgrade:**
   - `release_deploy.sh` automatically detects health failure and switches the `/opt/northstar/current` symlink back to the previous release within seconds.
4. **Network Partition from Hospital EHR:**
   - Ingestion adapter fails closed with bounded 15-second timeout.
   - Local clinical rules and decision support continue functioning on cached and historical patient context without downtime.
