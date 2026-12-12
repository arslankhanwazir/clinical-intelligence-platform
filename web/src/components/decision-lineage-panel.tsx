"use client";

import { useEffect, useState } from "react";
import { fetchDraftLineage, type AuthContext, type DraftLineageRecord } from "@/lib/api-client";

// Read-only history of one AI decision run, as stored. Shows what was recorded, what is missing, and what the
// integrity check can and cannot confirm. Never invents a patient link.
export function DecisionLineagePanel({ runId, auth }: { runId: string; auth: AuthContext }) {
  const [record, setRecord] = useState<DraftLineageRecord | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    fetchDraftLineage(auth, runId)
      .then((data) => {
        if (active) setRecord(data);
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : "Lineage could not be loaded.");
      });
    return () => {
      active = false;
    };
  }, [auth, runId]);

  if (error) {
    return (
      <div role="alert" className="rounded-lg bg-red-50 p-2.5 text-[11px] text-red-800">
        <strong>Decision lineage unavailable:</strong> {error}
      </div>
    );
  }
  if (!record) {
    return <div role="status" className="rounded-lg bg-slate-50 p-2.5 text-[10px] text-muted">Loading decision lineage…</div>;
  }

  const { run, review, finalisation, integrity } = record;
  const refs = run.evidence_references;
  return (
    <div aria-label="Decision lineage" className="rounded-lg bg-slate-50 p-2.5 text-[10px] text-muted leading-relaxed">
      <strong>Decision lineage</strong>
      <div>Run {run.id.slice(0, 8)} · outcome {run.outcome} · verification {run.verification_status}</div>
      <div>Model {run.model ?? "not recorded"} · digest {run.model_digest ? run.model_digest.slice(0, 12) : "not recorded"}</div>
      <div>Prompt {run.prompt_version} · verifier {run.verifier_version}</div>
      <div>
        Rule pack {run.rule_pack_id ?? "none"} {run.rule_pack_version ?? ""} · hash {run.rule_pack_sha256 ? run.rule_pack_sha256.slice(0, 12) : "not recorded"}
      </div>
      <div>Snapshot hash {run.patient_context_snapshot_sha256.slice(0, 12)} · draft hash {run.draft_sha256.slice(0, 12)}</div>
      <div>
        Evidence references ({refs.length}):{" "}
        {refs.length === 0
          ? "none recorded"
          : refs.map((ref, i) => (
              <span key={i}>
                {i > 0 ? "; " : ""}
                {String(ref.source_version_id ?? "source")} p.{String(ref.page_number ?? "?")} {String(ref.section_locator ?? "")}
              </span>
            ))}
      </div>
      <div>
        Clinician review:{" "}
        {review
          ? `${review.decision} by ${review.reviewer_sub} at ${new Date(review.created_at).toLocaleString()}`
          : "not recorded"}
      </div>
      <div>
        Finalisation:{" "}
        {finalisation ? `recorded by ${finalisation.finaliser_sub} (${finalisation.id.slice(0, 8)})` : "not recorded"}
      </div>
      <div>
        Integrity check:{" "}
        {integrity.status === "verified"
          ? "draft hash recomputed from the stored draft body and matches"
          : integrity.status === "internally_consistent"
            ? "stored values are consistent (draft body not stored for this run)"
            : "inconsistent"}{" "}
        ({Object.entries(integrity.checks).filter(([, ok]) => ok).length}/{Object.keys(integrity.checks).length} checks pass)
      </div>
      <div>{integrity.limitation}</div>
      <div>Patient link: not linked. {record.patient_link.reason}</div>
      {run.draft_body ? (
        <details className="mt-2">
          <summary className="cursor-pointer">Stored draft (read-only)</summary>
          <pre className="mt-1 max-h-48 overflow-auto whitespace-pre-wrap break-words rounded bg-white p-2 text-[10px]">
            {JSON.stringify(run.draft_body, null, 2).slice(0, 4000)}
          </pre>
        </details>
      ) : (
        <div>Draft body not stored for this run.</div>
      )}
    </div>
  );
}
