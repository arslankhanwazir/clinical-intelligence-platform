"use client";

import { useEffect, useState } from "react";
import { fetchDraftLineage, type AuthContext, type DraftLineageRecord } from "@/lib/api-client";

// Read-only history of one AI decision run. Shows what was recorded; shows "not linked" where no patient link exists.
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

  return (
    <div aria-label="Decision lineage" className="rounded-lg bg-slate-50 p-2.5 text-[10px] text-muted leading-relaxed">
      <strong>Decision lineage</strong>
      <div>Run {record.run.id.slice(0, 8)} · outcome {record.run.outcome} · verification {record.run.verification_status}</div>
      <div>Model {record.run.model ?? "not recorded"} · prompt {record.run.prompt_version} · verifier {record.run.verifier_version}</div>
      <div>Draft hash {record.run.draft_sha256.slice(0, 12)} · evidence references {record.run.evidence_reference_count}</div>
      <div>
        Clinician review: {record.review ? `${record.review.decision} at ${new Date(record.review.created_at).toLocaleString()}` : "not recorded"}
      </div>
      <div>Finalisation: {record.finalisation ? `recorded (${record.finalisation.id.slice(0, 8)})` : "not recorded"}</div>
      <div>Patient link: not linked. {record.patient_link.reason}</div>
    </div>
  );
}
