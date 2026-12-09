"use client";

import { useMemo, useState, type KeyboardEvent } from "react";
import { FileCheck2, Fingerprint, GitBranch, Network, Pause, Play, RadioTower } from "lucide-react";
import type { SyntheticDraftResponse, VerifiedFact, EvidenceCitation } from "@/lib/api-client";

type Props = { draft: SyntheticDraftResponse | null };
type Selection = { type: "fact" | "claim" | "evidence"; key: string } | null;

const FACT_COLOR = "#78a1ff";
const CLAIM_COLOR = "#7c8cff";
const EVIDENCE_COLOR = "#e99bc1";

function uniqueFacts(draft: SyntheticDraftResponse): VerifiedFact[] {
  const all = draft.claims.flatMap((claim) => claim.fact_support);
  return Array.from(new Map(all.map((fact) => [fact.fact_id, fact])).values()).slice(0, 5);
}
function uniqueCitations(draft: SyntheticDraftResponse): EvidenceCitation[] {
  const supported = draft.claims.flatMap((claim) => claim.evidence_support.map((item) => item.citation));
  const all = supported.length ? supported : draft.evidence.map((item) => item.citation);
  return Array.from(new Map(all.map((citation) => [
    citation.source_id + ":" + citation.page_number + ":" + citation.chunk_index, citation
  ])).values()).slice(0, 5);
}
// Smooth S-curve from a fact/claim port to the next lane.
function connectionPath(x1: number, y1: number, x2: number, y2: number): string {
  const middle = (x1 + x2) / 2;
  return ["M", x1, y1, "C", middle, y1, middle, y2, x2, y2].join(" ");
}
const safeId = (s: string) => s.replace(/[^a-zA-Z0-9_-]/g, "_");
const citationKey = (c: EvidenceCitation) => c.source_id + ":" + c.page_number + ":" + c.chunk_index;

