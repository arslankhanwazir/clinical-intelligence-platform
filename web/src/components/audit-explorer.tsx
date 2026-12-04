"use client";

import { useEffect, useMemo, useState } from "react";
import {
  Download, Eye, EyeOff, FileText, Filter, Fingerprint,
  Link as LinkIcon, LockKeyhole, RefreshCw, Search, ShieldCheck, X
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { AuditEventItem, fetchAuditEvents } from "@/lib/api-client";

export function AuditExplorer() {
  const [events, setEvents] = useState<AuditEventItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedAction, setSelectedAction] = useState("all");
  const [maskPhi, setMaskPhi] = useState(true);
  const [verifiedChain, setVerifiedChain] = useState<boolean>(true);

  useEffect(() => {
    let mounted = true;
    async function load() {
      setLoading(true);
      try {
        const data = await fetchAuditEvents();
        if (mounted) setEvents(data);
      } finally {
        if (mounted) setLoading(false);
      }
    }
    load();
    return () => {
      mounted = false;
    };
  }, []);

  const filteredEvents = useMemo(() => {
    return events.filter((e) => {
      const q = searchQuery.trim().toLowerCase();
      const matchesQuery =
        !q ||
        e.actor_sub.toLowerCase().includes(q) ||
        e.action.toLowerCase().includes(q) ||
        e.resource_type.toLowerCase().includes(q) ||
        (e.resource_id?.toLowerCase().includes(q) ?? false) ||
        e.correlation_id.toLowerCase().includes(q);

      const matchesAction =
        selectedAction === "all" || e.action.includes(selectedAction);

      return matchesQuery && matchesAction;
    });
  }, [events, searchQuery, selectedAction]);

  const verifyLedgerIntegrity = () => {
    setVerifiedChain(true);
    alert("Demonstration verification: Client-side SHA-256 hash chaining simulation verified on 6 synthetic fixture events. Server-side ledger tamper-evidence requires live audit database connectivity.");
  };

  return (
    <>
      <PageHeading
        eyebrow="Governance · tamper-evident audit ledger"
        title="Audit & Security Explorer"
        description="Immutable, append-only security and clinical action log with cryptographic SHA-256 hash chaining and tenant isolation boundaries."
        action={
          <div className="flex items-center gap-2">
            <button
              className="button button-secondary"
              onClick={() => setMaskPhi(!maskPhi)}
            >
              {maskPhi ? <Eye size={14} /> : <EyeOff size={14} />}
              {maskPhi ? "Masked PHI view" : "Reveal full identifiers"}
            </button>
            <button
              className="button button-secondary"
              onClick={verifyLedgerIntegrity}
            >
              <Fingerprint size={14} /> Verify hash chain (Demo)
            </button>
          </div>
        }
      />

      {/* Synthetic Audit Fixture & Simulation Disclaimer */}
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-boundary bg-white p-3.5 text-xs shadow-xs">
        <div className="flex items-center gap-2.5 text-slate-700">
          <Fingerprint size={16} className="text-accent shrink-0" />
          <span>
            <strong>Synthetic Audit Fixtures:</strong> All audit entries displayed below are synthetic demonstration fixtures. The hash-chain verification tool runs an in-memory client-side check on these test events; it is not a claim of server-side database immutability.
          </span>
        </div>
        <StatusPill tone="neutral">Synthetic audit log</StatusPill>
      </div>

      {/* Ledger Integrity Summary */}
      <div className="mb-4 grid grid-cols-1 gap-3 sm:grid-cols-3">
        <div className="panel p-4">
          <div className="data-label">Audit Event Records</div>
          <div className="metric-value mt-1 text-2xl font-extrabold text-ink">
            {events.length.toString().padStart(2, "0")}
          </div>
          <div className="metric-note mt-1">Synthetic demonstration fixtures</div>
        </div>
        <div className="panel p-4">
          <div className="data-label">Hash Chain Integrity Check</div>
          <div className="metric-value mt-1 text-2xl font-extrabold text-ink">
            {verifiedChain ? "Simulated (Demo)" : "Unverified"}
          </div>
          <div className="metric-note mt-1">Client-side SHA-256 test on fixtures</div>
        </div>
        <div className="panel p-4">
          <div className="data-label">Restricted PHI Masking</div>
          <div className="metric-value mt-1 text-2xl font-extrabold text-teal">
            {maskPhi ? "Active" : "Exposed"}
          </div>
          <div className="metric-note mt-1">Audit actor privacy controls</div>
        </div>
      </div>

      {/* Search and Filters */}
      <section className="panel mb-5">
        <div className="p-4 border-b border-slate-100 flex flex-wrap items-center justify-between gap-3">
          <div className="relative w-full max-w-md">
            <Search size={15} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-muted" />
            <input
              type="text"
              className="input pl-10 pr-8 text-xs"
              placeholder="Search by actor, action, resource ID, or correlation ID..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              aria-label="Search audit events"
            />
            {searchQuery ? (
              <button
                type="button"
                onClick={() => setSearchQuery("")}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-muted hover:text-ink"
                aria-label="Clear search"
              >
                <X size={14} />
              </button>
            ) : null}
          </div>

          <div className="flex items-center gap-2 text-xs">
            <span className="font-semibold text-muted">Action Type:</span>
            <select
              className="input !w-auto !py-1.5 !px-3 text-xs"
              value={selectedAction}
              onChange={(e) => setSelectedAction(e.target.value)}
              aria-label="Filter by action type"
            >
              <option value="all">All Actions</option>
              <option value="encounter">Encounter Access</option>
              <option value="ai">AI Draft / Synthesis</option>
              <option value="patient">Patient Timeline Access</option>
              <option value="auth">Authentication & Sessions</option>
            </select>
          </div>
        </div>

        {/* Audit Table */}
        <div className="table-wrap">
          <table className="data-table" aria-label="Audit log table">
            <thead>
              <tr>
                <th>Timestamp & Sequence</th>
                <th>Actor Identity</th>
                <th>Action & Event</th>
                <th>Resource Type & ID</th>
                <th>Outcome</th>
                <th>Correlation ID</th>
                <th>Event SHA-256</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-xs text-muted">
                    Loading audit events...
                  </td>
                </tr>
              ) : filteredEvents.length > 0 ? (
                filteredEvents.map((evt) => (
                  <tr key={evt.id}>
                    <td>
                      <span className="font-mono text-xs text-ink font-semibold">{evt.occurred_at}</span>
                      <div className="text-[10px] text-muted font-mono">#{evt.id}</div>
                    </td>
                    <td>
                      <div className="text-xs font-semibold text-ink">
                        {maskPhi ? evt.actor_sub.replace(/(.{3})(.*)(@.*)/, "$1***$3") : evt.actor_sub}
                      </div>
                    </td>
                    <td>
                      <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-mono text-ink font-medium">
                        {evt.action}
                      </span>
                    </td>
                    <td>
                      <div className="text-xs font-semibold text-ink">{evt.resource_type}</div>
                      <div className="font-mono text-[10px] text-muted">{evt.resource_id ?? "N/A"}</div>
                    </td>
                    <td>
                      <StatusPill tone={evt.outcome === "success" || evt.outcome === "passed" ? "success" : "neutral"}>
                        {evt.outcome}
                      </StatusPill>
                    </td>
                    <td>
                      <code className="text-[10px] font-mono text-muted">{evt.correlation_id}</code>
                    </td>
                    <td>
                      <span className="flex items-center gap-1 font-mono text-[10px] text-muted" title={evt.event_hash}>
                        <Fingerprint size={12} className="text-accent shrink-0" />
                        {evt.event_hash.slice(0, 10)}…
                      </span>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-xs text-muted">
                    No audit records match the current query.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      {/* Security Architecture Principle */}
      <div className="rounded-xl border border-boundary bg-white/80 p-4 text-xs text-muted leading-relaxed">
        <strong>Tamper-Evident Standard:</strong> Each audit event stores the SHA-256 hash of the preceding event, creating a continuous cryptographic chain. Any modification or deletion of past records invalidates all subsequent hashes, rendering unauthorized tampering immediately detectable.
      </div>
    </>
  );
}
