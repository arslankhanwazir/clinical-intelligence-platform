# Internal security and live-identity tests (10 December 2026)

**Status:** internal testing by the project team on a sandbox. **This is not an independent penetration test.** An independent firm must still test the system before any clinical pilot.

## 1. Live identity: Keycloak sign-in (sandbox)

Keycloak 26.8.2 (development mode, sandbox) with a test realm `northstar`. The API was started against that realm's issuer and signing keys (JWKS).

| Case | Request | Result |
|---|---|---|
| A. No token | clinical review route | 401 |
| B. Clinician, authentication level 1 | clinical review route | 403 "Privileged access requires an approved MFA assurance level" (recorded earlier in this session, before the test level-2 mapping was added) |
| C. Clinician, authentication level 2, correct tenant | complete request, fake run ID | 404 "Decision run not found". The authentication gate was passed; the request reached the route logic. |
| D. Level 2, tenant the user does not belong to | clinical review route | 403 "Tenant access denied" |
| E. Tampered token (signature changed) | clinical review route | 401 "Invalid access token" |
| F. User without tenant scope (no clinician grant in the token) | clinical review route | 403 "No tenant scope assigned". This refusal is for the tenant scope, so it does not separately test the role check. |

**Test-only setup, must not be used in any real environment:**
- The authentication level 2 in case C was set by a test mapper on the sandbox client. Keycloak's built-in authentication-level scope was removed from that client. **No second factor was used.** Real two-factor login (for example one-time codes or a security key) and its authentication-level mapping are not yet configured.
- The tenant scope claim was set by a test mapper.

**Still required for live sign-in:** a production Keycloak deployment, real two-factor login, the correct authentication-level values, role and tenant claims set from the real membership records, and the clinic's own identity provider configuration if they have one.

## 2. Internal security checks

- Every protected API route (36 routes, from the OpenAPI specification) was called without a token. All 36 were rejected with 401 or 403.
- Cross-tenant access was rejected (case D).
- Tampered tokens were rejected (case E).
- Requests without the clinician role or tenant scope were rejected (case F).

## 3. Not covered by these tests

- No independent penetration test. The independent firm's findings are required.
- No test of the web front end's security headers and cross-site protections against a live browser session.
- No test of rate limiting under load.
- No test against the clinic's own network, devices or identity provider.

## 4. Environment note

During the sandbox session the host restarted, which stopped the database, Keycloak and the API. Each was restarted and its data checked before these tests. The database kept its data across the restart.
