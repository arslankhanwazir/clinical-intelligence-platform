"use client";

import { useMemo, useState } from "react";
import { FileCheck2, Fingerprint, GitBranch, Network, RadioTower } from "lucide-react";
import type { SyntheticDraftResponse, VerifiedFact, EvidenceCitation } from "@/lib/api-client";

type Props = { draft: SyntheticDraftResponse | null };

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
function connectionPath(x1: number, y1: number, x2: number, y2: number): string {
  const middle = (x1 + x2) / 2;
  return ["M", x1, y1, "C", middle, y1, middle, y2, x2, y2].join(" ");
}
const safeId = (s: string) => s.replace(/[^a-zA-Z0-9_-]/g, "_");

export function ProvenanceMap({ draft }: Props) {
  // null = nothing hovered (everything shown normally). Otherwise the set of claim indices in focus.
  const [activeClaims, setActiveClaims] = useState<Set<number> | null>(null);

  const claims = draft?.claims.slice(0, 5) ?? [];
  const facts = draft ? uniqueFacts(draft) : [];
  const citations = draft ? uniqueCitations(draft) : [];
  const factIndex = new Map(facts.map((fact, index) => [fact.fact_id, index]));
  const citationKey = (c: EvidenceCitation) => c.source_id + ":" + c.page_number + ":" + c.chunk_index;
  const citationIndex = new Map(citations.map((citation, index) => [citationKey(citation), index]));
  const nodeY = (index: number, count: number) => 45 + ((index + 0.5) * 250) / Math.max(count, 1);

  // Which claims each fact / citation supports (used for hover highlighting).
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

  const isOn = (set: Set<number> | undefined) => activeClaims === null || (!!set && [...set].some((c) => activeClaims.has(c)));
  const claimOn = (ci: number) => activeClaims === null || activeClaims.has(ci);

  const focus = (set: Set<number>) => setActiveClaims(set);
  const clear = () => setActiveClaims(null);

  const factConnectors = claims.flatMap((claim, claimIdx) => claim.fact_support.flatMap((fact) => {
    const fromIndex = factIndex.get(fact.fact_id);
    if (fromIndex === undefined) return [];
    const d = connectionPath(276, nodeY(fromIndex, facts.length), 322, nodeY(claimIdx, claims.length));
    const id = safeId(`fact-${fact.fact_id}-${claimIdx}`);
    return [{ id, d, claimIdx, color: FACT_COLOR, key: id }];
  }));
  const evidenceConnectors = claims.flatMap((claim, claimIdx) => claim.evidence_support.flatMap((support) => {
    const k = citationKey(support.citation);
    if (!citationIndex.has(k)) return [];
    const d = connectionPath(578, nodeY(claimIdx, claims.length), 624, nodeY(citationIndex.get(k) ?? 0, citations.length));
    const id = safeId(`evidence-${support.citation_id}-${claimIdx}`);
    return [{ id, d, claimIdx, color: EVIDENCE_COLOR, key: id }];
  }));

  return (
    <section className="provenance-wrap" aria-labelledby="provenance-heading">
      <div className="provenance-topline">
        <div>
          <h2 id="provenance-heading" className="provenance-title">Evidence lineage</h2>
          <p className="provenance-caption">Traceable relationships in the current synthetic draft payload</p>
        </div>
        <span className="provenance-state"><Network size={11} className="inline mr-1" /> {draft?.status ?? "Awaiting draft"}</span>
      </div>
      {!draft ? (
        <div className="provenance-empty">Lineage becomes available when the encounter draft response is loaded. No provenance relationships are fabricated.</div>
      ) : claims.length === 0 ? (
        <div className="provenance-empty">The current response contains no supported draft claims. Verification state: {draft.verification.status}. No evidence connections are being inferred.</div>
      ) : (
        <>
          <div className="provenance-stage" role="group" tabIndex={0} onMouseLeave={clear} onBlur={clear} aria-label="Scrollable evidence lineage diagram connecting recorded facts, draft claims and evidence citations">
            <svg className="provenance-lines" viewBox="0 0 900 320" preserveAspectRatio="none" aria-hidden="true">
              {[...factConnectors, ...evidenceConnectors].map((c, i) => {
                const on = claimOn(c.claimIdx);
                return (
                  <g key={c.key} className={on ? "provenance-link-group is-on" : "provenance-link-group is-off"}>
                    <path id={c.id} className="provenance-link" pathLength={1} d={c.d} fill="none" stroke={c.color} strokeWidth="1.8" strokeLinecap="round" style={{ animationDelay: `${0.15 + i * 0.07}s` }} />
                    {on ? (
                      <circle className="provenance-pulse" r="2.9" fill={c.color} style={{ filter: `drop-shadow(0 0 4px ${c.color})` }}>
                        <animateMotion dur="2.2s" begin={`${0.9 + i * 0.18}s`} repeatCount="2" fill="remove">
                          <mpath href={`#${c.id}`} />
                        </animateMotion>
                      </circle>
                    ) : null}
                  </g>
                );
              })}
            </svg>
            <div className="provenance-lanes">
              <div className="provenance-lane">
                <div className="provenance-lane-heading"><RadioTower size={13} /> Recorded facts</div>
                <div className="provenance-nodes">
                  {facts.length ? facts.map((fact, i) => (
                    <div
                      className={`provenance-node provenance-node-fact ${isOn(factClaims.get(fact.fact_id)) ? "is-on" : "is-off"}`}
                      key={fact.fact_id}
                      style={{ animationDelay: `${0.05 + i * 0.08}s` }}
                      onMouseEnter={() => focus(factClaims.get(fact.fact_id) ?? new Set())}
                    >
                      <div className="provenance-node-id">{fact.fact_id}</div>
                      <div className="provenance-node-title">{fact.label}: {fact.value} {fact.unit ?? ""}</div>
                      <div className="provenance-node-detail">{fact.source_reference} · {fact.quality_state}</div>
                    </div>
                  )) : <div className="provenance-node provenance-node-fact"><div className="provenance-node-title">No fact support in response</div></div>}
                </div>
              </div>
              <div className="provenance-lane">
                <div className="provenance-lane-heading"><GitBranch size={13} /> Draft claims</div>
                <div className="provenance-nodes">
                  {claims.map((claim, index) => (
                    <div
                      className={`provenance-node provenance-node-claim ${claimOn(index) ? "is-on" : "is-off"}`}
                      key={index}
                      style={{ animationDelay: `${0.25 + index * 0.1}s` }}
                      onMouseEnter={() => focus(new Set([index]))}
                    >
                      <div className="provenance-node-id">CLAIM {String(index + 1).padStart(2, "0")} · {claim.fact_support.length} facts · {claim.evidence_support.length} citations</div>
                      <div className="provenance-node-title">{claim.text}</div>
                    </div>
                  ))}
                </div>
              </div>
              <div className="provenance-lane">
                <div className="provenance-lane-heading"><FileCheck2 size={13} /> Evidence sources</div>
                <div className="provenance-nodes">
                  {citations.length ? citations.map((citation, i) => {
                    const k = citationKey(citation);
                    return (
                      <div
                        className={`provenance-node provenance-node-evidence ${isOn(citationClaims.get(k)) ? "is-on" : "is-off"}`}
                        key={k}
                        style={{ animationDelay: `${0.45 + i * 0.08}s` }}
                        onMouseEnter={() => focus(citationClaims.get(k) ?? new Set())}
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
