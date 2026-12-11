import { createHash, createSign, generateKeyPairSync } from "node:crypto";
import { expect, test, type Page, type Route } from "@playwright/test";

const ISSUER = "https://idp.northstar.test/realms/synthetic";
const CLIENT_ID = "northstar-web";
const REDIRECT_URI = "http://127.0.0.1:3000/auth/callback";
const TENANT_A = "e2e00001-0000-4000-8000-000000000001";
const TENANT_B = "e2e00002-0000-4000-8000-000000000002";

function base64UrlJson(value: Record<string, unknown>): string {
  return Buffer.from(JSON.stringify(value)).toString("base64url");
}

function signJwt(
  payload: Record<string, unknown>,
  privateKey: ReturnType<typeof generateKeyPairSync>["privateKey"]
): string {
  const header = base64UrlJson({ alg: "RS256", typ: "JWT", kid: "northstar-e2e-key" });
  const body = base64UrlJson(payload);
  const signingInput = header + "." + body;
  const signer = createSign("RSA-SHA256");
  signer.update(signingInput);
  signer.end();
  return signingInput + "." + signer.sign(privateKey).toString("base64url");
}

async function installIdentityProvider(
  page: Page,
  onAuthorization: (url: URL) => void,
  onToken: (form: URLSearchParams) => Promise<Record<string, unknown>>
) {
  const { privateKey, publicKey } = generateKeyPairSync("rsa", { modulusLength: 2048 });
  const publicJwk = publicKey.export({ format: "jwk" }) as Record<string, string>;
  const now = Math.floor(Date.now() / 1000);
  const corsHeaders = {
    "Access-Control-Allow-Origin": "http://127.0.0.1:3000",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type"
  };

  await page.addInitScript((config: { issuer: string; clientId: string }) => {
    (window as Window & {
      __NORTHSTAR_API_BASE_URL__?: string;
      __NORTHSTAR_OIDC_CONFIG__?: { authority: string; clientId: string; scope: string };
    }).__NORTHSTAR_API_BASE_URL__ = "http://127.0.0.1:8000";
    (window as Window & {
      __NORTHSTAR_OIDC_CONFIG__?: { authority: string; clientId: string; scope: string };
    }).__NORTHSTAR_OIDC_CONFIG__ = {
      authority: config.issuer,
      clientId: config.clientId,
      scope: "openid profile email"
    };
  }, { issuer: ISSUER, clientId: CLIENT_ID });

  await page.route(ISSUER + "/**", async (route: Route) => {
    const request = route.request();
    const url = new URL(request.url());
    const path = url.pathname;

    if (request.method() === "OPTIONS") {
      await route.fulfill({ status: 204, headers: corsHeaders });
      return;
    }

    if (path === ISSUER.replace("https://idp.northstar.test", "") + "/.well-known/openid-configuration") {
      await route.fulfill({
        status: 200,
        headers: corsHeaders,
        contentType: "application/json",
        body: JSON.stringify({
          issuer: ISSUER,
          authorization_endpoint: ISSUER + "/protocol/openid-connect/auth",
          token_endpoint: ISSUER + "/protocol/openid-connect/token",
          jwks_uri: ISSUER + "/protocol/openid-connect/certs",
          end_session_endpoint: ISSUER + "/protocol/openid-connect/logout",
          response_types_supported: ["code"],
          grant_types_supported: ["authorization_code"],
          subject_types_supported: ["public"],
          id_token_signing_alg_values_supported: ["RS256"],
          token_endpoint_auth_methods_supported: ["none"],
          code_challenge_methods_supported: ["S256"],
          scopes_supported: ["openid", "profile", "email"]
        })
      });
      return;
    }

    if (path.endsWith("/protocol/openid-connect/auth")) {
      onAuthorization(url);
      await route.fulfill({
        status: 200,
        contentType: "text/html",
        body: "<!doctype html><html><body>Mock identity provider authorize endpoint</body></html>"
      });
      return;
    }

    if (path.endsWith("/protocol/openid-connect/certs")) {
      await route.fulfill({
        status: 200,
        headers: corsHeaders,
        contentType: "application/json",
        body: JSON.stringify({
          keys: [{
            ...publicJwk,
            kid: "northstar-e2e-key",
            alg: "RS256",
            use: "sig"
          }]
        })
      });
      return;
    }

    if (path.endsWith("/protocol/openid-connect/token")) {
      const form = new URLSearchParams(request.postData() ?? "");
      const tokens = await onToken(form);
      await route.fulfill({
        status: 200,
        headers: corsHeaders,
        contentType: "application/json",
        body: JSON.stringify(tokens)
      });
      return;
    }

    if (path.endsWith("/protocol/openid-connect/logout")) {
      await route.fulfill({
        status: 200,
        contentType: "text/html",
        body: "<!doctype html><html><body>Mock identity provider logout endpoint</body></html>"
      });
      return;
    }

    await route.fulfill({ status: 404, headers: corsHeaders, body: "Not found" });
  });

  return {
    now,
    sign: (payload: Record<string, unknown>) => signJwt(payload, privateKey)
  };
}

