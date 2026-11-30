"use client";

import { useEffect, useMemo, useState } from "react";
import {
  AlertCircle, BookOpen, CalendarClock, CheckCircle2, ChevronRight,
  FileCheck2, FileSearch, FileText, Filter, Fingerprint, GitCompare,
  Info, RefreshCw, Search, ShieldCheck, X
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import {
  EvidenceSourceItem,
  fetchEvidenceSources
} from "@/lib/api-client";
import { formatDate } from "@/lib/utils";

export function EvidenceLibrary() {
  const [sources, setSources] = useState<EvidenceSourceItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [jurisdictionFilter, setJurisdictionFilter] = useState("all");
  const [stateFilter, setStateFilter] = useState("all");
  const [selectedSource, setSelectedSource] = useState<EvidenceSourceItem | null>(null);
  const [showVersionDiff, setShowVersionDiff] = useState(false);

  useEffect(() => {
    let mounted = true;
    async function loadSources() {
      setLoading(true);
      try {
        const data = await fetchEvidenceSources();
        if (mounted) setSources(data);
      } finally {
        if (mounted) setLoading(false);
      }
    }
    loadSources();
    return () => {
      mounted = false;
    };
  }, []);

  const filteredSources = useMemo(() => {
    return sources.filter((s) => {
      const q = searchQuery.trim().toLowerCase();
      const matchesQuery =
        !q ||
        s.title.toLowerCase().includes(q) ||
        s.source_id.toLowerCase().includes(q) ||
        s.publisher.toLowerCase().includes(q) ||
        s.licence.toLowerCase().includes(q);

      const matchesJurisdiction =
        jurisdictionFilter === "all" || s.jurisdiction === jurisdictionFilter;

      const matchesState =
        stateFilter === "all" || s.review_state === stateFilter;

      return matchesQuery && matchesJurisdiction && matchesState;
    });
  }, [sources, searchQuery, jurisdictionFilter, stateFilter]);

  const approvedCount = sources.filter((s) => s.review_state === "approved").length;
  const expiredCount = sources.filter((s) => s.freshness_state === "expired" || s.review_state === "expired").length;
  const inReviewCount = sources.filter((s) => s.review_state === "draft" || s.review_state === "in_review").length;

  return (
    <>
      <PageHeading
        eyebrow="M7 · clinical evidence registry & search"
        title="Evidence Library"
        description="Immutable registry of clinician-reviewed guideline documents, exact page/section citations, document hashes, and rights states."
        action={
          <button
            className="button button-secondary"
            onClick={() => setShowVersionDiff(true)}
          >
            <GitCompare size={14} /> Compare versions (v1.0 vs v1.1)
          </button>
        }
      />

      {/* Metrics Row */}
      <div className="mb-4 grid grid-cols-1 gap-3 sm:grid-cols-4">
        <div className="panel p-4">
          <div className="data-label">Total Registered Versions</div>
          <div className="metric-value mt-1 text-2xl font-extrabold text-ink">
            {sources.length.toString().padStart(2, "0")}
          </div>
          <div className="metric-note mt-1">Immutable manifest checksums</div>
        </div>
        <div className="panel p-4">
          <div className="data-label">Approved Sources</div>
          <div className="metric-value mt-1 text-2xl font-extrabold text-success">
            {approvedCount.toString().padStart(2, "0")}
          </div>
          <div className="metric-note mt-1">Eligible for decision support</div>
        </div>
        <div className="panel p-4">
          <div className="data-label">In-Review / Draft</div>
          <div className="metric-value mt-1 text-2xl font-extrabold text-accent">
            {inReviewCount.toString().padStart(2, "0")}
          </div>
          <div className="metric-note mt-1">Pending clinician sign-off</div>
        </div>
        <div className="panel p-4">
          <div className="data-label">Expired / Superseded</div>
          <div className="metric-value mt-1 text-2xl font-extrabold text-caution">
            {expiredCount.toString().padStart(2, "0")}
          </div>
          <div className="metric-note mt-1">Blocked from active synthesis</div>
        </div>
      </div>

      {/* Search and Filters */}
      <section className="panel mb-5" aria-labelledby="source-registry-heading">
        <div className="p-4 border-b border-slate-100 flex flex-wrap items-center justify-between gap-3">
          <div className="relative w-full max-w-md">
            <Search size={15} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-muted" />
            <input
              type="text"
              className="input pl-10 pr-8 text-xs"
              placeholder="Search by guideline title, source ID, publisher, or licence..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              aria-label="Search evidence library"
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

          <div className="flex flex-wrap items-center gap-2 text-xs">
            <div className="flex items-center gap-1.5 text-muted mr-1">
              <Filter size={13} />
              <span className="font-semibold">Filter:</span>
            </div>
            <select
              className="input !w-auto !py-1.5 !px-3 text-xs"
              value={jurisdictionFilter}
              onChange={(e) => setJurisdictionFilter(e.target.value)}
              aria-label="Filter by jurisdiction"
            >
              <option value="all">All Jurisdictions</option>
              <option value="ZZ">ZZ (Synthetic Evaluation)</option>
              <option value="PK">PK (Pakistan Jurisdiction)</option>
            </select>

            <select
              className="input !w-auto !py-1.5 !px-3 text-xs"
              value={stateFilter}
              onChange={(e) => setStateFilter(e.target.value)}
              aria-label="Filter by review state"
            >
              <option value="all">All States</option>
              <option value="approved">Approved</option>
              <option value="draft">Draft / In-Review</option>
              <option value="expired">Expired</option>
              <option value="withdrawn">Withdrawn</option>
            </select>
          </div>
        </div>

        {/* Source Table */}
        <div className="table-wrap">
          <table className="data-table" aria-label="Evidence sources register">
            <thead>
              <tr>
                <th>Source Title & ID</th>
                <th>Version</th>
                <th>Publisher & Jurisdiction</th>
                <th>Licence & Rights</th>
                <th>Effective Window</th>
                <th>Review State</th>
                <th><span className="sr-only">Actions</span></th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-xs text-muted">
                    Loading evidence sources registry...
                  </td>
                </tr>
              ) : filteredSources.length > 0 ? (
                filteredSources.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <div className="font-extrabold text-ink">{item.title}</div>
                      <div className="flex items-center gap-1.5 font-mono text-[10px] text-muted">
                        <span>{item.source_id}</span>
                        {item.document_sha256 ? (
                          <>
                            <span>·</span>
                            <span>SHA {item.document_sha256.slice(0, 8)}…</span>
                          </>
                        ) : null}
                      </div>
                    </td>
                    <td>
                      <span className="font-mono text-xs font-bold text-accent">v{item.version}</span>
                    </td>
                    <td>
                      <div className="text-xs text-ink">{item.publisher}</div>
                      <div className="text-[10px] text-muted">Jurisdiction: {item.jurisdiction} · Lang: {item.language}</div>
                    </td>
                    <td>
                      <div className="text-xs text-ink">{item.licence}</div>
                      <div className="mt-0.5">
                        <StatusPill tone={item.rights_state === "cleared" ? "success" : "warning"}>
                          {item.rights_state}
                        </StatusPill>
                      </div>
                    </td>
                    <td>
                      <div className="text-[11px] text-ink">
                        {item.effective_from ? `${item.effective_from} to ${item.effective_to ?? "Present"}` : "Not effective yet"}
                      </div>
                      <div className="text-[10px] text-muted">Review due: {item.review_due_date}</div>
                    </td>
                    <td>
                      <StatusPill
                        tone={
                          item.review_state === "approved"
                            ? "success"
                            : item.review_state === "expired"
                            ? "danger"
                            : "warning"
                        }
                      >
                        {item.review_state}
                      </StatusPill>
                    </td>
                    <td>
                      <button
                        type="button"
                        onClick={() => setSelectedSource(item)}
                        className="button button-secondary !py-1 !px-2.5 text-xs"
                      >
                        Inspect <ChevronRight size={12} className="inline" />
                      </button>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-xs text-muted">
                    No evidence sources match the current query and filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      {/* Provenance & Rights Control Principles */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <div className="panel p-4">
          <div className="flex items-center gap-2 text-xs font-bold text-ink">
            <ShieldCheck size={16} className="text-teal" /> Immutable Source Integrity
          </div>
          <p className="mt-2 text-[11px] leading-relaxed text-muted">
            Every ingested guideline is chunked and stored with SHA-256 document and chunk hashes. When a model generates a clinical claim, the output verifier checks that cited text matches the registered snippet verbatim.
          </p>
        </div>
        <div className="panel p-4">
          <div className="flex items-center gap-2 text-xs font-bold text-ink">
            <Info size={16} className="text-accent" /> Freshness & Expiry Gating
          </div>
          <p className="mt-2 text-[11px] leading-relaxed text-muted">
            Expired or superseded guideline versions (such as SYNTH-SRC-009) are automatically blocked from active decision drafts. Unapproved or withdrawn sources require explicit clinical safety reviewer reactivation.
          </p>
        </div>
      </div>

      {/* Inspect Source Modal */}
      {selectedSource ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4 backdrop-blur-xs">
          <div className="w-full max-w-2xl rounded-2xl border border-boundary bg-white p-6 shadow-2xl">
            <div className="flex items-start justify-between gap-3 border-b border-slate-100 pb-3">
              <div>
                <StatusPill tone={selectedSource.review_state === "approved" ? "success" : "warning"}>
                  {selectedSource.review_state.toUpperCase()}
                </StatusPill>
                <h3 className="mt-2 text-base font-extrabold text-ink">{selectedSource.title}</h3>
                <p className="text-xs text-muted">
                  Source ID: <code className="font-mono text-ink font-bold">{selectedSource.source_id}</code> · Version {selectedSource.version}
                </p>
              </div>
              <button
                type="button"
                className="rounded-lg p-1.5 text-muted hover:bg-slate-100"
                onClick={() => setSelectedSource(null)}
              >
                <X size={18} />
              </button>
            </div>

            <div className="my-4 space-y-3 text-xs">
              <div className="grid grid-cols-2 gap-3">
                <div className="rounded-lg bg-slate-50 p-3">
                  <span className="data-label">Publisher</span>
                  <div className="mt-1 font-bold text-ink">{selectedSource.publisher}</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3">
                  <span className="data-label">Licensing & Rights</span>
                  <div className="mt-1 font-bold text-ink">{selectedSource.licence}</div>
                  <div className="text-[10px] text-muted">State: {selectedSource.rights_state}</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3">
                  <span className="data-label">Effective Dates</span>
                  <div className="mt-1 font-bold text-ink">
                    {selectedSource.effective_from ?? "N/A"} to {selectedSource.effective_to ?? "Active"}
                  </div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3">
                  <span className="data-label">Review Due Date</span>
                  <div className="mt-1 font-bold text-ink">{selectedSource.review_due_date}</div>
                  <div className="text-[10px] text-muted">Freshness: {selectedSource.freshness_state}</div>
                </div>
              </div>

              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 font-mono text-[10px] text-muted space-y-1">
                <div>Document SHA-256: {selectedSource.document_sha256 ?? "Pending ingestion"}</div>
                <div>Manifest SHA-256: {selectedSource.manifest_sha256}</div>
              </div>
            </div>

            <div className="flex justify-end pt-3 border-t border-slate-100">
              <button
                type="button"
                className="button button-secondary"
                onClick={() => setSelectedSource(null)}
              >
                Close details
              </button>
            </div>
          </div>
        </div>
      ) : null}

      {/* Version Diff Modal */}
      {showVersionDiff ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4 backdrop-blur-xs">
          <div className="w-full max-w-3xl rounded-2xl border border-boundary bg-white p-6 shadow-2xl">
            <div className="flex items-start justify-between gap-3 border-b border-slate-100 pb-3">
              <div>
                <StatusPill tone="info">Guideline Version Diff</StatusPill>
                <h3 className="mt-2 text-base font-extrabold text-ink">
                  SYNTH-SRC-014: Version 1.0 vs Version 1.1 Comparison
                </h3>
                <p className="text-xs text-muted">
                  Audited difference between active approved version (v1.0) and revised draft under review (v1.1)
                </p>
              </div>
              <button
                type="button"
                className="rounded-lg p-1.5 text-muted hover:bg-slate-100"
                onClick={() => setShowVersionDiff(false)}
              >
                <X size={18} />
              </button>
            </div>

            <div className="my-4 space-y-3 text-xs leading-relaxed">
              <div className="grid grid-cols-2 gap-4">
                <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-3.5">
                  <div className="flex items-center justify-between font-bold text-emerald-900 border-b border-emerald-200 pb-1.5 mb-2">
                    <span>Version 1.0 (Active Approved)</span>
                    <StatusPill tone="success">Current</StatusPill>
                  </div>
                  <div className="text-[11px] text-slate-700 space-y-1.5">
                    <div>• Section 2.1: Blood pressure threshold definition (Stage 2 &ge; 140/90 mmHg).</div>
                    <div>• Section 3.1: Monotherapy initiation with calcium channel blocker or ACE inhibitor.</div>
                    <div>• Review schedule: 2 to 4 weeks follow-up.</div>
                  </div>
                </div>

                <div className="rounded-xl border border-blue-200 bg-blue-50/50 p-3.5">
                  <div className="flex items-center justify-between font-bold text-blue-900 border-b border-blue-200 pb-1.5 mb-2">
                    <span>Version 1.1 (Revised Draft)</span>
                    <StatusPill tone="warning">In Review</StatusPill>
                  </div>
                  <div className="text-[11px] text-slate-700 space-y-1.5">
                    <div>• Section 2.1: Retains stage 2 threshold criteria without modification.</div>
                    <div>• Section 3.2: <strong>Added mandatory monotherapy adherence and tolerability check</strong> prior to dose escalation.</div>
                    <div>• Section 4.1: <strong>Added renal lab prerequisite</strong> (baseline creatinine/eGFR gating).</div>
                  </div>
                </div>
              </div>

              <div className="rounded-lg bg-slate-50 p-3 text-[11px] text-muted">
                <strong>Governance Rule:</strong> Version 1.1 cannot be utilized by the decision support engine until reviewed and approved by an authorized clinical safety reviewer.
              </div>
            </div>

            <div className="flex justify-end pt-3 border-t border-slate-100">
              <button
                type="button"
                className="button button-secondary"
                onClick={() => setShowVersionDiff(false)}
              >
                Close comparison
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </>
  );
}
