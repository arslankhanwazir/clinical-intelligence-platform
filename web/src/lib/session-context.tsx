"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode
} from "react";
import {
  InMemoryWebStorage,
  UserManager,
  WebStorageStateStore
} from "oidc-client-ts";
import type { AuthContext } from "@/lib/api-client";

type OidcRuntimeConfig = {
  authority?: unknown;
  clientId?: unknown;
  scope?: unknown;
  acrValues?: unknown;
};

declare global {
  interface Window {
    __NORTHSTAR_OIDC_CONFIG__?: OidcRuntimeConfig;
  }
}

type OidcConfig = {
  authority: string;
  clientId: string;
  scope: string;
  acrValues?: string;
};

type SessionValue = {
  auth: AuthContext | null;
  signIn: (accessToken: string, tenantId: string) => void;
  signOut: () => Promise<void>;
  oidcConfigured: boolean;
  manualTokenAllowed: boolean;
  pendingTenants: string[];
  authError: string | null;
  clearAuthError: () => void;
  beginOidcSignIn: () => Promise<void>;
  completeOidcCallback: () => Promise<void>;
  completeOidcSignOut: () => Promise<void>;
  selectTenant: (tenantId: string) => void;
};

const SessionAuthContext = createContext<SessionValue>({
  auth: null,
  signIn: () => undefined,
  signOut: async () => undefined,
  oidcConfigured: false,
  manualTokenAllowed: false,
  pendingTenants: [],
  authError: null,
  clearAuthError: () => undefined,
  beginOidcSignIn: async () => undefined,
  completeOidcCallback: async () => undefined,
  completeOidcSignOut: async () => undefined,
  selectTenant: () => undefined
});

let cachedManager: UserManager | null = null;
let cachedManagerKey: string | null = null;

function readOidcConfig(): OidcConfig | null {
  const runtime = typeof window !== "undefined" ? window.__NORTHSTAR_OIDC_CONFIG__ : undefined;
  const authorityValue = runtime?.authority ?? process.env.NEXT_PUBLIC_OIDC_AUTHORITY;
  const clientIdValue = runtime?.clientId ?? process.env.NEXT_PUBLIC_OIDC_CLIENT_ID;
  const scopeValue = runtime?.scope ?? process.env.NEXT_PUBLIC_OIDC_SCOPE;
  const acrValue = runtime?.acrValues ?? process.env.NEXT_PUBLIC_OIDC_ACR_VALUES;

  if (typeof authorityValue !== "string" || typeof clientIdValue !== "string") return null;
  const authority = authorityValue.trim().replace(/\/$/, "");
  const clientId = clientIdValue.trim();
  if (!authority || !clientId) return null;

  try {
    const parsed = new URL(authority);
    const loopbackHttp =
      parsed.protocol === "http:" &&
      ["localhost", "127.0.0.1", "[::1]"].includes(parsed.hostname.toLowerCase());
    if (
      (parsed.protocol !== "https:" && !loopbackHttp) ||
      parsed.username ||
      parsed.password ||
      parsed.search ||
      parsed.hash
    ) {
      return null;
    }
  } catch {
    return null;
  }

  return {
    authority,
    clientId,
    scope: typeof scopeValue === "string" && scopeValue.trim()
      ? scopeValue.trim()
      : "openid profile email",
    ...(typeof acrValue === "string" && acrValue.trim()
      ? { acrValues: acrValue.trim() }
      : {})
  };
}

function getOidcManager(): UserManager {
  if (typeof window === "undefined") {
    throw new Error("OIDC sign-in is available only in a browser.");
  }
  const config = readOidcConfig();
  if (!config) throw new Error("The organization identity provider is not configured.");

  const managerKey = JSON.stringify(config);
  if (cachedManager && cachedManagerKey === managerKey) return cachedManager;

  // The protocol transaction (state, nonce and PKCE verifier) survives only the
  // provider redirect in sessionStorage. User tokens are kept in memory only.
  cachedManager = new UserManager({
    authority: config.authority,
    client_id: config.clientId,
    redirect_uri: window.location.origin + "/auth/callback",
    post_logout_redirect_uri: window.location.origin + "/auth/logout/callback",
    response_type: "code",
    scope: config.scope,
    ...(config.acrValues ? { acr_values: config.acrValues } : {}),
    automaticSilentRenew: false,
    monitorSession: false,
    loadUserInfo: false,
    filterProtocolClaims: true,
    stateStore: new WebStorageStateStore({
      store: window.sessionStorage,
      prefix: "northstar.oidc.state."
    }),
    userStore: new WebStorageStateStore({
      store: new InMemoryWebStorage(),
      prefix: "northstar.oidc.user."
    })
  });
  cachedManagerKey = managerKey;
  return cachedManager;
}

function tenantIdsFromAccessToken(accessToken: string): string[] {
  const parts = accessToken.split(".");
  if (parts.length !== 3) throw new Error("The identity provider returned a non-JWT access token.");

  const encoded = parts[1].replace(/-/g, "+").replace(/_/g, "/");
  const padded = encoded.padEnd(Math.ceil(encoded.length / 4) * 4, "=");
  const bytes = Uint8Array.from(atob(padded), (character) => character.charCodeAt(0));
  const claims = JSON.parse(new TextDecoder().decode(bytes)) as Record<string, unknown>;
  const raw = Array.isArray(claims.tenant_ids)
    ? claims.tenant_ids
    : typeof claims.tenant_id === "string"
      ? [claims.tenant_id]
      : [];
  const tenantIds = [...new Set(raw.filter(
    (value): value is string =>
      typeof value === "string" &&
      /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(value)
  ))];
  if (tenantIds.length === 0) {
    throw new Error("The access token has no valid tenant_ids claim. Ask the identity administrator to configure the NORTHSTAR tenant claim mapper.");
  }
  return tenantIds;
}

