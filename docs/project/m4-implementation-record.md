# M4 implementation record — secure API foundation and hardening

**Scope:** synthetic-only development. No live Keycloak realm, production deployment, PHI or clinical use is authorized by this record.

## Implemented in the code slice

- FastAPI application entry point, health endpoints, request IDs and baseline security headers.
- OIDC/JWKS access-token validation using RS256, issuer, audience, expiry and required claims; local HTTP-JWKS test verifies real key retrieval over HTTP.
- Explicit allow-list for roles and server-side privileged MFA ACR policy.
- Tenant/site scope validation from signed claims plus active database tenant, site and user-membership checks.
- Site-to-tenant relationship checks; site-scoped memberships require an explicit site selection.
- Database membership role and signed token role must agree before protected role access is granted.
- PostgreSQL transaction-local `app.tenant_id` context before queries protected by row-level security.
- Alembic migration for tenant, site, membership and audit tables; second migration adds shared API rate-limit buckets.
- Fixed-window API rate limiting backed by the database and keyed by a digest of the connecting client address. API requests fail closed if the limiter store is unavailable; expired windows are pruned globally during API traffic.
- Audit hash chain, SQLite and PostgreSQL append-only triggers, PostgreSQL per-tenant advisory lock and request correlation IDs.
- Repository-root resolution for `.env` and relative SQLite database paths.
- Production settings require explicit PostgreSQL, OIDC configuration and an explicitly supplied MFA ACR allow-list.
- CI runs SQLite and PostgreSQL suites; the PostgreSQL job uses an application role without superuser or `BYPASSRLS` privileges.

## Verification evidence — passed

- Local synthetic SQLite migration applied and local suite passed: **27 passed, 3 skipped**. The three skips are PostgreSQL-only tests exercised by CI.
- PR #9 `fix/m4-hardening` passed all three checks: `NORTHSTAR API CI / sqlite-tests`, `NORTHSTAR API CI / postgres-security-tests` and `Secret scan / Gitleaks repository-history scan`.
- The PostgreSQL CI job passed with a restricted application role and exercised RLS isolation and audit privilege/trigger controls.
- Gitleaks reported no leaks in the repository-history scan.
- PR #9 merged to `main` as `6920efa` on 28 November 2026.

## Engineering pipeline alignment — passed and merged

- PR #10 (`chore: complete M4 API quality gates`, head `a7ff9c6`) passed Ruff formatting/lint, Mypy application type checking, pip-audit, SQLite tests, PostgreSQL 16 restricted-role RLS/security tests and Gitleaks repository-history scan.
- PR #10 merged into `main` on 2026-11-28 as `c4f2da6`.
- The API quality workflow runs pinned Ruff 0.17.6, Mypy 2.4.1 and pip-audit 2.10.1. Mypy checks application code and function bodies; absent third-party stubs are treated as missing imports, while application-code type errors remain failures.

## Known limits / separate pre-PHI gates

- A real Keycloak realm is not yet configured. The local HTTP-JWKS test validates the JWT/JWKS retrieval contract, not Keycloak realm configuration or its MFA user journey.
- The GitHub Actions PostgreSQL 16 integration job verifies the RLS policy using a restricted test role; a customer-managed production PostgreSQL environment is not provisioned.
- Rate limiting is fixed-window per connecting client address. Reverse-proxy deployments must configure trusted client-address handling at the edge; do not trust arbitrary `X-Forwarded-For` headers. A multi-region deployment may require a dedicated distributed limiter.
- Global expired-window cleanup currently runs on each `/api/v1/*` request. The rate-limit table's composite primary key begins with `key_hash`, while cleanup filters by `window_start`; without a dedicated time index this can become a table scan as the bucket table grows. Benchmark this path and preferably move global cleanup to scheduled maintenance (with an appropriate index) before production. This is an operational/performance follow-up, not a blocker for synthetic M5 work.
- Production secrets manager, TLS, firewall/egress controls, backup/restore, monitoring, incident response and independent security review remain deployment gates.
- The `purpose_of_use` claim is captured but is not yet an authorization rule; allowed values and workflow policy require M1/M2 approval before PHI or clinical use.
- M1/M2 clinical, source-rights, privacy/legal, regulatory and institutional approvals remain outstanding. No PHI, real clinic integration, clinical rules, pilot or patient-care use is permitted.

## Workstation and tool constraints

Local development used the NORTHSTAR-only `.venv`, Python 3.13 and SQLite with synthetic data. Docker and local PostgreSQL/Keycloak were not used for this work; PostgreSQL integration validation ran in GitHub Actions. No other project environment was modified.