export function ProvenanceMap({ draft }: Props) {
  const [hoverClaims, setHoverClaims] = useState<Set<number> | null>(null);
  const [selected, setSelected] = useState<Selection>(null);
  const [flowPaused, setFlowPaused] = useState(false);

  const claims = draft?.claims.slice(0, 5) ?? [];
  const facts = draft ? uniqueFacts(draft) : [];
  const citations = draft ? uniqueCitations(draft) : [];
  const factIndex = new Map(facts.map((fact, index) => [fact.fact_id, index]));
  const citationIndex = new Map(citations.map((citation, index) => [citationKey(citation), index]));
  const nodeY = (index: number, count: number) => 45 + ((index + 0.5) * 250) / Math.max(count, 1);

  const factClaims = useMemo(() => {
    const m = new Map<string, Set<number>>();
    claims.forEach((claim, ci) => claim.fact_support.forEach((f) => {
      if (!m.has(f.fact_id)) m.set(f.fact_id, new Set());
      m.get(f.fact_id)!.add(ci);
    }));
    return m;
  }, [claims]);
  const citationClaims = useMemo(() => {
    const m = new Map<string, Set<number>>();
    claims.forEach((claim, ci) => claim.evidence_support.forEach((s) => {
      const k = citationKey(s.citation);
      if (!m.has(k)) m.set(k, new Set());
      m.get(k)!.add(ci);
    }));
    return m;
  }, [claims]);

  // Claims in focus: hover wins, otherwise the current selection.
  const selectionClaims: Set<number> | null = useMemo(() => {
    if (!selected) return null;
    if (selected.type === "claim") return new Set([Number(selected.key)]);
    if (selected.type === "fact") return factClaims.get(selected.key) ?? new Set();
    return citationClaims.get(selected.key) ?? new Set();
  }, [selected, factClaims, citationClaims]);
  const focus = hoverClaims ?? selectionClaims;

  const inFocus = (set: Set<number> | undefined) => focus === null || (!!set && [...set].some((c) => focus.has(c)));
  const claimInFocus = (ci: number) => focus === null || focus.has(ci);

  const toggle = (sel: Selection) => {
    setSelected((cur) => (cur && sel && cur.type === sel.type && cur.key === sel.key ? null : sel));
  };
  const onKey = (e: KeyboardEvent, action: () => void) => {
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); action(); }
  };

  const factConnectors = claims.flatMap((claim, claimIdx) => claim.fact_support.flatMap((fact) => {
    const fromIndex = factIndex.get(fact.fact_id);
    if (fromIndex === undefined) return [];
    const id = safeId(`fact-${fact.fact_id}-${claimIdx}`);
    return [{ id, d: connectionPath(150, nodeY(fromIndex, facts.length), 450, nodeY(claimIdx, claims.length)), claimIdx, key: id }];
  }));
  const evidenceConnectors = claims.flatMap((claim, claimIdx) => claim.evidence_support.flatMap((support) => {
    const k = citationKey(support.citation);
    if (!citationIndex.has(k)) return [];
    const id = safeId(`evidence-${support.citation_id}-${claimIdx}`);
    return [{ id, d: connectionPath(450, nodeY(claimIdx, claims.length), 750, nodeY(citationIndex.get(k) ?? 0, citations.length)), claimIdx, key: id }];
  }));

  const selectedFact = selected?.type === "fact" ? facts.find((f) => f.fact_id === selected.key) : undefined;
  const selectedClaimIndex = selected?.type === "claim" ? Number(selected.key) : -1;
  const selectedClaim = selectedClaimIndex >= 0 ? claims[selectedClaimIndex] : undefined;
  const selectedCitation = selected?.type === "evidence" ? citations.find((c) => citationKey(c) === selected.key) : undefined;

  return (
    <section className="provenance-wrap" aria-labelledby="provenance-heading">
      <div className="provenance-topline">
        <div>
          <h2 id="provenance-heading" className="provenance-title">Evidence lineage</h2>
          <p className="provenance-caption">Traceable relationships in the current synthetic draft payload</p>
        </div>
        <div className="provenance-tools">
          {draft && claims.length > 0 ? (
            <button type="button" className="provenance-flow-toggle" aria-pressed={flowPaused} onClick={() => setFlowPaused((v) => !v)}>
              {flowPaused ? <Play size={11} /> : <Pause size={11} />} {flowPaused ? "Play flow" : "Pause flow"}
            </button>
          ) : null}
          <span className="provenance-state"><Network size={11} className="inline mr-1" /> {draft?.status ?? "Awaiting draft"}</span>
        </div>
      </div>

      {!draft ? (
        <div className="provenance-empty">Lineage becomes available when the encounter draft response is loaded. No provenance relationships are fabricated.</div>
      ) : claims.length === 0 ? (
        <div className="provenance-empty">The current response contains no supported draft claims. Verification state: {draft.verification.status}. No evidence connections are being inferred.</div>
      ) : (
        <>
          <div
            className={`provenance-stage${flowPaused ? " is-paused" : ""}`}
            role="group"
            tabIndex={0}
            onMouseLeave={() => setHoverClaims(null)}
            onBlur={() => setHoverClaims(null)}
            aria-label="Scrollable evidence lineage diagram connecting recorded facts, draft claims and evidence citations"
          >
            <svg className="provenance-lines" viewBox="0 0 900 320" preserveAspectRatio="none" aria-hidden="true">
              <defs>
                <linearGradient id="wire-grad" gradientUnits="userSpaceOnUse" x1="150" y1="0" x2="750" y2="0">
                  <stop offset="0" stopColor="#3B6BFF" />
                  <stop offset="0.5" stopColor="#8B5CF6" />
                  <stop offset="1" stopColor="#FF5F95" />
                </linearGradient>
                <filter id="wire-glow" x="-30%" y="-30%" width="160%" height="160%">
                  <feGaussianBlur stdDeviation="3.2" result="blur" />
                  <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
                </filter>
              </defs>
              {[...factConnectors, ...evidenceConnectors].map((c, i) => {
                const on = claimInFocus(c.claimIdx);
                return (
                  <g key={c.key} className={on ? "wire is-on" : "wire is-off"} style={{ animationDelay: `${0.15 + i * 0.07}s` }}>
                    <path className="wire-sheath" d={c.d} fill="none" stroke="#0b1530" strokeWidth="7" strokeLinecap="round" />
                    <path className="wire-core" d={c.d} fill="none" stroke="url(#wire-grad)" strokeWidth="3" strokeLinecap="round" filter="url(#wire-glow)" pathLength={1} />
                    <path className="wire-flow" d={c.d} fill="none" stroke="#f4f8ff" strokeWidth="1.6" strokeLinecap="round" pathLength={1}
                      style={{ animationDuration: `${1.6 + (i % 3) * 0.35}s` }} />
                  </g>
                );
              })}
            </svg>

            <div className="provenance-lanes">
              <div className="provenance-lane">
                <div className="provenance-lane-heading"><RadioTower size={13} /> Recorded facts</div>
                <div className="provenance-nodes">
                  {facts.length ? facts.map((fact, i) => {
                    const sel = selected?.type === "fact" && selected.key === fact.fact_id;
                    return (
                      <div
                        key={fact.fact_id}
                        role="button"
                        tabIndex={0}
                        aria-pressed={sel}
                        aria-label={`Inspect fact ${fact.label}`}
                        className={`provenance-node provenance-node-fact ${inFocus(factClaims.get(fact.fact_id)) ? "is-on" : "is-off"}${sel ? " is-selected" : ""}`}
                        style={{ animationDelay: `${0.05 + i * 0.08}s` }}
                        onMouseEnter={() => setHoverClaims(factClaims.get(fact.fact_id) ?? new Set())}
                        onClick={() => toggle({ type: "fact", key: fact.fact_id })}
                        onKeyDown={(e) => onKey(e, () => toggle({ type: "fact", key: fact.fact_id }))}
                      >
                        <div className="provenance-node-id">{fact.fact_id}</div>
                        <div className="provenance-node-title">{fact.label}: {fact.value} {fact.unit ?? ""}</div>
                        <div className="provenance-node-detail">{fact.source_reference} · {fact.quality_state}</div>
                      </div>
                    );
                  }) : <div className="provenance-node provenance-node-fact"><div className="provenance-node-title">No fact support in response</div></div>}
                </div>
              </div>

              <div className="provenance-lane">
                <div className="provenance-lane-heading"><GitBranch size={13} /> Draft claims</div>
                <div className="provenance-nodes">
                  {claims.map((claim, index) => {
                    const sel = selected?.type === "claim" && Number(selected.key) === index;
                    return (
                      <div
                        key={index}
                        role="button"
                        tabIndex={0}
                        aria-pressed={sel}
                        aria-label={`Inspect claim ${index + 1}`}
                        className={`provenance-node provenance-node-claim ${claimInFocus(index) ? "is-on" : "is-off"}${sel ? " is-selected" : ""}`}
                        style={{ animationDelay: `${0.25 + index * 0.1}s` }}
                        onMouseEnter={() => setHoverClaims(new Set([index]))}
                        onClick={() => toggle({ type: "claim", key: String(index) })}
                        onKeyDown={(e) => onKey(e, () => toggle({ type: "claim", key: String(index) }))}
                      >
                        <div className="provenance-node-id">CLAIM {String(index + 1).padStart(2, "0")} · {claim.fact_support.length} facts · {claim.evidence_support.length} citations</div>
                        <div className="provenance-node-title">{claim.text}</div>
                      </div>
                    );
                  })}
                </div>
              </div>

              <div className="provenance-lane">
                <div className="provenance-lane-heading"><FileCheck2 size={13} /> Evidence sources</div>
                <div className="provenance-nodes">
                  {citations.length ? citations.map((citation, i) => {
                    const k = citationKey(citation);
                    const sel = selected?.type === "evidence" && selected.key === k;
                    return (
                      <div
                        key={k}
                        role="button"
                        tabIndex={0}
                        aria-pressed={sel}
                        aria-label={`Inspect source ${citation.source_id} page ${citation.page_number}`}
                        className={`provenance-node provenance-node-evidence ${inFocus(citationClaims.get(k)) ? "is-on" : "is-off"}${sel ? " is-selected" : ""}`}
                        style={{ animationDelay: `${0.45 + i * 0.08}s` }}
                        onMouseEnter={() => setHoverClaims(citationClaims.get(k) ?? new Set())}
                        onClick={() => toggle({ type: "evidence", key: k })}
                        onKeyDown={(e) => onKey(e, () => toggle({ type: "evidence", key: k }))}
                      >
                        <div className="provenance-node-id"><Fingerprint size={9} className="inline" /> {citation.source_id} · p.{citation.page_number}</div>
                        <div className="provenance-node-title">{citation.title}</div>
                        <div className="provenance-node-detail">v{citation.version} · {citation.section_title}</div>
                      </div>
                    );
                  }) : <div className="provenance-node provenance-node-evidence"><div className="provenance-node-title">No evidence citations in response</div></div>}
                </div>
              </div>
            </div>
          </div>

          {/* Detail panel: shows what the selected card contains */}
          <div className="provenance-detail" aria-live="polite">
            {!selected ? (
              <p className="provenance-detail-hint">Select a fact, claim or source above to inspect it. Selecting again clears the selection.</p>
            ) : selectedFact ? (
              <dl className="provenance-detail-grid">
                <div><dt>Fact ID</dt><dd>{selectedFact.fact_id}</dd></div>
                <div><dt>Observed</dt><dd>{selectedFact.observed_on ?? "Not recorded"}</dd></div>
                <div><dt>Quality state</dt><dd>{selectedFact.quality_state}</dd></div>
                <div><dt>Source reference</dt><dd>{selectedFact.source_reference}</dd></div>
                <div><dt>Supports claims</dt><dd>{[...(factClaims.get(selectedFact.fact_id) ?? [])].map((c) => `CLAIM ${String(c + 1).padStart(2, "0")}`).join(", ") || "None"}</dd></div>
              </dl>
            ) : selectedClaim ? (
              <div className="provenance-detail-claim">
                <div className="provenance-detail-kicker">CLAIM {String(selectedClaimIndex + 1).padStart(2, "0")} · draft, not clinical validation</div>
                <p>{selectedClaim.text}</p>
                <dl className="provenance-detail-grid">
                  <div><dt>Facts used</dt><dd>{selectedClaim.fact_support.map((f) => f.label).join(", ") || "None"}</dd></div>
                  <div><dt>Citations</dt><dd>{selectedClaim.evidence_support.map((s) => `${s.citation.source_id} p.${s.citation.page_number}`).join(", ") || "None"}</dd></div>
                </dl>
              </div>
            ) : selectedCitation ? (
              <dl className="provenance-detail-grid">
                <div><dt>Source</dt><dd>{selectedCitation.title}</dd></div>
                <div><dt>Source ID · version</dt><dd>{selectedCitation.source_id} · v{selectedCitation.version}</dd></div>
                <div><dt>Location</dt><dd>p.{selectedCitation.page_number} · {selectedCitation.section_title} ({selectedCitation.section_locator})</dd></div>
                <div><dt>Jurisdiction</dt><dd>{selectedCitation.jurisdiction}</dd></div>
                <div><dt>Chunk hash</dt><dd className="provenance-hash">{selectedCitation.chunk_sha256.slice(0, 16)}…</dd></div>
              </dl>
            ) : null}
          </div>

          <div className="provenance-legend" aria-hidden="true">
            <span><i style={{ background: FACT_COLOR }} /> Fact support</span>
            <span><i style={{ background: CLAIM_COLOR }} /> Draft claim</span>
            <span><i style={{ background: EVIDENCE_COLOR }} /> Evidence citation</span>
          </div>
          <div className="provenance-footnote">
            Lineage reflects the current synthetic draft data; output verification is not clinical validation.
            Rule evaluation status: <strong>{draft.rule_results_status}</strong> · Verification status: <strong>{draft.verification.status}</strong>.
          </div>
        </>
      )}
    </section>
  );
}
