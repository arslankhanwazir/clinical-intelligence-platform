"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import {
  Eye, EyeOff, Fingerprint, Pause, Play, Search, ShieldCheck, X
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { AnimatedNumber } from "@/components/animated-number";
import { TiltCard } from "@/components/tilt-card";
import { AuditEventItem, DataSourceKind, fetchAuditEvents } from "@/lib/api-client";
import { checkNewestFirstAuditWindow } from "@/lib/audit-chain";
import { useSessionAuth } from "@/lib/session-context";

export function AuditExplorer() {
  const { auth } = useSessionAuth();
  const [notice, setNotice] = useState<string | null>(null);
  const reduceMotion = useReducedMotion();
  const [events, setEvents] = useState<AuditEventItem[]>([]);
  const [sourceKind, setSourceKind] = useState<DataSourceKind>("synthetic");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedAction, setSelectedAction] = useState("all");
  const [maskPhi, setMaskPhi] = useState(true);
  const [sweeping, setSweeping] = useState(false);
  const [chainPaused, setChainPaused] = useState(false);
  const chainRef = useRef<HTMLOListElement>(null);

  const loadEvents = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await fetchAuditEvents(auth ?? undefined);
      setEvents(result.data);
      setSourceKind(result.source);
    } catch (err) {
      setEvents([]);
      setSourceKind("live");
      setError(err instanceof Error ? err.message : "Failed to load audit events");
    } finally {
      setLoading(false);
    }
  }, [auth]);

  useEffect(() => {
    void loadEvents();
  }, [loadEvents]);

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
      const matchesAction = selectedAction === "all" || e.action.includes(selectedAction);
      return matchesQuery && matchesAction;
    });
  }, [events, searchQuery, selectedAction]);

  const chainEvents = useMemo(() => events.slice(0, 10), [events]);
  const windowLinkage = useMemo(() => checkNewestFirstAuditWindow(events), [events]);
  const stripLinkage = useMemo(() => checkNewestFirstAuditWindow(chainEvents), [chainEvents]);

  const verifyLedgerIntegrity = () => {
    setSweeping(true);
    setTimeout(() => {
      setSweeping(false);
      setNotice(
        `Demonstration verification: Stored-hash linkage checked across ${windowLinkage.linksOk} of ${windowLinkage.linksTotal} adjacent links in the displayed newest-first window (window only; compares stored hash strings and does not recompute SHA-256). Server-side ledger tamper-evidence requires live audit database connectivity.`
      );
    }, reduceMotion ? 0 : 1100);
  };

  const togglePause = () => {
    setChainPaused((v) => !v);
  };

  return (
    <div className={`au-root${chainPaused ? " is-paused" : ""}`}>
      {notice ? (
        <div role="status" className="glass-panel mt-3 p-3 text-xs leading-relaxed">
          <strong>Demonstration notice:</strong> {notice}
        </div>
      ) : null}
      <PageHeading
        eyebrow="Governance · tamper-evident audit ledger"
        title="Audit & Security Explorer"
        description="Immutable, append-only security and clinical action log with cryptographic SHA-256 hash chaining and tenant isolation boundaries."
        action={
          <div className="flex items-center gap-2">
            <button className="button button-secondary" onClick={() => setMaskPhi(!maskPhi)}>
              {maskPhi ? <Eye size={14} /> : <EyeOff size={14} />}
              {maskPhi ? "Masked PHI view" : "Reveal full identifiers"}
            </button>
            <button className="button button-secondary" onClick={verifyLedgerIntegrity}>
              <Fingerprint size={14} /> Verify hash chain (Demo)
            </button>
          </div>
        }
      />

      <div className="au-disclaimer glass-panel">
        <div className="au-disclaimer-text">
          <Fingerprint size={16} className="au-accent-ico shrink-0" />
          <span>
            {sourceKind === "live" ? (
              <><strong>Live Audit Ledger Window:</strong> Displaying audit events returned by the configured API session. Client-side checks inspect stored hashes in the returned window only.</>
            ) : (
              <><strong>Synthetic Audit Fixtures:</strong> All audit entries displayed below are synthetic demonstration fixtures. The hash-chain verification tool runs an in-memory client-side check on these test events; it is not a claim of server-side database immutability.</>
            )}
          </span>
        </div>
        <StatusPill tone={sourceKind === "live" ? "success" : "neutral"}>
          {sourceKind === "live" ? "Live API" : "Synthetic fixture"}
        </StatusPill>
      </div>

      {error ? (
        <div role="alert" className="glass-panel mt-3 flex items-center justify-between gap-3 border border-rose-300 bg-rose-50/90 p-3 text-xs text-rose-900">
          <span><strong>Live API request failed:</strong> {error}</span>
          <button type="button" className="button button-secondary !py-1 !text-xs" onClick={() => void loadEvents()}>Retry</button>
        </div>
      ) : null}

      {/* Summary cards with 3D tilt */}
      <section className="au-metrics" aria-label="Ledger summary">
        <TiltCard className="au-metric glass-panel" index={0} max={5}>
          <div className="au-metric-body">
            <span className="data-label">Audit Event Records</span>
            <AnimatedNumber value={events.length} className="au-metric-value" />
            <span className="au-metric-note">Synthetic demonstration fixtures</span>
          </div>
        </TiltCard>
        <TiltCard className="au-metric glass-panel" index={1} max={5}>
          <div className="au-metric-body">
            <span className="data-label">Hash Chain Integrity Check</span>
            <span className="au-metric-text">{windowLinkage.allLinksValid ? "Simulated (Demo)" : "Broken link detected"}</span>
            <span className="au-metric-note">Stored-hash window comparison only</span>
          </div>
        </TiltCard>
        <TiltCard className="au-metric glass-panel" index={2} max={5}>
          <div className="au-metric-body">
            <span className="data-label">Restricted PHI Masking</span>
            <span className="au-metric-text au-teal">{maskPhi ? "Active" : "Exposed"}</span>
            <span className="au-metric-note">Audit actor privacy controls</span>
          </div>
        </TiltCard>
      </section>

      {/* Hash chain strip: newest-first display order matching the table below */}
      <section className="au-chain glass-panel" aria-labelledby="au-chain-title">
        <div className="au-chain-head">
          <div>
            <h2 id="au-chain-title" className="au-title">Event sequence (newest first · window only)</h2>
            <p className="au-sub">
              Linkage check on displayed events (window only; genesis check skipped on limited query):{" "}
              <strong>{windowLinkage.linksOk} of {windowLinkage.linksTotal}</strong> adjacent previous-hash links match.
              This compares stored hash strings only; it does not recompute SHA-256.
            </p>
          </div>
          <button type="button" className="au-pause" aria-pressed={chainPaused} onClick={togglePause}>
            {chainPaused ? <Play size={11} /> : <Pause size={11} />} {chainPaused ? "Play chain motion" : "Pause chain motion"}
          </button>
        </div>
        <div className="au-chain-scroll" tabIndex={0} role="region" aria-label="Scrollable audit event sequence">
          <ol ref={chainRef} className={`au-chain-list${sweeping ? " is-sweeping" : ""}`} aria-label="Audit event sequence">
            {chainEvents.map((e, i) => {
              const ok = stripLinkage.blockOk[i] ?? true;
              return (
                <li key={e.id} className="au-block-wrap" style={{ animationDelay: `${0.05 + i * 0.07}s` }}>
                  <div className={`au-block ${ok ? "is-ok" : "is-bad"}`}>
                    <span className="au-block-seq">#{String(e.id)}</span>
                    <span className="au-block-hash">{e.event_hash.slice(0, 10)}…</span>
                    <span className="au-block-action">{e.action}</span>
                  </div>
                  {i < chainEvents.length - 1 ? (
                    <span className={`au-link ${stripLinkage.adjacentLinksOk[i] ? "is-ok" : "is-bad"}`} style={{ ["--i" as string]: i }} aria-hidden="true">
                      <span className="au-link-pulse" />
                    </span>
                  ) : null}
                </li>
              );
            })}
          </ol>
        </div>
      </section>

      {/* Search and filters */}
      <section className="au-toolbar glass-panel">
        <div className="au-search">
          <Search size={15} className="au-search-ico" aria-hidden="true" />
          <input type="text" className="au-input" placeholder="Search by actor, action, resource ID, or correlation ID..." value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} aria-label="Search audit events" />
          {searchQuery ? (
            <button type="button" onClick={() => setSearchQuery("")} className="au-clear" aria-label="Clear search"><X size={13} /></button>
          ) : null}
        </div>
        <div className="au-filter">
          <span className="au-filter-label">Action Type:</span>
          <select className="au-select" value={selectedAction} onChange={(e) => setSelectedAction(e.target.value)} aria-label="Filter by action type">
            <option value="all">All Actions</option>
            <option value="encounter">Encounter Access</option>
            <option value="ai">AI Draft / Synthesis</option>
            <option value="patient">Patient Timeline Access</option>
            <option value="auth">Authentication &amp; Sessions</option>
          </select>
        </div>
      </section>

      <section className="au-table-card glass-panel">
        <div className="au-table-wrap" tabIndex={0} role="region" aria-label="Scrollable audit log table">
          <table className="au-table" aria-label="Audit log table">
            <thead>
              <tr>
                <th>Timestamp &amp; Sequence</th><th>Actor Identity</th><th>Action &amp; Event</th><th>Resource Type &amp; ID</th><th>Outcome</th><th>Correlation ID</th><th>Event SHA-256</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={7} className="au-empty">Loading audit events...</td></tr>
              ) : error ? (
                <tr><td colSpan={7} className="au-empty">Unable to load live audit events.</td></tr>
              ) : filteredEvents.length > 0 ? (
                filteredEvents.map((evt, i) => (
                  <tr key={evt.id} style={{ animationDelay: `${0.04 + i * 0.05}s` }}>
                    <td>
                      <span className="au-time">{evt.occurred_at}</span>
                      <div className="au-small">#{String(evt.id)}</div>
                    </td>
                    <td>
                      <AnimatePresence mode="wait" initial={false}>
                        <motion.div
                          key={maskPhi ? "masked" : "clear"}
                          className={`au-actor${maskPhi ? " is-masked" : ""}`}
                          initial={reduceMotion ? false : { x: -6 }}
                          animate={{ x: 0 }}
                          exit={reduceMotion ? {} : { x: 6 }}
                          transition={{ duration: 0.22 }}
                        >
                          {maskPhi ? evt.actor_sub.replace(/(.{3})(.*)(@.*)/, "$1***$3") : evt.actor_sub}
                        </motion.div>
                      </AnimatePresence>
                    </td>
                    <td><span className="au-action">{evt.action}</span></td>
                    <td>
                      <div className="au-res">{evt.resource_type}</div>
                      <div className="au-small">{evt.resource_id ?? "N/A"}</div>
                    </td>
                    <td><StatusPill tone={evt.outcome === "success" || evt.outcome === "passed" ? "success" : "neutral"}>{evt.outcome}</StatusPill></td>
                    <td><code className="au-small">{evt.correlation_id}</code></td>
                    <td>
                      <span className="au-hash" title={evt.event_hash}><Fingerprint size={12} className="au-accent-ico shrink-0" /> {evt.event_hash.slice(0, 10)}…</span>
                    </td>
                  </tr>
                ))
              ) : (
                <tr><td colSpan={7} className="au-empty">No audit records match the current query.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      <div className="au-standard glass-panel">
        <ShieldCheck size={15} className="au-teal-ico shrink-0" />
        <span><strong>Tamper-Evident Standard:</strong> Each audit event stores the SHA-256 hash of the preceding event, creating a continuous cryptographic chain. Any modification or deletion of past records invalidates all subsequent hashes, rendering unauthorized tampering immediately detectable.</span>
      </div>
    </div>
  );
}
