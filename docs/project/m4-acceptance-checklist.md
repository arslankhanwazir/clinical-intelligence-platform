# M4 acceptance checklist — Secure platform foundation

**Scope:** synthetic-only secure API foundation. This checklist follows M4 in `01_clinical_intelligence_milestone_plan.pdf`.

## M4 implementation and automated verification — PASSED

- [x] Isolated Python 3.13 environment and pinned dependencies installed.
- [x] FastAPI application imports and starts locally.
- [x] Health liveness and database readiness endpoints are tested.
- [x] OIDC/JWKS code enforces RS256, issuer, audience, expiry and required claims; local HTTP-JWKS retrieval is tested.
- [x] Role allow-list and privileged MFA assurance policy are enforced server-side.
- [x] Tenant and site claims are checked against active database tenant/site membership.
- [x] A site is checked as belonging to the selected active tenant.
- [x] Database membership role and signed token role must agree for protected role access.
- [x] PostgreSQL tenant context is transaction-local and applied before RLS-protected queries.
- [x] Audit events are hash-chained; SQLite and PostgreSQL append-only triggers are defined and tested.
- [x] API routes have shared database-backed fixed-window rate limiting; limiter-store failure denies the API request.
- [x] Expired rate-limit windows are pruned globally during API traffic.
- [x] Relative `.env` and SQLite paths resolve from the repository root, independent of working directory.
- [x] Production configuration requires explicit OIDC settings and an explicitly supplied MFA ACR allow-list.
- [x] GitHub Actions contains SQLite and restricted-role PostgreSQL test jobs.
- [x] Local synthetic SQLite migration and test suite pass: **27 passed; 3 PostgreSQL-only tests skipped locally**.
- [x] GitHub Actions SQLite job passed on PR #9.
- [x] GitHub Actions PostgreSQL job passed on PR #9, including restricted-role RLS and audit privilege/trigger tests.
- [x] CI test confirms the application role is neither superuser nor `BYPASSRLS`.
- [x] Gitleaks repository-history scan passed on PR #9: no leaks detected.

**Evidence:** PR #9 (`fix/m4-hardening`), commits `1045398` and `326afba`, merged to `main` as `6920efa` on 28 November 2026. Three PR checks passed: SQLite API CI, PostgreSQL security CI and Gitleaks.

**M4 API implementation and CI quality closeout: COMPLETE for synthetic-only development.** PR #10 passed all four GitHub Actions jobs and merged to `main` as `c4f2da6`. This is not production deployment approval, independent security certification or authorization to process PHI.

## Engineering pipeline alignment — PASSED AND MERGED

- [x] Ruff formatting check and lint job passed in PR #10.
- [x] Mypy application type-check job passed in PR #10.
- [x] Pinned `pip-audit` dependency scan passed in PR #10; no known vulnerabilities were reported by the local closeout run.
- [x] SQLite migration/test job passed in PR #10.
- [x] PostgreSQL 16 restricted-role RLS/security job passed in PR #10.
- [x] Gitleaks full repository-history scan passed in PR #10.

**Closeout evidence:** PR #10 (`chore: complete M4 API quality gates`, head `a7ff9c6`) merged 2026-11-28 as `c4f2da6`. GitHub Actions run 8 completed with all three API jobs successful; Secret scan run 21 completed successfully.

## External deployment / pre-PHI gates — STILL OPEN

- [ ] A real Keycloak realm/client is configured and its issuer, audience, roles, tenant/site claims, MFA ACR, logout/revocation and key rotation are verified.
- [ ] Production secrets manager, TLS termination, private network and trusted-proxy configuration are reviewed.
- [ ] Production backup/restore, monitoring, incident response and operational procedures are tested.
- [ ] Independent security review and penetration testing are completed before PHI or customer pilot.
- [ ] Qualified clinical, privacy/legal, regulatory and institutional approvals required by M1/M2 are obtained before PHI or clinical use.

SQLite is development-only. No clinical rules are included or enabled. No live Keycloak realm, PHI, real patient use or clinical pilot is authorized.