test("organization login uses OIDC code+PKCE, validates callback, and scopes the selected tenant", async ({ page }) => {
  let authorizationUrl: URL | null = null;
  let tokenExchangeCompleted = false;
  const provider = await installIdentityProvider(
    page,
    (url) => { authorizationUrl = url; },
    async (form) => {
      expect(form.get("grant_type")).toBe("authorization_code");
      expect(form.get("client_id")).toBe(CLIENT_ID);
      expect(form.get("redirect_uri")).toBe(REDIRECT_URI);
      expect(form.get("code")).toBe("northstar-e2e-code");
      const verifier = form.get("code_verifier");
      expect(verifier).toBeTruthy();
      const challenge = createHash("sha256").update(verifier ?? "").digest("base64url");
      expect(challenge).toBe(authorizationUrl?.searchParams.get("code_challenge"));
      tokenExchangeCompleted = true;

      const nonce = authorizationUrl?.searchParams.get("nonce");
      expect(nonce).toBeTruthy();
      const idToken = provider.sign({
        iss: ISSUER,
        aud: CLIENT_ID,
        sub: "northstar-e2e-clinician",
        iat: provider.now,
        exp: provider.now + 300,
        auth_time: provider.now,
        nonce,
        acr: "2"
      });
      const accessToken = provider.sign({
        iss: ISSUER,
        aud: ["northstar-api"],
        azp: CLIENT_ID,
        sub: "northstar-e2e-clinician",
        iat: provider.now,
        exp: provider.now + 300,
        acr: "2",
        purpose_of_use: "TREAT",
        tenant_ids: [TENANT_A, TENANT_B],
        realm_access: { roles: ["clinician"] },
        resource_access: { "northstar-api": { roles: ["clinician"] } }
      });
      return {
        access_token: accessToken,
        id_token: idToken,
        token_type: "Bearer",
        expires_in: 300,
        scope: "openid profile email"
      };
    }
  );

  await page.goto("/");
  await expect(page.getByRole("button", { name: "Sign in with organization" })).toBeVisible();
  await page.getByRole("button", { name: "Sign in with organization" }).click();
  await page.waitForURL((url) =>
    url.origin === "https://idp.northstar.test" &&
    url.pathname.endsWith("/protocol/openid-connect/auth")
  );

  expect(authorizationUrl).not.toBeNull();
  expect(authorizationUrl?.searchParams.get("response_type")).toBe("code");
  expect(authorizationUrl?.searchParams.get("client_id")).toBe(CLIENT_ID);
  expect(authorizationUrl?.searchParams.get("redirect_uri")).toBe(REDIRECT_URI);
  expect(authorizationUrl?.searchParams.get("code_challenge_method")).toBe("S256");
  expect(authorizationUrl?.searchParams.get("code_challenge")).toMatch(/^[A-Za-z0-9_-]{43}$/);
  expect(authorizationUrl?.searchParams.get("state")).toBeTruthy();
  expect(authorizationUrl?.searchParams.get("nonce")).toBeTruthy();

  const state = authorizationUrl?.searchParams.get("state");
  await page.goto(REDIRECT_URI + "?code=northstar-e2e-code&state=" + encodeURIComponent(state ?? ""));
  await expect(page.getByText("Select your authorized tenant")).toBeVisible();
  await expect(page.getByLabel("Tenant")).toHaveValue(TENANT_A);
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.getByRole("button", { name: "Sign out · tenant " + TENANT_A })).toBeVisible();
  expect(tokenExchangeCompleted).toBe(true);
});

test("OIDC flow is not offered when no organization provider is configured and manual login is disabled", async ({ page }) => {
  await page.addInitScript(() => {
    (window as Window & { __NORTHSTAR_API_BASE_URL__?: string }).__NORTHSTAR_API_BASE_URL__ =
      "http://127.0.0.1:8000";
  });
  await page.goto("/");
  await expect(page.getByText("Organization identity provider not configured")).toBeVisible();
  await expect(page.getByRole("button", { name: "Sign in with organization" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Sign in to API" })).toHaveCount(0);
});
