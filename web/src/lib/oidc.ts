export interface OidcRuntimeConfig {
  issuer: string;
  clientId: string;
  redirectUri?: string;
  apiAudience?: string;
}

interface OidcDiscoveryDocument {
  issuer: string;
  authorization_endpoint: string;
  token_endpoint: string;
  jwks_uri: string;
  end_session_endpoint?: string;
}

interface StoredPkceTransaction {
  state: string;
  nonce: string;
  codeVerifier: string;
  issuer: string;
  clientId: string;
  redirectUri: string;
  apiAudience: string;
  tokenEndpoint: string;
  jwksUri: string;
  endSessionEndpoint: string | null;
  createdAt: number;
}

interface JwtClaims {
  iss?: string;
  sub?: string;
  aud?: string | string[];
  exp?: number;
  iat?: number;
  nbf?: number;
  nonce?: string;
  azp?: string;
  tenant_id?: string;
  tenant_ids?: string[];
  [claim: string]: unknown;
}

export interface OidcSession {
  accessToken: string;
  idToken: string;
  subject: string;
  tenantIds: string[];
  issuer: string;
  clientId: string;
  endSessionEndpoint: string | null;
}

const TRANSACTION_KEY = "northstar.oidc.pkce.transaction.v1";
const TRANSACTION_MAX_AGE_MS = 10 * 60 * 1000;
const TENANT_ID_PATTERN = /^[A-Za-z0-9][A-Za-z0-9._:-]{0,79}$/;

declare global {
  interface Window {
    __NORTHSTAR_OIDC_CONFIG__?: OidcRuntimeConfig;
  }
}

function runtimeConfig(): OidcRuntimeConfig | null {
  const runtime = typeof window !== "undefined" ? window.__NORTHSTAR_OIDC_CONFIG__ : undefined;
  const issuer = (runtime?.issuer ?? process.env.NEXT_PUBLIC_OIDC_ISSUER ?? "").trim().replace(/\/$/, "");
  const clientId = (runtime?.clientId ?? process.env.NEXT_PUBLIC_OIDC_CLIENT_ID ?? "").trim();
  if (!issuer || !clientId) return null;

  const redirectUri =
    runtime?.redirectUri ??
    process.env.NEXT_PUBLIC_OIDC_REDIRECT_URI ??
    (typeof window !== "undefined" ? window.location.origin + "/" : undefined);
  const apiAudience =
    runtime?.apiAudience ?? process.env.NEXT_PUBLIC_OIDC_API_AUDIENCE ?? "northstar-api";

  if (!redirectUri) return null;
  return { issuer, clientId, redirectUri, apiAudience };
}

export function isOidcConfigured(): boolean {
  try {
    const config = runtimeConfig();
    if (!config) return false;
    validateHttpsOrLoopback(config.issuer, "OIDC issuer");
    validateHttpsOrLoopback(config.redirectUri ?? "", "OIDC redirect URI");
    return Boolean(config.clientId && config.apiAudience);
  } catch {
    return false;
  }
}

function validateHttpsOrLoopback(candidate: string, label: string): URL {
  let parsed: URL;
  try {
    parsed = new URL(candidate);
  } catch {
    throw new Error(label + " is not a valid absolute URL");
  }
  const loopback = ["localhost", "127.0.0.1", "[::1]"].includes(parsed.hostname.toLowerCase());
  const allowedProtocols = loopback ? ["https:", "http:"] : ["https:"];
  if (
    !allowedProtocols.includes(parsed.protocol) ||
    parsed.username ||
    parsed.password ||
    parsed.hash
  ) {
    throw new Error(label + " must use HTTPS (HTTP is allowed only for loopback development)");
  }
  return parsed;
}

function validateEndpoint(candidate: string, label: string): URL {
  return validateHttpsOrLoopback(candidate, label);
}

