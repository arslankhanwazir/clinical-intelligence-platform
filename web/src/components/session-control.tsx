"use client";

import { useEffect, useState } from "react";
import { KeyRound, LogOut } from "lucide-react";
import { isApiConfigured } from "@/lib/api-client";
import { useSessionAuth } from "@/lib/session-context";

// Production uses OIDC Authorization Code + PKCE. Manual token entry is a
// development-only synthetic-test escape hatch and is never exposed in production.
export function SessionControl() {
  const {
    auth,
    oidcConfigured,
    oidcBusy,
    oidcError,
    oidcTenantIds,
    beginOidcLogin,
    selectOidcTenant,
    signIn,
    signOut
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
    if (oidcTenantIds.length > 0) setSelectedOidcTenant(oidcTenantIds[0]);
  }, [oidcTenantIds]);

  if (!mounted || !isApiConfigured()) return null;

  if (auth) {
    return (
      <button type="button" className="button button-secondary !py-1.5 !text-xs" onClick={signOut}>
        <LogOut size={12} /> Sign out · tenant {auth.tenantId}
      </button>
    );
  }

  if (oidcConfigured) {
    return (
      <div className="relative flex flex-col items-end gap-2">
        {oidcTenantIds.length > 1 ? (
          <div className="glass-panel flex w-64 flex-col gap-2 p-3">
            <label className="text-[11px] font-bold text-ink" htmlFor="oidc-tenant-selection">
              Choose your authorised tenant
            </label>
            <select
              id="oidc-tenant-selection"
              className="input text-xs"
              value={selectedOidcTenant}
              onChange={(event) => setSelectedOidcTenant(event.target.value)}
            >
              {oidcTenantIds.map((tenantId) => (
                <option key={tenantId} value={tenantId}>{tenantId}</option>
              ))}
            </select>
            <button
              type="button"
              className="button button-primary !py-1.5 !text-xs"
              onClick={() => selectOidcTenant(selectedOidcTenant)}
              disabled={!selectedOidcTenant || !oidcTenantIds.includes(selectedOidcTenant)}
            >
              Continue to workspace
            </button>
          </div>
        ) : (
          <button
            type="button"
            className="button button-secondary !py-1.5 !text-xs"
            onClick={() => void beginOidcLogin()}
            disabled={oidcBusy}
          >
            <KeyRound size={12} /> {oidcBusy ? "Connecting…" : "Sign in with organization account"}
          </button>
        )}
        {oidcError ? <p role="alert" className="max-w-72 text-[10px] text-rose-700">{oidcError}</p> : null}
      </div>
    );
  }

  if (process.env.NODE_ENV === "production") {
    return <span className="text-[10px] text-muted">Identity provider not configured</span>;
  }

  return (
    <div className="relative">
      <button
        type="button"
        className="button button-secondary !py-1.5 !text-xs"
        aria-expanded={open}
        onClick={() => setOpen((value) => !value)}
      >
        <KeyRound size={12} /> Sign in to API
      </button>
      {open ? (
        <form
          className="glass-panel absolute right-0 z-50 mt-2 flex w-72 flex-col gap-2 p-4"
          onSubmit={(event) => {
            event.preventDefault();
            signIn(token, tenant);
            setToken("");
            setOpen(false);
          }}
        >
          <div className="text-[10px] font-bold uppercase tracking-wide text-muted">Development test session only</div>
          <label className="text-[11px] font-bold text-ink" htmlFor="session-tenant">Tenant ID</label>
          <input
            id="session-tenant"
            className="input text-xs"
            value={tenant}
            onChange={(event) => setTenant(event.target.value)}
            autoComplete="off"
          />
          <label className="text-[11px] font-bold text-ink" htmlFor="session-token">Synthetic test access token</label>
          <input
            id="session-token"
            type="password"
            className="input text-xs"
            value={token}
            onChange={(event) => setToken(event.target.value)}
            autoComplete="off"
          />
          <p className="text-[10px] text-muted">Kept in React memory only. Not stored. Use a synthetic test token.</p>
          <button
            type="submit"
            className="button button-primary !py-1.5 !text-xs"
            disabled={!token.trim() || !tenant.trim()}
          >
            Use for this session
          </button>
        </form>
      ) : null}
    </div>
  );
}
