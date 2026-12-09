"use client";

import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";
import type { AuthContext } from "@/lib/api-client";

// In-memory session only: the access token is never written to localStorage, sessionStorage or cookies.
// A full OIDC redirect flow (PKCE) replaces the manual token entry once a Keycloak realm is available (M4 gate).

type SessionValue = {
  auth: AuthContext | null;
  signIn: (accessToken: string, tenantId: string) => void;
  signOut: () => void;
};

const SessionAuthContext = createContext<SessionValue>({
  auth: null,
  signIn: () => undefined,
  signOut: () => undefined
});

export function SessionAuthProvider({ children }: { children: ReactNode }) {
  const [auth, setAuth] = useState<AuthContext | null>(null);

  const signIn = useCallback((accessToken: string, tenantId: string) => {
    const token = accessToken.trim();
    const tenant = tenantId.trim();
    setAuth(token && tenant ? { accessToken: token, tenantId: tenant } : null);
  }, []);

  const signOut = useCallback(() => setAuth(null), []);

  const value = useMemo(() => ({ auth, signIn, signOut }), [auth, signIn, signOut]);
  return <SessionAuthContext.Provider value={value}>{children}</SessionAuthContext.Provider>;
}

export function useSessionAuth(): SessionValue {
  return useContext(SessionAuthContext);
}