async function fetchJson<T>(url: string, label: string): Promise<T> {
  validateEndpoint(url, label);
  const response = await fetch(url, {
    method: "GET",
    headers: { Accept: "application/json" },
    cache: "no-store",
    credentials: "omit",
    redirect: "error"
  });
  if (!response.ok) throw new Error(label + " could not be retrieved (" + response.status + ")");
  return (await response.json()) as T;
}

function encodeBase64Url(bytes: Uint8Array): string {
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/g, "");
}

function decodeBase64Url(value: string): Uint8Array {
  const normalized = value.replace(/-/g, "+").replace(/_/g, "/");
  const padded = normalized + "=".repeat((4 - (normalized.length % 4)) % 4);
  const binary = atob(padded);
  return Uint8Array.from(binary, (character) => character.charCodeAt(0));
}

function decodeJwtPart<T>(value: string): T {
  const bytes = decodeBase64Url(value);
  return JSON.parse(new TextDecoder().decode(bytes)) as T;
}

function splitJwt(token: string): {
  header: Record<string, unknown>;
  claims: JwtClaims;
  signingInput: string;
  signature: Uint8Array;
} {
  const pieces = token.split(".");
  if (pieces.length !== 3) throw new Error("The identity provider returned an invalid JWT");
  return {
    header: decodeJwtPart<Record<string, unknown>>(pieces[0]),
    claims: decodeJwtPart<JwtClaims>(pieces[1]),
    signingInput: pieces[0] + "." + pieces[1],
    signature: decodeBase64Url(pieces[2])
  };
}

function audienceIncludes(audience: JwtClaims["aud"], expected: string): boolean {
  return typeof audience === "string"
    ? audience === expected
    : Array.isArray(audience) && audience.includes(expected);
}

async function verifyJwtSignature(
  token: string,
  issuer: string,
  audience: string,
  jwks: { keys?: JsonWebKey[] },
  options: { nonce?: string; subject?: string } = {}
): Promise<JwtClaims> {
  const parts = splitJwt(token);
  if (parts.header.alg !== "RS256" || typeof parts.header.kid !== "string") {
    throw new Error("The identity token uses an unsupported signing algorithm");
  }

  const jwk = (jwks.keys ?? []).find((key) => {
    const candidate = key as JsonWebKey & { kid?: string; use?: string };
    return (
      candidate.kid === parts.header.kid &&
      candidate.kty === "RSA" &&
      (!candidate.use || candidate.use === "sig")
    );
  });
  if (!jwk) throw new Error("The identity provider signing key was not found");

  const key = await crypto.subtle.importKey(
    "jwk",
    jwk,
    { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" },
    false,
    ["verify"]
  );
  const validSignature = await crypto.subtle.verify(
    "RSASSA-PKCS1-v1_5",
    key,
    parts.signature,
    new TextEncoder().encode(parts.signingInput)
  );
  if (!validSignature) throw new Error("The identity token signature is invalid");

  const now = Math.floor(Date.now() / 1000);
  if (parts.claims.iss !== issuer) throw new Error("The identity token issuer does not match configuration");
  if (!audienceIncludes(parts.claims.aud, audience)) throw new Error("The identity token audience is invalid");
  if (typeof parts.claims.exp !== "number" || parts.claims.exp <= now) {
    throw new Error("The identity token has expired");
  }
  if (typeof parts.claims.iat !== "number" || parts.claims.iat > now + 60) {
    throw new Error("The identity token issued-at time is invalid");
  }
  if (typeof parts.claims.nbf === "number" && parts.claims.nbf > now + 60) {
    throw new Error("The identity token is not yet valid");
  }
  if (typeof parts.claims.sub !== "string" || !parts.claims.sub.trim()) {
    throw new Error("The identity token has no subject");
  }
  if (options.subject && parts.claims.sub !== options.subject) {
    throw new Error("The access token subject does not match the identity token");
  }
  if (options.nonce && parts.claims.nonce !== options.nonce) {
    throw new Error("The OIDC nonce is invalid");
  }
  if (Array.isArray(parts.claims.aud) && parts.claims.aud.length > 1 && parts.claims.azp !== audience) {
    throw new Error("The identity token authorized party is invalid");
  }
  return parts.claims;
}

async function sha256Base64Url(value: string): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(value));
  return encodeBase64Url(new Uint8Array(digest));
}

