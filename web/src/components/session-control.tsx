"use client";

import { useEffect, useState } from "react";
import { Building2, KeyRound, LogOut, ShieldAlert } from "lucide-react";
import { isApiConfigured } from "@/lib/api-client";
import { useSessionAuth } from "@/lib/session-context";

export function SessionControl() {
  const {
    auth,
    signIn,
    signOut,
    oidcConfigured,
    manualTokenAllowed,
    pendingTenants,
    authError,
    clearAuthError,
    beginOidcSignIn,
    selectTenant
  } = useSessionAuth();
  const [mounted, setMounted] = useState(false);
  const [open, setOpen] = useState(false);
  const [token, setToken] = useState("");
  const [tenant, setTenant] = useState("");
  const [selectedOidcTenant, setSelectedOidcTenant] = useState("");

  useEffect(() => {
    setMounted(true);
  }, []);

  useEffect(() => {
    if (pendingTenants.length > 0) {
      setSelectedOidcTenant(pendingTenants[0]);
    } else {
      setSelectedOidcTenant("");
    }
  }, [pendingTenants]);

  if (!mounted || !isApiConfigured()) return null;

  if (auth) {
    return (
      <button
        type="button"
        className="button button-secondary !py-1.5 !text-xs"
        onClick={() => void signOut()}
      >
        <LogOut size={12} /> Sign out · tenant {auth.tenantId}
      </button>
    );
  }

  if (pendingTenants.length > 0) {
    return (
      <form
        className="glass-panel absolute right-4 top-16 z-50 flex w-80 flex-col gap-2 p-4"
        onSubmit={(event) => {
          event.preventDefault();
          selectTenant(selectedOidcTenant);
        }}
      >
        <div className="flex items-center gap-2 text-xs font-bold text-ink">
          <Building2 size={14} /> Select your authorized tenant
        </div>
        <label className="text-[11px] font-bold text-ink" htmlFor="oidc-tenant">
          Tenant
        </label>
        <select
          id="oidc-tenant"
          className="sx-input w-full"
          value={selectedOidcTenant}
          onChange={(event) => setSelectedOidcTenant(event.target.value)}
        >
          {pendingTenants.map((tenantId) => (
            <option key={tenantId} value={tenantId}>{tenantId}</option>
          ))}
        </select>
        <p className="text-[10px] text-muted">
          Choices come from the signed access token. The API checks tenant membership again on every request.
        </p>
        <div className="flex items-center justify-end gap-2">
          <button
            type="button"
            className="button button-secondary !py-1.5 !text-xs"
            onClick={() => void signOut()}
          >
            Cancel
          </button>
          <button type="submit" className="button button-primary !py-1.5 !text-xs" disabled={!selectedOidcTenant}>
            Continue
          </button>
        </div>
      </form>
    );
  }

  return (
    <div className="relative flex flex-col items-end gap-2">
      {oidcConfigured ? (
        <button
          type="button"
          className="button button-secondary !py-1.5 !text-xs"
          onClick={() => {
            clearAuthError();
            void beginOidcSignIn();
          }}
        >
          <Building2 size={12} /> Sign in with organization
        </button>
      ) : manualTokenAllowed ? (
        <button
          type="button"
          className="button button-secondary !py-1.5 !text-xs"
          aria-expanded={open}
          onClick={() => setOpen((value) => !value)}
        >
          <KeyRound size={12} /> Sign in to API
        </button>
      ) : (
        <span className="text-[10px] text-muted">Organization identity provider not configured</span>
      )}

      {manualTokenAllowed && open ? (
        <form
          className="glass-panel absolute right-0 top-9 z-50 flex w-72 flex-col gap-2 p-4"
          onSubmit={(event) => {
            event.preventDefault();
            signIn(token, tenant);
            setToken("");
            setOpen(false);
          }}
        >
          <div className="text-[10px] font-bold uppercase tracking-wide text-amber-800">
            Local development fallback only
          </div>
          <label className="text-[11px] font-bold text-ink" htmlFor="session-tenant">Tenant ID</label>
          <input
            id="session-tenant"
            className="input text-xs"
            value={tenant}
            onChange={(event) => setTenant(event.target.value)}
            autoComplete="off"
          />
          <label className="text-[11px] font-bold text-ink" htmlFor="session-token">
            Clinician access token
          </label>
          <input
            id="session-token"
            type="password"
            className="input text-xs"
            value={token}
            onChange={(event) => setToken(event.target.value)}
            autoComplete="off"
          />
          <p className="text-[10px] text-muted">
            Kept in this browser tab only. Do not use this fallback for production access.
          </p>
          <button
            type="submit"
            className="button button-primary !py-1.5 !text-xs"
            disabled={!token.trim() || !tenant.trim()}
          >
            Use for this session
          </button>
        </form>
      ) : null}

      {authError ? (
        <div
          role="alert"
          className="flex max-w-80 items-start gap-2 rounded-md border border-rose-300/50 bg-rose-50 p-2 text-[10px] text-rose-800"
        >
          <ShieldAlert size={12} className="mt-0.5 shrink-0" />
          <span>{authError}</span>
        </div>
      ) : null}
    </div>
  );
}
