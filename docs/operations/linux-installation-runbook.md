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
├── api.env                 # Backend environment (root:northstar-api, mode 0640)
├── web.env                 # Frontend environment (root:northstar-web, mode 0640)
└── backup.env              # pgBackRest encryption passphrase (root:postgres, mode 0640)

/var/lib/northstar/
├── evidence/               # Evidence document PDF repository and SHA-256 manifests
├── backup/                 # Dedicated physical backup repository (chown postgres:northstar 0750)
│   ├── pgbackrest/         # Encrypted pgBackRest repository (chown postgres:postgres 0700)
│   └── last_backup_status.json # Status file consumed by monitoring (postgres:postgres, 0644)
└── ...

/run/northstar-backup/      # Systemd managed runtime lock directory (chown postgres:postgres 0755)
/var/log/northstar/         # Application log sinks (JSON structured, Zero-PHI)
```

Run initialization as root (after PostgreSQL is installed so the `postgres` account exists):
```bash
sudo deploy/linux/scripts/setup_linux_env.sh
```

The script creates the service users, groups, directories and initial ownership. Then install the environment templates locally:
```bash
sudo install -o root -g northstar-api -m 0640 \
  deploy/linux/config/.env.api.example /etc/northstar/api.env
sudo install -o root -g northstar-web -m 0640 \
  deploy/linux/config/.env.web.example /etc/northstar/web.env
sudo install -o root -g postgres -m 0640 \
  deploy/linux/config/backup.env.example /etc/northstar/backup.env
sudoedit /etc/northstar/api.env
sudoedit /etc/northstar/web.env
sudoedit /etc/northstar/backup.env
sudo deploy/linux/scripts/setup_linux_env.sh
```
Replace all `REPLACE_` placeholders with institution-approved values before enabling services. Production startup intentionally fails until the database URL, OIDC issuer/JWKS/audience, and privileged MFA ACR allow-list are valid. Never commit the edited files or copy real credentials into source control.

The backup status file is technical metadata only (`postgres:postgres`, mode 0644); its parent directory is group-traversable by the API's `northstar` group.

---

## 3. Database & pgBackRest Preparation

NORTHSTAR requires PostgreSQL 16 with Row-Level Security (RLS) and WAL archiving enabled.

### A. PostgreSQL 16 Installation
```bash
sudo apt-get update
sudo apt-get install -y postgresql-16 postgresql-client-16 pgbackrest
```

### B. Configure pgBackRest encryption credentials

Copy the template after PostgreSQL is installed, then replace the placeholder using a secret generated on the Linux host. Do not commit the real value or paste it into chat:

```bash
sudo install -o root -g postgres -m 0640 \
  deploy/linux/config/backup.env.example /etc/northstar/backup.env
sudoedit /etc/northstar/backup.env
```

Generate a passphrase locally with `openssl rand -hex 32` and set it as `PGBACKREST_REPO1_CIPHER_PASS`. The setup script configures the parent directory for traversal and restricts this file to root and the PostgreSQL service group.

### C. Cluster Configuration (`/etc/postgresql/16/main/postgresql.conf`)

Ensure continuous WAL archiving runs with the same encryption environment used by pgBackRest:

```ini
archive_mode = on
archive_command = 'set -a; . /etc/northstar/backup.env; set +a; exec pgbackrest --stanza=northstar archive-push %p'
max_wal_senders = 3
wal_level = replica
```

The archive command sources the passphrase for each WAL push; it does not rely on an interactive shell or a manually inherited environment.

### D. Database and Role Creation
```bash
sudo -u postgres psql <<EOF
CREATE DATABASE northstar_production;
CREATE USER northstar_app WITH ENCRYPTED PASSWORD 'REPLACE_WITH_STRONG_PASSWORD';
GRANT CONNECT ON DATABASE northstar_production TO northstar_app;
EOF
```

### E. Install pgBackRest configuration and initialize the stanza

Install the repository configuration that matches the PostgreSQL cluster and encrypted backup path:

```bash
sudo install -d -o postgres -g postgres -m 0750 /etc/pgbackrest
sudo install -o postgres -g postgres -m 0640 \
  deploy/linux/backup/pgbackrest.conf /etc/pgbackrest/pgbackrest.conf
sudo systemctl restart postgresql

sudo -u postgres bash -c 'set -a; source /etc/northstar/backup.env; set +a; pgbackrest --stanza=northstar stanza-create'
```

### F. Create Initial Baseline Physical Backup
Before applying database migrations or deploying releases, create and verify a baseline physical backup of the cluster:

```bash
sudo -u postgres deploy/linux/backup/backup_create.sh full
sudo -u postgres deploy/linux/backup/backup_verify.sh
```

This initial full backup satisfies the pre-migration backup gate in `release_deploy.sh` (requiring a verified backup within 24 hours recorded in `/var/lib/northstar/backup/last_backup_status.json`). Do not enable recurring backup timers until stanza creation, WAL archiving, and this first full backup have succeeded.

---

## 4. Application Installation & Standalone Build

### A. Python API Virtual Environment
```bash
cd /opt/northstar/releases/<version>/services/api
python3.13 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements-dev.txt
```

> [!IMPORTANT]
> **No Manual Migrations:**
> Do not execute `alembic upgrade head` manually. Database schema migrations must run only through `deploy/linux/release/release_deploy.sh` as part of the guarded deployment pipeline, immediately after validating the release manifest and confirming a verified pre-migration physical backup.

### B. Next.js Standalone Package
```bash
cd /opt/northstar/releases/<version>/web
npm ci
npm run build
# The standalone server is located at:
# /opt/northstar/releases/<version>/web/.next/standalone/server.js
```

---

## 5. Release Deployment & Systemd Service Activation

### A. Deploy Initial Release via Guarded Release Script
Execute deployment through the production release runner. This validates artifact checksums from `manifest.json`, verifies the recent physical backup, applies database schema migrations (`alembic upgrade head`), and atomically switches `/opt/northstar/current`:

```bash
sudo /opt/northstar/releases/<version>/deploy/linux/release/release_deploy.sh <version>
```

### B. Systemd Service Deployment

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
Expected healthy response:
```http
HTTP/1.1 200 OK
Content-Type: application/json

{"status":"ready","service":"northstar-api","version":"1.0.0","database":"reachable"}
```

The exact response may include the service/version fields shown above; on database failure the endpoint returns HTTP 503 with a content-free error detail.
