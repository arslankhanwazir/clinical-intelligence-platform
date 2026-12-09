"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import {
  BookOpen, ChevronRight, FileCheck2, Filter, Fingerprint, GitCompare,
  Info, Search, ShieldCheck, X
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { TiltCard } from "@/components/tilt-card";
import { DataSourceKind, EvidenceSourceItem, fetchEvidenceSources } from "@/lib/api-client";
import { useSessionAuth } from "@/lib/session-context";

const stateTone = (s: string) => (s === "approved" ? "success" : s === "expired" ? "danger" : "warning");

export function EvidenceLibrary() {
  const { auth } = useSessionAuth();
  const reduceMotion = useReducedMotion();
  const [sources, setSources] = useState<EvidenceSourceItem[]>([]);
  const [sourceKind, setSourceKind] = useState<DataSourceKind>("synthetic");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [jurisdictionFilter, setJurisdictionFilter] = useState("all");
  const [stateFilter, setStateFilter] = useState("all");
  const [selectedSource, setSelectedSource] = useState<EvidenceSourceItem | null>(null);
  const [showVersionDiff, setShowVersionDiff] = useState(false);

  const loadSources = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await fetchEvidenceSources(auth ?? undefined);
      setSources(result.data);
      setSourceKind(result.source);
      setSelectedSource(null);
    } catch (err) {
      setSources([]);
      setSelectedSource(null);
      setSourceKind("live");
      setError(err instanceof Error ? err.message : "Failed to load evidence sources");
    } finally {
      setLoading(false);
    }
  }, [auth]);

  useEffect(() => {
    void loadSources();
  }, [loadSources]);

  const filteredSources = useMemo(() => {
    return sources.filter((s) => {
      const q = searchQuery.trim().toLowerCase();
      const matchesQuery =
        !q ||
        s.title.toLowerCase().includes(q) ||
        s.source_id.toLowerCase().includes(q) ||
        s.publisher.toLowerCase().includes(q) ||
        s.licence.toLowerCase().includes(q);
      const matchesJurisdiction = jurisdictionFilter === "all" || s.jurisdiction === jurisdictionFilter;
      const matchesState = stateFilter === "all" || s.review_state === stateFilter;
      return matchesQuery && matchesJurisdiction && matchesState;
    });
  }, [sources, searchQuery, jurisdictionFilter, stateFilter]);

  const approvedCount = sources.filter((s) => s.review_state === "approved").length;
  const expiredCount = sources.filter((s) => s.freshness_state === "expired" || s.review_state === "expired").length;
  const inReviewCount = sources.filter((s) => s.review_state === "draft" || s.review_state === "in_review").length;

  const metrics = [
    { label: "Total Demonstration Fixtures", value: sources.length, note: "Immutable manifest checksums", tone: "text-ink" },
    { label: "Demonstration Records", value: sources.length, note: "Evaluation & UI testing only", tone: "text-ink" },
    { label: "Candidate Draft Fixtures", value: sources.length, note: "Non-approved synthetic sources", tone: "text-accent" },
    { label: "Clinically Approved Sources", value: approvedCount, note: "Zero clinical guidelines approved", tone: "text-caution" }
  ];

  return (
    <>
      <PageHeading
        eyebrow="M7 · clinical evidence registry & search"
        title="Evidence Library"
        description="Immutable registry of demonstration guideline documents, exact page/section citations, document hashes, and rights states."
        action={
          <button className="button button-secondary" onClick={() => setShowVersionDiff(true)}>
            <GitCompare size={14} /> Compare versions (v1.0 vs v1.1)
          </button>
        }
      />

      <div className="el2-disclaimer glass-panel">
        <div className="el2-disclaimer-text">
          <Info size={16} className="el2-accent-ico shrink-0" />
          <span>
            {sourceKind === "live" ? (
              <><strong>Live API Evidence Registry:</strong> Displaying records returned by the configured API session. Review states and publication boundaries still apply.</>
            ) : (
              <><strong>Demonstration Sources Only:</strong> Every record indexed below is a synthetic demonstration fixture for testing search, citation resolution, and page/section locator UI. None are genuine clinician-approved medical guidelines. Document and manifest SHA-256 hashes verify technical file integrity only; they do not prove clinical authenticity or source approval.</>
            )}
          </span>
        </div>
        <StatusPill tone={sourceKind === "live" ? "success" : "neutral"}>
          {sourceKind === "live" ? "Live API" : "Synthetic fixture"}
        </StatusPill>
      </div>

      <section className="el2-metrics" aria-label="Registry summary">
        {metrics.map((m, i) => (
          <TiltCard key={m.label} className="el2-metric glass-panel" index={i} max={5}>
            <div className="el2-metric-body">
              <span className="data-label">{m.label}</span>
              <span className={`el2-metric-value ${m.tone}`}>{m.value.toString().padStart(2, "0")}</span>
              <span className="el2-metric-note">{m.note}</span>
            </div>
          </TiltCard>
        ))}
      </section>

      <section className="el2-toolbar glass-panel" aria-labelledby="source-registry-heading">
        <h2 id="source-registry-heading" className="sr-only">Source registry</h2>
        <div className="el2-search">
          <Search size={15} className="el2-search-ico" aria-hidden="true" />
          <input
            type="text"
            className="el2-input"
            placeholder="Search by guideline title, source ID, publisher, or licence..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            aria-label="Search evidence library"
          />
          {searchQuery ? (
            <button type="button" onClick={() => setSearchQuery("")} className="el2-clear" aria-label="Clear search">
              <X size={13} />
            </button>
          ) : null}
        </div>
        <div className="el2-filters">
          <span className="el2-filter-label"><Filter size={13} aria-hidden="true" /> Filter:</span>
          <select className="el2-select" value={jurisdictionFilter} onChange={(e) => setJurisdictionFilter(e.target.value)} aria-label="Filter by jurisdiction">
            <option value="all">All Jurisdictions</option>
            <option value="ZZ">ZZ (Synthetic Evaluation)</option>
            <option value="PK">PK (Pakistan Jurisdiction)</option>
          </select>
          <select className="el2-select" value={stateFilter} onChange={(e) => setStateFilter(e.target.value)} aria-label="Filter by review state">
            <option value="all">All States</option>
            <option value="approved">Approved</option>
            <option value="draft">Draft / In-Review</option>
            <option value="expired">Expired</option>
            <option value="withdrawn">Withdrawn</option>
          </select>
        </div>
      </section>

      {error ? (
        <div role="alert" className="el2-state glass-panel flex items-center justify-between gap-3 border border-rose-300 bg-rose-50/90 text-rose-900">
          <span><strong>Live API request failed:</strong> {error}</span>
          <button type="button" className="button button-secondary !py-1 !text-xs" onClick={() => void loadSources()}>Retry</button>
        </div>
      ) : loading ? (
        <div className="el2-state glass-panel">Loading evidence sources registry...</div>
      ) : filteredSources.length > 0 ? (
        <ul className="el2-grid" aria-label="Evidence sources register">
          {filteredSources.map((item, index) => (
            <li key={item.id} className="el2-grid-item">
              <TiltCard className="el2-source glass-panel" index={index} max={6} onActivate={() => setSelectedSource(item)}>
                <div className="el2-source-top">
                  <span className="el2-source-id"><FileCheck2 size={12} aria-hidden="true" /><span>{item.source_id}</span></span>
                  <span className="el2-version">v{item.version}</span>
                </div>
                <h3 className="el2-source-title">{item.title}</h3>
                <div className="el2-source-meta">
                  <span>{item.publisher}</span>
                  <span>Jurisdiction: {item.jurisdiction} · Lang: {item.language}</span>
                </div>
                <div className="el2-source-row">
                  <StatusPill tone={item.rights_state === "cleared" ? "success" : "warning"}>{item.rights_state}</StatusPill>
                  <StatusPill tone={stateTone(item.review_state)}>{item.review_state}</StatusPill>
                </div>
                <div className="el2-source-window">
                  <span>{item.effective_from ? `${item.effective_from} to ${item.effective_to ?? "Present"}` : "Not effective yet"}</span>
                  <span>Review due: {item.review_due_date}</span>
                </div>
                <div className="el2-source-foot">
                  <span className="el2-sha">{item.document_sha256 ? `SHA ${item.document_sha256.slice(0, 8)}…` : "Pending ingestion"}</span>
                  <button type="button" onClick={() => setSelectedSource(item)} className="el2-inspect">
                    Inspect <ChevronRight size={12} className="inline" />
                  </button>
                </div>
              </TiltCard>
            </li>
          ))}
        </ul>
      ) : (
        <div className="el2-state glass-panel">No evidence sources match the current query and filters.</div>
      )}

      <div className="el2-principles">
        <div className="el2-principle glass-panel">
          <div className="el2-principle-head"><ShieldCheck size={16} className="el2-teal-ico" /> Immutable Source Integrity</div>
          <p>Every ingested guideline is chunked and stored with SHA-256 document and chunk hashes. When a model generates a clinical claim, the output verifier checks that cited text matches the registered snippet verbatim.</p>
        </div>
        <div className="el2-principle glass-panel">
          <div className="el2-principle-head"><Info size={16} className="el2-accent-ico" /> Freshness &amp; Expiry Gating</div>
          <p>Expired or superseded guideline versions (such as SYNTH-SRC-009) are automatically blocked from active decision drafts. Unapproved or withdrawn sources require explicit clinical safety reviewer reactivation.</p>
        </div>
      </div>

      <AnimatePresence>
        {selectedSource ? (
          <motion.div key="inspect" className="el2-overlay" role="presentation" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: reduceMotion ? 0 : 0.25 }}>
            <motion.div
              role="dialog"
              aria-modal="true"
              aria-labelledby="inspect-title"
              className="el2-dialog glass-panel"
              initial={reduceMotion ? false : { y: 36, rotateX: -12, scale: 0.96 }}
              animate={{ y: 0, rotateX: 0, scale: 1 }}
              exit={reduceMotion ? {} : { y: 24, rotateX: -8, scale: 0.97 }}
              transition={{ type: "spring", stiffness: 240, damping: 26 }}
            >
              <div className="el2-dialog-head">
                <div>
                  <StatusPill tone={stateTone(selectedSource.review_state)}>{selectedSource.review_state.toUpperCase()}</StatusPill>
                  <h3 id="inspect-title" className="el2-dialog-title">{selectedSource.title}</h3>
                  <p className="el2-dialog-sub">Source ID: <code>{selectedSource.source_id}</code> · Version {selectedSource.version}</p>
                </div>
                <button type="button" className="el2-clear" onClick={() => setSelectedSource(null)}>
                  <X size={18} />
                </button>
              </div>
              <div className="el2-dialog-grid">
                <div className="el2-cell"><span className="data-label">Publisher</span><div>{selectedSource.publisher}</div></div>
                <div className="el2-cell"><span className="data-label">Licensing &amp; Rights</span><div>{selectedSource.licence}</div><small>State: {selectedSource.rights_state}</small></div>
                <div className="el2-cell"><span className="data-label">Effective Dates</span><div>{selectedSource.effective_from ?? "N/A"} to {selectedSource.effective_to ?? "Active"}</div></div>
                <div className="el2-cell"><span className="data-label">Review Due Date</span><div>{selectedSource.review_due_date}</div><small>Freshness: {selectedSource.freshness_state}</small></div>
              </div>
              <div className="el2-hashes">
                <div><Fingerprint size={11} aria-hidden="true" /> Document SHA-256: {selectedSource.document_sha256 ?? "Pending ingestion"}</div>
                <div><Fingerprint size={11} aria-hidden="true" /> Manifest SHA-256: {selectedSource.manifest_sha256}</div>
              </div>
              <div className="el2-dialog-foot">
                <button type="button" className="button button-secondary" onClick={() => setSelectedSource(null)}>Close details</button>
              </div>
            </motion.div>
          </motion.div>
        ) : null}
      </AnimatePresence>

      <AnimatePresence>
        {showVersionDiff ? (
          <motion.div key="diff" className="el2-overlay" role="presentation" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: reduceMotion ? 0 : 0.25 }}>
            <motion.div
              role="dialog"
              aria-modal="true"
              aria-labelledby="diff-title"
              className="el2-dialog el2-dialog-wide glass-panel"
              initial={reduceMotion ? false : { y: 36, rotateX: -12, scale: 0.96 }}
              animate={{ y: 0, rotateX: 0, scale: 1 }}
              exit={reduceMotion ? {} : { y: 24, rotateX: -8, scale: 0.97 }}
              transition={{ type: "spring", stiffness: 240, damping: 26 }}
            >
              <div className="el2-dialog-head">
                <div>
                  <StatusPill tone="neutral">Illustrative Version Diff (Demonstration)</StatusPill>
                  <h3 id="diff-title" className="el2-dialog-title">SYNTH-SRC-014: Version 1.0 vs Version 1.1 Comparison</h3>
                  <p className="el2-dialog-sub">Audited difference between baseline demonstration fixture (v1.0) and revised draft demonstration fixture (v1.1)</p>
                </div>
                <button type="button" className="el2-clear" onClick={() => setShowVersionDiff(false)}>
                  <X size={18} />
                </button>
              </div>
              <div className="el2-diff">
                <motion.div className="el2-diff-side el2-diff-old" initial={reduceMotion ? false : { x: -14 }} animate={{ x: 0 }} transition={{ type: "spring", stiffness: 200, damping: 24, delay: 0.08 }}>
                  <div className="el2-diff-head"><span>Demonstration Fixture v1.0</span><StatusPill tone="neutral">Baseline Demo</StatusPill></div>
                  <ul>
                    <li>Chunking Schema: 500-token fixed window with 50-token overlap for test indexing.</li>
                    <li>Locator Metadata: Page number and section locator coordinates indexed.</li>
                    <li>Status: Synthetic demonstration fixture without clinical approval.</li>
                  </ul>
                </motion.div>
                <motion.div className="el2-diff-side el2-diff-new" initial={reduceMotion ? false : { x: 14 }} animate={{ x: 0 }} transition={{ type: "spring", stiffness: 200, damping: 24, delay: 0.16 }}>
                  <div className="el2-diff-head"><span>Demonstration Fixture v1.1</span><StatusPill tone="warning">Revised Demo</StatusPill></div>
                  <ul>
                    <li>Metadata Schema: <strong>Added synthetic jurisdiction tag (ZZ)</strong> for isolation testing.</li>
                    <li>Ingestion Checksum: <strong>Updated SHA-256 document manifest</strong> for parser verification.</li>
                    <li>Status: Draft demonstration fixture; not approved for patient care.</li>
                  </ul>
                </motion.div>
              </div>
              <div className="el2-note-amber">
                <strong>Illustrative Demonstration Fixture:</strong> This comparison demonstrates version-diff auditing UI capabilities. It is not a genuine publisher revision history, conveys no clinical advice, and does not constitute clinical source approval.
              </div>
              <div className="el2-dialog-foot">
                <button type="button" className="button button-secondary" onClick={() => setShowVersionDiff(false)}>Close comparison</button>
              </div>
            </motion.div>
          </motion.div>
        ) : null}
      </AnimatePresence>

      {!loading && sources.length > 0 && expiredCount > 0 ? (
        <div className="el2-footnote"><BookOpen size={12} aria-hidden="true" /> {expiredCount} expired fixture{expiredCount === 1 ? "" : "s"} shown for freshness testing only.</div>
      ) : null}
    </>
  );
}
