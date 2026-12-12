# SYNTELIO API — FastAPI service guide

This is the FastAPI backend for the SYNTELIO clinical-intelligence engineering platform. It is a synthetic-data development baseline, not a production deployment or an approved clinical application.

## Current implementation

- FastAPI application with public liveness/readiness checks.
- OIDC access-token verification through a Keycloak-compatible JWKS endpoint (RS256 only; issuer/audience/expiry required).
- Role extraction from Keycloak realm/client role claims, restricted to an allow-list.
- Server-side tenant/site scope checks from trusted token claims; request headers only select among token-authorized scopes.
- MFA assurance gate for interactive privileged roles using an explicitly configured `acr` allow-list.
- SQLAlchemy models and Alembic migration for tenants, sites, user memberships and audit events.
- PostgreSQL row-level security policies and append-only audit triggers in the migration.
- SQLite local-only migration triggers for audit immutability tests.
- SHA-256 chained audit events; call them tamper-evident, not tamper-proof.
- Safe validation errors, request correlation IDs and API security headers.
- Automated tests for health, claim mapping, tenant denial, role denial, MFA gate and audit immutability.

## Local setup

The repository setup script creates `.venv` with Python 3.13, installs the pinned dependencies, creates a local SQLite database under `data/`, applies Alembic migrations and runs the API tests. The local database filename remains a legacy technical identifier.

Start the API from the repository root:

```cmd
.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir services\api --host 127.0.0.1 --port 8000
```

The local environment uses SQLite only for synthetic development. It is not the target production database. Production settings reject SQLite and require PostgreSQL and explicit OIDC issuer/JWKS/audience values.

## Keycloak configuration still required

A live Keycloak realm/client is not bundled or provisioned. Before accepting real tokens, configure the existing OIDC client identifier `northstar-api` (a legacy compatibility identifier, not the product name) with signed RS256 access tokens; publish issuer/JWKS/audience; and add trusted protocol mappers for `tenant_ids` (or `tenant_id`), `site_ids`, and `purpose_of_use`. Configure the Keycloak authentication flow to emit the approved `acr` assurance value after MFA; configure the same exact value in `OIDC_PRIVILEGED_ACR_VALUES`. Verify token claims and MFA behaviour against the actual realm before calling the integration complete.

Do not use test overrides, development shortcuts or hand-crafted unsigned JWTs outside automated tests.

## PostgreSQL controls

The migration enables and forces row-level security on tenant-owned tables using the transaction-local PostgreSQL setting `app.tenant_id`. The API applies that setting after validating the tenant in the signed token. The database application role must not be a superuser or have `BYPASSRLS`; an owner/superuser can bypass policies. Test using the actual least-privilege database role before claiming tenant isolation.

The audit trigger blocks update/delete. The service serializes audit-chain appends with a PostgreSQL transaction advisory lock. PostgreSQL 16 migrations, RLS and API security are exercised in restricted-role CI. This is evidence for the tested CI configuration, not proof that a production customer environment has been deployed or independently assessed.

## Explicit gaps / not yet complete

- No live Keycloak server or real OIDC realm has been configured or tested.
- No production PostgreSQL environment has been deployed or independently operated; PostgreSQL 16 migration, RLS and restricted-role API tests do run in CI.
- No production secrets manager, TLS reverse proxy, firewall or host hardening has been deployed.
- No independent security review or penetration test has been performed.
- Patient/encounter context, rule/evidence governance and AI workflow infrastructure now exist in the wider platform, but development and evidence are synthetic-only. The AI draft route is restricted to fixed case `SYNTH-CASE-001` and remains `patient_link: not_linked`.
- No real patient data or clinical use is permitted. No clinician-approved clinical rule pack, guideline corpus, E8 patient-input mapping or clinical validation is present.

## Commands

```cmd
.venv\Scripts\python.exe -m alembic -c services\api\alembic.ini upgrade head
set PYTHONPATH=services\api
.venv\Scripts\python.exe -m pytest services\api\tests -q
```

## Milestone 11 Operational Readiness Extensions

- **Zero-PHI Logging:** Technical allowlist JSON formatter (`app.core.logging.ZeroPHIJsonFormatter`) suppressing all patient, clinical narrative, prompt, token, and raw SQL data.
- **Prometheus Metrics:** Low-cardinality route template metrics on loopback `/metrics` (`app.core.metrics`), sanitized against dynamic patient/entity identifiers.
- **Controlled FHIR R4 Adapter:** Read-only ingestion adapter (`app.integrations.fhir.FhirReadOnlyAdapter`) with strict base URL allowlisting, HTTPS enforcement, 15-second timeouts, 2 MB size limits, and zero EHR write-back.
- **Audit Ledger Verification:** Cryptographic SHA-256 chain verifier CLI (`scripts/verify_audit_chain.py`) operating strictly within tenant RLS boundaries.
- **Automated Restore Verifier:** Post-restore disaster recovery validation runner (`app.core.restore_verifier`) verifying schema, foreign keys, tenant boundaries, audit continuity, and evidence digests.
- **Release & Rollback Runner:** Atomic deployment and rollback runner (`app.core.release_manager`) enforcing pre-migration backup checks and health verification before activating releases.