function randomBase64Url(byteCount = 32): string {
  return encodeBase64Url(crypto.getRandomValues(new Uint8Array(byteCount)));
}

function saveTransaction(transaction: StoredPkceTransaction): void {
  try {
    sessionStorage.setItem(TRANSACTION_KEY, JSON.stringify(transaction));
  } catch {
    throw new Error("The browser could not store the temporary OIDC security transaction");
  }
}

function takeTransaction(): StoredPkceTransaction {
  let raw: string | null;
  try {
    raw = sessionStorage.getItem(TRANSACTION_KEY);
    sessionStorage.removeItem(TRANSACTION_KEY);
  } catch {
    throw new Error("The browser could not read the temporary OIDC security transaction");
  }
  if (!raw) throw new Error("The OIDC login transaction is missing or has already been used");

  const transaction = JSON.parse(raw) as StoredPkceTransaction;
  if (!transaction.createdAt || Date.now() - transaction.createdAt > TRANSACTION_MAX_AGE_MS) {
    throw new Error("The OIDC login transaction has expired; please sign in again");
  }
  return transaction;
}

async function discover(issuer: string): Promise<OidcDiscoveryDocument> {
  const discovery = await fetchJson<OidcDiscoveryDocument>(
    issuer + "/.well-known/openid-configuration",
    "OIDC discovery document"
  );
  if (discovery.issuer !== issuer) {
    throw new Error("The discovery document issuer does not match the configured issuer");
  }
  validateEndpoint(discovery.authorization_endpoint, "OIDC authorization endpoint");
  validateEndpoint(discovery.token_endpoint, "OIDC token endpoint");
  validateEndpoint(discovery.jwks_uri, "OIDC JWKS endpoint");
  if (discovery.end_session_endpoint) validateEndpoint(discovery.end_session_endpoint, "OIDC logout endpoint");
  return discovery;
}

export async function beginOidcAuthorization(): Promise<void> {
  const config = runtimeConfig();
  if (!config) throw new Error("OIDC is not configured");
  const issuerUrl = validateHttpsOrLoopback(config.issuer, "OIDC issuer");
  const redirectUrl = validateHttpsOrLoopback(config.redirectUri ?? "", "OIDC redirect URI");
  if (redirectUrl.origin !== window.location.origin) {
    throw new Error("The OIDC redirect URI must remain on this application's origin");
  }
  const issuer = issuerUrl.toString().replace(/\/$/, "");
  const discovery = await discover(issuer);
  const state = randomBase64Url();
  const nonce = randomBase64Url();
  const codeVerifier = randomBase64Url(48);
  const codeChallenge = await sha256Base64Url(codeVerifier);

  saveTransaction({
    state,
    nonce,
    codeVerifier,
    issuer,
    clientId: config.clientId,
    redirectUri: redirectUrl.toString(),
    apiAudience: config.apiAudience ?? "northstar-api",
    tokenEndpoint: discovery.token_endpoint,
    jwksUri: discovery.jwks_uri,
    endSessionEndpoint: discovery.end_session_endpoint ?? null,
    createdAt: Date.now()
  });

  const authorizationUrl = new URL(discovery.authorization_endpoint);
  authorizationUrl.searchParams.set("response_type", "code");
  authorizationUrl.searchParams.set("client_id", config.clientId);
  authorizationUrl.searchParams.set("redirect_uri", redirectUrl.toString());
  authorizationUrl.searchParams.set("scope", "openid profile email");
  authorizationUrl.searchParams.set("state", state);
  authorizationUrl.searchParams.set("nonce", nonce);
  authorizationUrl.searchParams.set("code_challenge", codeChallenge);
  authorizationUrl.searchParams.set("code_challenge_method", "S256");
  window.location.assign(authorizationUrl.toString());
}

