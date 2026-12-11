# Enterprise OIDC / Keycloak configuration

**Implementation status:** the web client now implements OIDC Authorization Code + PKCE with S256. The browser uses `oidc-client-ts` 3.5.0. CI includes a mocked identity-provider integration test. **A live Keycloak realm is not configured or proven by this code change.**

## 1. Register the browser client

Create a Keycloak OpenID Connect client:

| Setting | Value |
|---|---|
| Client ID | `northstar-web` |
| Client authentication | Off (public browser client; no client secret) |
| Standard flow | On |
| Implicit flow | Off |
| Direct access grants | Off |
| PKCE code challenge method | `S256` (required) |
| Valid redirect URI | `https://<APP_HOST>/auth/callback` |
| Valid post-logout redirect URI | `https://<APP_HOST>/auth/logout/callback` |
| Web origin | `https://<APP_HOST>` (exact origin) |

Use HTTPS for every non-loopback deployment. The client never embeds a client secret. Do not turn on implicit or password grants.

## 2. Configure the API resource client and token claims

Register or retain a separate API resource client:

- API client ID: `northstar-api`.
- Add an audience mapper so the **access token** contains `northstar-api` in `aud`.
- Add the permitted application roles under `resource_access.northstar-api.roles` or realm roles. The API filters roles against its fixed allow-list and intersects them with active database memberships.
- Add an access-token claim mapper for `tenant_ids` as a JSON array of UUID strings. If the clinician has only one tenant, `tenant_id` (single UUID string) is also accepted.
- Add `site_ids` as a JSON array of UUID strings when site-level scope is used.
- Configure `purpose_of_use` to a value accepted by the deployment's purpose-of-use policy.
- Ensure the access token includes the expected `iss`, `sub`, `iat`, `exp`, `aud`, and `acr` claims.

The browser reads `tenant_ids` only to offer a tenant selector. It does not grant access: the API verifies the signed JWT and enforces the tenant scope and active membership for every request. Never populate tenant IDs from a manually typed value in production.

## 3. Configure MFA assurance

Configure the Keycloak authentication flow so privileged users complete the site's approved MFA requirement. Inspect a real, signed access token after authentication and record the exact `acr` value emitted by that flow. Do not assume the value is `2`.

Set the API allow-lists to the exact values verified in real tokens:

```dotenv
OIDC_PRIVILEGED_ACR_VALUES=["<VERIFIED_PRIVILEGED_ACR>"]
OIDC_FINALISE_STEP_UP_ACR_VALUES=["<VERIFIED_FINALISE_STEP_UP_ACR>"]
```

Both settings must be explicitly supplied for production. The API refuses to start with placeholder ACR values. The current web client supports an optional initial `acr_values` request; live step-up behaviour must still be tested with the site's Keycloak flow and the API's `403 step_up_required` response.

## 4. Frontend environment

Configure the Next.js browser client at build time:

```dotenv
NEXT_PUBLIC_API_BASE_URL=https://<APP_HOST>
NEXT_PUBLIC_OIDC_AUTHORITY=https://<KEYCLOAK_HOST>/realms/<REALM>
NEXT_PUBLIC_OIDC_CLIENT_ID=northstar-web
NEXT_PUBLIC_OIDC_SCOPE=openid profile email
NEXT_PUBLIC_OIDC_ACR_VALUES=
NEXT_PUBLIC_ALLOW_MANUAL_TOKEN=false
```

`NEXT_PUBLIC_OIDC_AUTHORITY` must exactly match the `iss` value in signed tokens and the API `OIDC_ISSUER`. The Keycloak discovery and token endpoints must be reachable from the browser and permit the app origin. Prefer a same-origin reverse proxy for the Next.js app and API; if the API is hosted cross-origin, configure a narrow explicit CORS allow-list before deployment.

Manual bearer entry is a local synthetic-development fallback only. CI explicitly enables it for existing mocked API tests. Customer/production builds must omit the flag or set it to `false`.

## 5. API environment

Configure the FastAPI service:

```dotenv
APP_ENV=production
OIDC_ISSUER=https://<KEYCLOAK_HOST>/realms/<REALM>
OIDC_JWKS_URL=https://<KEYCLOAK_HOST>/realms/<REALM>/protocol/openid-connect/certs
OIDC_AUDIENCE=northstar-api
OIDC_CLIENT_ID=northstar-api
OIDC_PRIVILEGED_ACR_VALUES=["<VERIFIED_PRIVILEGED_ACR>"]
OIDC_FINALISE_STEP_UP_ACR_VALUES=["<VERIFIED_FINALISE_STEP_UP_ACR>"]
```

Use the exact `jwks_uri` published by the realm's `/.well-known/openid-configuration` document rather than assuming the example URL. The API verifies RS256 signature, issuer, audience, expiry and required JWT claims, then derives roles, tenant IDs, site IDs and purpose-of-use from the verified access token.

## 6. Session handling

- The browser uses Authorization Code + PKCE; the library validates the OIDC state, nonce, issuer, client audience and ID-token signature against the provider's JWKS.
- The access token and user object are held in browser memory only. A page reload ends the local session and requires a new sign-in.
- `sessionStorage` is used only for the short-lived authorization transaction required to complete the redirect (state, nonce and PKCE verifier). It is cleared by the OIDC client after callback processing.
- No refresh token or access token is written to `localStorage`, cookies or persistent browser storage. Silent refresh is disabled.
- If the token lists multiple `tenant_ids`, the user must choose one of those values; the API still rechecks authorisation.
- An expired access token clears the local session; the user signs in again.

## 7. Live go-live verification

Do not mark enterprise authentication DONE until all of the following are recorded against the real realm and deployed origin:

- [ ] HTTPS certificate, issuer metadata, JWKS and clock synchronisation verified.
- [ ] Public `northstar-web` client uses Authorization Code + PKCE S256; implicit/password grants are disabled.
- [ ] Redirect and post-logout URIs are exact and restricted to the deployed app origin.
- [ ] Browser login returns a signed ID token and access token; state, nonce and PKCE are validated.
- [ ] Access token contains `aud=northstar-api`, valid tenant UUID claims, expected roles and purpose-of-use.
- [ ] API rejects invalid signature, wrong issuer, wrong audience, expired token, missing claims and tenant mismatch.
- [ ] MFA produces the exact allowed `acr`; privileged routes reject weaker assurance.
- [ ] Finalise step-up produces the configured higher ACR and the API rejects a session without it.
- [ ] Sign-out terminates the IdP session and clears the local in-memory session.
- [ ] Browser/API origin, CORS, reverse-proxy headers, TLS and cookie/session policies are reviewed by the deployment owner.
- [ ] Security reviewer signs off the realm configuration and test evidence.

**Current limit:** this guide and the mocked CI flow prove the client implementation, not a real Keycloak deployment. No realm, client registration, MFA policy, production origin or live identity-provider test is included in this repository change.