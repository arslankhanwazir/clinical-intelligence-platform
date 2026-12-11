"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode
} from "react";
import type { AuthContext } from "@/lib/api-client";
import {
  beginOidcAuthorization,
  buildOidcLogoutUrl,
  completeOidcAuthorization,
  isOidcConfigured,
  type OidcSession
} from "@/lib/oidc";

// Access and ID tokens are held in React memory only. The short-lived PKCE
// verifier/state/nonce is kept in sessionStorage for the redirect round-trip.
// Refresh tokens and offline_access are deliberately not requested or persisted.

type PendingOidcSession = OidcSession;

type SessionValue = {
  auth: AuthContext | null;
  oidcConfigured: boolean;
  oidcBusy: boolean;
  oidcError: string | null;
  oidcTenantIds: string[];
  beginOidcLogin: () => Promise<void>;
  selectOidcTenant: (tenantId: string) => void;
  signIn: (accessToken: string, tenantId: string) => void;
  signOut: () => void;
};

const SessionAuthContext = createContext<SessionValue>({
  auth: null,
  oidcConfigured: false,
  oidcBusy: false,
  oidcError: null,
  oidcTenantIds: [],
  beginOidcLogin: async () => undefined,
  selectOidcTenant: () => undefined,
  signIn: () => undefined,
  signOut: () => undefined
});

export function SessionAuthProvider({ children }: { children: ReactNode }) {
  const [auth, setAuth] = useState<AuthContext | null>(null);
  const [oidcConfigured, setOidcConfigured] = useState(false);
  const [oidcBusy, setOidcBusy] = useState(false);
  const [oidcError, setOidcError] = useState<string | null>(null);
  const [pendingOidcSession, setPendingOidcSession] = useState<PendingOidcSession | null>(null);
  const [activeOidcSession, setActiveOidcSession] = useState<OidcSession | null>(null);
  const callbackStarted = useRef(false);

  useEffect(() => {
    setOidcConfigured(isOidcConfigured());
  }, []);

  useEffect(() => {
    if (typeof window === "undefined" || callbackStarted.current) return;
    const callbackUrl = new URL(window.location.href);
    if (!callbackUrl.searchParams.has("code") && !callbackUrl.searchParams.has("error")) return;
    callbackStarted.current = true;
    setOidcBusy(true);
    setOidcError(null);
    window.history.replaceState({}, document.title, callbackUrl.pathname + callbackUrl.hash);

    void completeOidcAuthorization(callbackUrl)
      .then((session) => {
        if (session.tenantIds.length === 1) {
          setAuth({ accessToken: session.accessToken, tenantId: session.tenantIds[0] });
          setActiveOidcSession(session);
          setPendingOidcSession(null);
        } else {
          setAuth(null);
          setActiveOidcSession(null);
          setPendingOidcSession(session);
        }
      })
      .catch((error: unknown) => {
        setAuth(null);
        setPendingOidcSession(null);
        setActiveOidcSession(null);
        setOidcError(error instanceof Error ? error.message : "OIDC sign-in failed");
      })
      .finally(() => setOidcBusy(false));
  }, []);

  const beginOidcLogin = useCallback(async () => {
    setOidcBusy(true);
    setOidcError(null);
    try {
      await beginOidcAuthorization();
    } catch (error) {
      setOidcError(error instanceof Error ? error.message : "Unable to start OIDC sign-in");
      setOidcBusy(false);
    }
  }, []);

  const selectOidcTenant = useCallback((tenantId: string) => {
    if (!pendingOidcSession || !pendingOidcSession.tenantIds.includes(tenantId)) return;
    setAuth({ accessToken: pendingOidcSession.accessToken, tenantId });
    setActiveOidcSession(pendingOidcSession);
    setPendingOidcSession(null);
    setOidcError(null);
  }, [pendingOidcSession]);

  const signIn = useCallback((accessToken: string, tenantId: string) => {
    const token = accessToken.trim();
    const tenant = tenantId.trim();
    setPendingOidcSession(null);
    setActiveOidcSession(null);
    setAuth(token && tenant ? { accessToken: token, tenantId: tenant } : null);
    setOidcError(null);
  }, []);

  const signOut = useCallback(() => {
    const logoutUrl = activeOidcSession ? buildOidcLogoutUrl(activeOidcSession) : null;
    setAuth(null);
    setPendingOidcSession(null);
    setActiveOidcSession(null);
    setOidcError(null);
    if (logoutUrl && typeof window !== "undefined") window.location.assign(logoutUrl);
  }, [activeOidcSession]);

  const value = useMemo<SessionValue>(() => ({
    auth,
    oidcConfigured,
    oidcBusy,
    oidcError,
    oidcTenantIds: pendingOidcSession?.tenantIds ?? [],
    beginOidcLogin,
    selectOidcTenant,
    signIn,
    signOut
  }), [
    auth,
    oidcConfigured,
    oidcBusy,
    oidcError,
    pendingOidcSession,
    beginOidcLogin,
    selectOidcTenant,
    signIn,
    signOut
  ]);

  return <SessionAuthContext.Provider value={value}>{children}</SessionAuthContext.Provider>;
}

export function useSessionAuth(): SessionValue {
  return useContext(SessionAuthContext);
}