export async function completeOidcAuthorization(callbackUrl: URL): Promise<OidcSession> {
  const transaction = takeTransaction();
  const returnedState = callbackUrl.searchParams.get("state");
  if (!returnedState || returnedState !== transaction.state) {
    throw new Error("The OIDC state check failed; the login response was rejected");
  }
  const providerError = callbackUrl.searchParams.get("error");
  if (providerError) {
    const description = callbackUrl.searchParams.get("error_description");
    throw new Error(
      description
        ? "Identity provider sign-in failed: " + description
        : "Identity provider sign-in failed: " + providerError
    );
  }
  const code = callbackUrl.searchParams.get("code");
  if (!code) throw new Error("The identity provider did not return an authorization code");

  const form = new URLSearchParams({
    grant_type: "authorization_code",
    client_id: transaction.clientId,
    code,
    redirect_uri: transaction.redirectUri,
    code_verifier: transaction.codeVerifier
  });
  validateEndpoint(transaction.tokenEndpoint, "OIDC token endpoint");
  const tokenResponse = await fetch(transaction.tokenEndpoint, {
    method: "POST",
    headers: {
      "Content-Type": "application/x-www-form-urlencoded",
      Accept: "application/json"
    },
    body: form.toString(),
    cache: "no-store",
    credentials: "omit",
    redirect: "error"
  });
  const tokens = await tokenResponse.json().catch(() => ({} as Record<string, unknown>));
  if (!tokenResponse.ok) {
    const message =
      typeof tokens.error_description === "string"
        ? tokens.error_description
        : "Authorization-code exchange was rejected";
    throw new Error(message);
  }

  const accessToken = tokens.access_token;
  const idToken = tokens.id_token;
  if (
    typeof accessToken !== "string" ||
    typeof idToken !== "string" ||
    String(tokens.token_type).toLowerCase() !== "bearer"
  ) {
    throw new Error("The identity provider returned an incomplete token response");
  }

  const jwks = await fetchJson<{ keys?: JsonWebKey[] }>(transaction.jwksUri, "OIDC signing keys");
  const idClaims = await verifyJwtSignature(
    idToken,
    transaction.issuer,
    transaction.clientId,
    jwks,
    { nonce: transaction.nonce }
  );
  const accessClaims = await verifyJwtSignature(
    accessToken,
    transaction.issuer,
    transaction.apiAudience,
    jwks,
    { subject: idClaims.sub }
  );

  const rawTenantIds = Array.isArray(accessClaims.tenant_ids)
    ? accessClaims.tenant_ids
    : typeof accessClaims.tenant_id === "string"
      ? [accessClaims.tenant_id]
      : [];
  const tenantIds = [...new Set(
    rawTenantIds.filter(
      (value): value is string => typeof value === "string" && TENANT_ID_PATTERN.test(value)
    )
  )];
  if (!tenantIds.length) {
    throw new Error("The signed access token contains no valid tenant scope; contact your administrator");
  }

  return {
    accessToken,
    idToken,
    subject: idClaims.sub ?? "",
    tenantIds,
    issuer: transaction.issuer,
    clientId: transaction.clientId,
    endSessionEndpoint: transaction.endSessionEndpoint
  };
}

export function buildOidcLogoutUrl(session: OidcSession): string | null {
  if (!session.endSessionEndpoint) return null;
  const endpoint = validateEndpoint(session.endSessionEndpoint, "OIDC logout endpoint");
  endpoint.searchParams.set("id_token_hint", session.idToken);
  endpoint.searchParams.set("client_id", session.clientId);
  endpoint.searchParams.set("post_logout_redirect_uri", window.location.origin + "/");
  return endpoint.toString();
}
