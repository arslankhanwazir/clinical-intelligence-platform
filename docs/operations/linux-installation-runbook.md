# NORTHSTAR Single-Site Linux Installation & Operational Runbook

**Milestone:** M11 — Deployment Hardening, Recovery, Monitoring, FHIR R4 Integration and Operational Readiness  
**Target Operating System:** Ubuntu 24.04 LTS / Debian 12 Bookworm  
**Architecture:** Single-site dedicated bare-metal or private virtual machine  
**Security Boundary:** Local-first, private network, Zero-PHI logging, strict systemd sandboxing

---

## 1. System Requirements & Hardware Sizing

### A. Sizing Baseline Assumptions
The following hardware specifications are baseline engineering models designed for a medium clinical clinic site (10–25 concurrent clinicians, ~50,000 synthetic patient records, local deterministic rule evaluation). Sizing under production clinical workloads must be confirmed using the empirical benchmark procedure described below.

| Tier | vCPU | RAM | Storage (NVMe) | Workload Profile |
| :--- | :--- | :--- | :--- | :--- |
| **Minimum / Evaluation** | 4 cores | 16 GB | 100 GB | Pilot testing, synthetic validation, staging |
| **Standard Clinic Site** | 8 cores | 32 GB | 250 GB | 10–25 concurrent clinicians, continuous WAL archiving |
| **High-Volume Clinic** | 16 cores | 64 GB | 500 GB+ | 25–50 concurrent clinicians, frequent PDF evidence OCR |

### B. Empirical Hardware Benchmark Procedure
Before deploying into institutional clinical facilities:
1. Run the synthetic load generator (`python services/api/demo/run_synthetic_load.py` or JMeter harness) simulating peak concurrent chart opens.
2. Measure p95 and p99 response latencies on `/health/ready` and encounter retrieval endpoints.
3. Verify that CPU utilization remains below 70% and memory headroom exceeds 30% under full concurrent load.
4. Verify NVMe write IOPS during simultaneous WAL archiving and evidence manifest hashing.

---

## 2. Directory Hierarchy & Dedicated Service Users

NORTHSTAR enforces strict least-privilege system isolation. The backend API and frontend Next.js server run under separate unprivileged system users with no interactive shell (`/sbin/nologin`).

### A. Dedicated User & Group Creation
```bash
sudo groupadd --system northstar
sudo groupadd --system northstar-api
sudo groupadd --system northstar-web
sudo useradd --system --no-create-home --gid northstar-api --groups northstar --shell /sbin/nologin northstar-api
sudo useradd --system --no-create-home --gid northstar-web --groups northstar --shell /sbin/nologin northstar-web
```

### B. Filesystem Structure
```
/opt/northstar/
├── releases/
│   └── <version>/          # Immutable versioned releases
│       ├── services/api/
│       └── web/
└── current -> releases/<v>  # Atomic symbolic link to active release

/etc/northstar/
├── api.env                 # Backend environment variables (chmod 0600 northstar-api)
└── web.env                 # Frontend environment variables (chmod 0600 northstar-web)

/var/lib/northstar/
├── evidence/               # Evidence document PDF repository and SHA-256 manifests
├── backup/                 # Dedicated physical backup repository (chown postgres:northstar 0750)
│   ├── pgbackrest/         # Encrypted pgBackRest repository (chown postgres:postgres 0700)
│   └── last_backup_status.json # Status file consumed by monitoring (postgres:northstar, 0640)
└── ...

/run/northstar-backup/      # Systemd managed runtime lock directory (chown postgres:postgres 0755)
/var/log/northstar/         # Application log sinks (JSON structured, Zero-PHI)
```

Run initialization:
```bash
sudo mkdir -p /opt/northstar/releases /etc/northstar /var/lib/northstar/evidence /var/lib/northstar/backup/pgbackrest /var/log/northstar/api /var/log/northstar/web /var/log/northstar/backup /run/northstar-backup
sudo chown -R northstar-api:northstar /var/lib/northstar/evidence /var/log/northstar/api
sudo chown -R northstar-web:northstar /var/log/northstar/web
sudo chown -R postgres:northstar /var/lib/northstar/backup /var/log/northstar/backup
sudo chown -R postgres:postgres /var/lib/northstar/backup/pgbackrest /run/northstar-backup
sudo chmod 0750 /var/lib/northstar /var/lib/northstar/backup /var/log/northstar
sudo chmod 0700 /var/lib/northstar/backup/pgbackrest
sudo chmod 0750 /var/log/northstar/backup
sudo chmod 0755 /run/northstar-backup
```

---

## 3. Database & pgBackRest Preparation

NORTHSTAR requires PostgreSQL 16 with Row-Level Security (RLS) and WAL archiving enabled.

### A. PostgreSQL 16 Installation
```bash
sudo apt-get update
sudo apt-get install -y postgresql-16 postgresql-client-16 pgbackrest
```

### B. Cluster Configuration (`/etc/postgresql/16/main/postgresql.conf`)
Ensure continuous WAL archiving is configured for Point-in-Time Recovery (PITR):
```ini
archive_mode = on
archive_command = 'pgbackrest --stanza=northstar archive-push %p'
max_wal_senders = 3
wal_level = replica
```

### C. Database and Role Creation
```bash
sudo -u postgres psql <<EOF
CREATE DATABASE northstar_production;
CREATE USER northstar_app WITH ENCRYPTED PASSWORD 'REPLACE_WITH_STRONG_PASSWORD';
GRANT CONNECT ON DATABASE northstar_production TO northstar_app;
EOF
```

---

## 4. Application Installation & Standalone Build

### A. Python API Virtual Environment
```bash
cd /opt/northstar/releases/<version>/services/api
python3.13 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements-dev.txt
alembic upgrade head
```

### B. Next.js Standalone Package
```bash
cd /opt/northstar/releases/<version>/web
npm ci
npm run build
# The standalone server is located at:
# /opt/northstar/releases/<version>/web/.next/standalone/server.js
```

---

## 5. Systemd Service Deployment

Copy hardened service and timer definitions:
```bash
sudo cp deploy/linux/systemd/northstar-api.service /etc/systemd/system/
sudo cp deploy/linux/systemd/northstar-web.service /etc/systemd/system/
sudo cp deploy/linux/systemd/northstar-backup-*.service /etc/systemd/system/
sudo cp deploy/linux/systemd/northstar-backup-*.timer /etc/systemd/system/

sudo systemctl daemon-reload
sudo systemctl enable --now northstar-api.service
sudo systemctl enable --now northstar-web.service
sudo systemctl enable --now northstar-backup-full.timer
sudo systemctl enable --now northstar-backup-diff.timer
sudo systemctl enable --now northstar-backup-verify.timer
```

---

## 6. NGINX Reverse-Proxy & TLS Configuration

NORTHSTAR enforces TLS 1.2/1.3 with strict transport security, secure content headers, and public-network blocking of internal metrics.

```bash
sudo cp deploy/linux/nginx/northstar.conf /etc/nginx/sites-available/northstar.conf
sudo ln -s /etc/nginx/sites-available/northstar.conf /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

---

## 7. Post-Installation Verification

Execute the automated deployment validation suite:
```bash
sudo /opt/northstar/current/deploy/linux/scripts/validate_deployment.sh
```

Verify service readiness without leaking database credentials:
```bash
curl -i http://127.0.0.1:8000/health/ready
```
Expected output:
```http
HTTP/1.1 200 OK
Content-Type: application/json

{"status":"ready"}
```
