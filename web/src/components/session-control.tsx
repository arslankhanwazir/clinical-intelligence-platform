"use client";

import { useEffect, useState } from "react";
import { KeyRound, LogOut } from "lucide-react";
import { isApiConfigured } from "@/lib/api-client";
import { useSessionAuth } from "@/lib/session-context";

// Shown only when a live API is configured. Enter a clinician access token and tenant ID for this browser session.
export function SessionControl() {
  const { auth, signIn, signOut } = useSessionAuth();
  const [mounted, setMounted] = useState(false);
  const [open, setOpen] = useState(false);
  const [token, setToken] = useState("");
  const [tenant, setTenant] = useState("");

  useEffect(() => {
    setMounted(true);
  }, []);

  if (!mounted || !isApiConfigured()) return null;

  if (auth) {
    return (
      <button type="button" className="button button-secondary !py-1.5 !text-xs" onClick={signOut}>
        <LogOut size={12} /> Sign out · tenant {auth.tenantId}
      </button>
    );
  }

  return (
    <div className="relative">
      <button type="button" className="button button-secondary !py-1.5 !text-xs" aria-expanded={open} onClick={() => setOpen((v) => !v)}>
        <KeyRound size={12} /> Sign in to API
      </button>
      {open ? (
        <form
          className="glass-panel absolute right-0 z-50 mt-2 flex w-72 flex-col gap-2 p-4"
          onSubmit={(e) => {
            e.preventDefault();
            signIn(token, tenant);
            setToken("");
            setOpen(false);
          }}
        >
          <label className="text-[11px] font-bold text-ink" htmlFor="session-tenant">Tenant ID</label>
          <input id="session-tenant" className="input text-xs" value={tenant} onChange={(e) => setTenant(e.target.value)} autoComplete="off" />
          <label className="text-[11px] font-bold text-ink" htmlFor="session-token">Clinician access token</label>
          <input id="session-token" type="password" className="input text-xs" value={token} onChange={(e) => setToken(e.target.value)} autoComplete="off" />
          <p className="text-[10px] text-muted">Kept in this browser tab only. Not stored. Use a synthetic test token.</p>
          <button type="submit" className="button button-primary !py-1.5 !text-xs" disabled={!token.trim() || !tenant.trim()}>Use for this session</button>
        </form>
      ) : null}
    </div>
  );
}
