"use client";

import { FileCheck2, Fingerprint, GitBranch, Network, RadioTower } from "lucide-react";
import type { SyntheticDraftResponse, VerifiedFact, EvidenceCitation } from "@/lib/api-client";

type Props = { draft: SyntheticDraftResponse | null };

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
  return ["M",x1,y1,"C",middle,y1,middle,y2,x2,y2].join(" ");
}

export function ProvenanceMap({ draft }: Props) {
  const claims = draft?.claims.slice(0, 5) ?? [];
  const facts = draft ? uniqueFacts(draft) : [];
  const citations = draft ? uniqueCitations(draft) : [];
  const factIndex = new Map(facts.map((fact, index) => [fact.fact_id, index]));
  const citationIndex = new Map(citations.map((citation, index) => [
    citation.source_id + ":" + citation.page_number + ":" + citation.chunk_index, index
  ]));
  const nodeY = (index: number, count: number) => 45 + ((index + 0.5) * 250) / Math.max(count, 1);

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
          <div className="provenance-stage" role="group" tabIndex={0} aria-label="Scrollable evidence lineage diagram connecting recorded facts, draft claims and evidence citations">
            <svg className="provenance-lines" viewBox="0 0 900 320" preserveAspectRatio="none" aria-hidden="true">
              {claims.flatMap((claim, claimIdx) => claim.fact_support.flatMap((fact) => {
                const fromIndex = factIndex.get(fact.fact_id);
                if (fromIndex === undefined) return [];
                return [<path key={"fact-" + fact.fact_id + "-" + claimIdx} d={connectionPath(276,nodeY(fromIndex,facts.length),322,nodeY(claimIdx,claims.length))} fill="none" stroke="#70a0ff" strokeWidth="1.7" strokeOpacity=".58" />];
              }))}
              {claims.flatMap((claim, claimIdx) => claim.evidence_support.flatMap((support) => {
                const key = support.citation.source_id + ":" + support.citation.page_number + ":" + support.citation.chunk_index;
                if (!citationIndex.has(key)) return [];
                return [<path key={"evidence-" + support.citation_id + "-" + claimIdx} d={connectionPath(578,nodeY(claimIdx,claims.length),624,nodeY(citationIndex.get(key) ?? 0,citations.length))} fill="none" stroke="#e99bc1" strokeWidth="1.7" strokeOpacity=".62" />];
              }))}
            </svg>
            <div className="provenance-lanes">
              <div className="provenance-lane">
                <div className="provenance-lane-heading"><RadioTower size={13} /> Recorded facts</div>
                <div className="provenance-nodes">
                  {facts.length ? facts.map((fact) => (
                    <div className="provenance-node provenance-node-fact" key={fact.fact_id}>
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
                  {claims.map((claim,index) => (
                    <div className="provenance-node provenance-node-claim" key={index}>
                      <div className="provenance-node-id">CLAIM {String(index+1).padStart(2,"0")} · {claim.fact_support.length} facts · {claim.evidence_support.length} citations</div>
                      <div className="provenance-node-title">{claim.text}</div>
                    </div>
                  ))}
                </div>
              </div>
              <div className="provenance-lane">
                <div className="provenance-lane-heading"><FileCheck2 size={13} /> Evidence sources</div>
                <div className="provenance-nodes">
                  {citations.length ? citations.map((citation) => (
                    <div className="provenance-node provenance-node-evidence" key={citation.source_id+":"+citation.page_number+":"+citation.chunk_index}>
                      <div className="provenance-node-id"><Fingerprint size={9} className="inline" /> {citation.source_id} · p.{citation.page_number}</div>
                      <div className="provenance-node-title">{citation.title}</div>
                      <div className="provenance-node-detail">v{citation.version} · {citation.section_title}</div>
                    </div>
                  )) : <div className="provenance-node provenance-node-evidence"><div className="provenance-node-title">No evidence citations in response</div></div>}
                </div>
              </div>
            </div>
          </div>
          <div className="provenance-legend" aria-hidden="true">
            <span><i style={{background:"#70a0ff"}} /> Fact support</span>
            <span><i style={{background:"#3b6ff5"}} /> Draft claim</span>
            <span><i style={{background:"#e99bc1"}} /> Evidence citation</span>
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