function readableError(error: unknown, fallback: string): string {
  if (error instanceof Error && error.message) return error.message.slice(0, 300);
  return fallback;
}

export function SessionAuthProvider({ children }: { children: ReactNode }) {
  const [auth, setAuth] = useState<AuthContext | null>(null);
  const [authMethod, setAuthMethod] = useState<"oidc" | "manual" | null>(null);
  const [pendingAccessToken, setPendingAccessToken] = useState<string | null>(null);
  const [pendingTenants, setPendingTenants] = useState<string[]>([]);
  const [authError, setAuthError] = useState<string | null>(null);
  const [oidcConfigured, setOidcConfigured] = useState(false);
  const manualTokenAllowed = process.env.NEXT_PUBLIC_ALLOW_MANUAL_TOKEN === "true";

  useEffect(() => {
    setOidcConfigured(readOidcConfig() !== null);
  }, []);

  const signIn = useCallback((accessToken: string, tenantId: string) => {
    const token = accessToken.trim();
    const tenant = tenantId.trim();
    setAuth(token && tenant ? { accessToken: token, tenantId: tenant } : null);
    setAuthMethod(token && tenant ? "manual" : null);
    setPendingAccessToken(null);
    setPendingTenants([]);
    setAuthError(null);
  }, []);

  const clearLocalSession = useCallback(() => {
    setAuth(null);
    setAuthMethod(null);
    setPendingAccessToken(null);
    setPendingTenants([]);
  }, []);

  const signOut = useCallback(async () => {
    const shouldUseProviderLogout = authMethod === "oidc" && readOidcConfig() !== null;
    clearLocalSession();
    setAuthError(null);
    if (!shouldUseProviderLogout) return;
    try {
      await getOidcManager().signoutRedirect();
    } catch (error) {
      await getOidcManager().removeUser().catch(() => undefined);
      setAuthError(readableError(error, "Local sign-out completed; provider sign-out could not be completed."));
    }
  }, [authMethod, clearLocalSession]);

  const beginOidcSignIn = useCallback(async () => {
    setAuthError(null);
    try {
      // oidc-client-ts validates a nonce when one is supplied but does not
      // generate one automatically. Bind a fresh CSPRNG nonce to this
      // state/PKCE transaction so the signed ID token is checked on callback.
      const nonce = window.crypto.randomUUID();
      await getOidcManager().signinRedirect({ nonce });
    } catch (error) {
      setAuthError(readableError(error, "Unable to start organization sign-in."));
    }
  }, []);

  const completeOidcCallback = useCallback(async () => {
    setAuthError(null);
    try {
      const user = await getOidcManager().signinRedirectCallback();
      if (!user?.access_token || user.expired) {
        throw new Error("The identity provider did not return a valid, active access token.");
      }
      const tenants = tenantIdsFromAccessToken(user.access_token);
      setAuthMethod("oidc");
      if (tenants.length === 1) {
        setAuth({ accessToken: user.access_token, tenantId: tenants[0] });
        setPendingAccessToken(null);
        setPendingTenants([]);
      } else {
        setAuth(null);
        setPendingAccessToken(user.access_token);
        setPendingTenants(tenants);
      }
    } catch (error) {
      await getOidcManager().removeUser().catch(() => undefined);
      clearLocalSession();
      setAuthError(readableError(error, "Organization sign-in could not be verified."));
    }
  }, [clearLocalSession]);

  const completeOidcSignOut = useCallback(async () => {
    try {
      await getOidcManager().signoutRedirectCallback();
    } catch {
      await getOidcManager().removeUser().catch(() => undefined);
    } finally {
      clearLocalSession();
      setAuthError(null);
    }
  }, [clearLocalSession]);

  const selectTenant = useCallback((tenantId: string) => {
    if (!pendingAccessToken || !pendingTenants.includes(tenantId)) return;
    setAuth({ accessToken: pendingAccessToken, tenantId });
    setAuthMethod("oidc");
    setPendingAccessToken(null);
    setPendingTenants([]);
    setAuthError(null);
  }, [pendingAccessToken, pendingTenants]);

  useEffect(() => {
    if (!oidcConfigured) return;
    let manager: UserManager;
    try {
      manager = getOidcManager();
    } catch {
      return;
    }
    const handleExpired = () => {
      clearLocalSession();
      setAuthError("Your organization session expired. Sign in again to continue.");
    };
    manager.events.addAccessTokenExpired(handleExpired);
    return () => manager.events.removeAccessTokenExpired(handleExpired);
  }, [clearLocalSession, oidcConfigured]);

  const value = useMemo(() => ({
    auth,
    signIn,
    signOut,
    oidcConfigured,
    manualTokenAllowed,
    pendingTenants,
    authError,
    clearAuthError: () => setAuthError(null),
    beginOidcSignIn,
    completeOidcCallback,
    completeOidcSignOut,
    selectTenant
  }), [
    auth,
    signIn,
    signOut,
    oidcConfigured,
    manualTokenAllowed,
    pendingTenants,
    authError,
    beginOidcSignIn,
    completeOidcCallback,
    completeOidcSignOut,
    selectTenant
  ]);

  return <SessionAuthContext.Provider value={value}>{children}</SessionAuthContext.Provider>;
}

export function useSessionAuth(): SessionValue {
  return useContext(SessionAuthContext);
}
