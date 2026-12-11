"use client";

import { useEffect, useState } from "react";
import { AlertTriangle, Database, Fingerprint, RefreshCw, ShieldCheck } from "lucide-react";
import { StatusPill } from "@/components/status-pill";
import {
  fetchAccessibleSyntheticPatients,
  fetchSyntheticDecisionContext,
  type AccessibleSyntheticPatient,
  type AuthContext,
  type SyntheticDecisionContextPreview
} from "@/lib/api-client";

export function SyntheticContextExplorer({ auth }: { auth: AuthContext }) {
  const [patients, setPatients] = useState<AccessibleSyntheticPatient[]>([]);
  const [selectedPatientId, setSelectedPatientId] = useState("");
  const [context, setContext] = useState<SyntheticDecisionContextPreview | null>(null);
  const [loadingPatients, setLoadingPatients] = useState(true);
  const [loadingContext, setLoadingContext] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoadingPatients(true);
    setError(null);
    fetchAccessibleSyntheticPatients(auth)
      .then((items) => {
        if (!active) return;
        setPatients(items);
        setSelectedPatientId((current) =>
          current && items.some((item) => item.patient_id === current)
            ? current
            : items[0]?.patient_id ?? ""
        );
      })
      .catch((err: unknown) => {
        if (active) {
          setError(err instanceof Error ? err.message : "Unable to load authorized synthetic patients.");
        }
      })
      .finally(() => {
        if (active) setLoadingPatients(false);
      });
    return () => {
      active = false;
    };
  }, [auth]);

  useEffect(() => {
    if (!selectedPatientId) {
      setContext(null);
      return;
    }
    let active = true;
    setLoadingContext(true);
    setError(null);
    setContext(null);
    fetchSyntheticDecisionContext(auth, selectedPatientId)
      .then((result) => {
        if (active) setContext(result);
      })
      .catch((err: unknown) => {
        if (active) {
          setError(err instanceof Error ? err.message : "Unable to load the synthetic context snapshot.");
        }
      })
      .finally(() => {
        if (active) setLoadingContext(false);
      });
    return () => {
      active = false;
    };
  }, [auth, selectedPatientId]);

  const selected = patients.find((item) => item.patient_id === selectedPatientId);

  return (
    <section className="glass-panel mb-4 p-4" aria-label="Multi-patient synthetic context explorer">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="mb-1 flex items-center gap-2">
            <Database size={16} aria-hidden="true" />
            <h2 className="text-sm font-bold text-ink">Multi-patient context explorer</h2>
          </div>
          <p className="text-xs text-muted">
            Loads only tenant-scoped synthetic patients with an active explicit access grant.
          </p>
        </div>
        <StatusPill tone="neutral">Synthetic data only</StatusPill>
      </div>

      <div className="mb-4 flex flex-wrap items-end gap-3">
        <div className="min-w-[240px] flex-1">
          <label htmlFor="synthetic-context-patient" className="mb-1 block text-xs font-bold text-ink">
            Select stored patient context
          </label>
          <select
            id="synthetic-context-patient"
            className="sx-input w-full"
            value={selectedPatientId}
            onChange={(event) => setSelectedPatientId(event.target.value)}
            disabled={loadingPatients || patients.length === 0}
          >
            {patients.length === 0 ? <option value="">No authorized synthetic patients</option> : null}
            {patients.map((patient) => (
              <option key={patient.patient_id} value={patient.patient_id}>
                {patient.source_system} · {patient.source_patient_id}
              </option>
            ))}
          </select>
        </div>
        <div className="flex items-center gap-2 text-xs text-muted">
          <span>{loadingPatients ? "Loading directory…" : `${patients.length} authorized patient(s)`}</span>
          {loadingContext ? <RefreshCw size={13} className="animate-spin" aria-label="Loading context" /> : null}
        </div>
      </div>

      {error ? (
        <div className="mb-3 flex items-start gap-2 rounded-lg border border-rose-300/40 bg-rose-50/60 p-3 text-xs text-rose-800" role="alert">
          <AlertTriangle size={14} className="mt-0.5 shrink-0" />
          <span>{error}</span>
        </div>
      ) : null}

      {context ? (
        <div className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="rounded-lg bg-surface-secondary p-3">
              <div className="text-[10px] font-bold uppercase tracking-wide text-muted">Stored resources</div>
              <div className="mt-1 text-xl font-semibold text-ink">{context.timeline.length}</div>
            </div>
            <div className="rounded-lg bg-surface-secondary p-3">
              <div className="text-[10px] font-bold uppercase tracking-wide text-muted">Data-quality flags</div>
              <div className="mt-1 text-xl font-semibold text-ink">{context.quality_flag_count}</div>
            </div>
            <div className="rounded-lg bg-surface-secondary p-3">
              <div className="text-[10px] font-bold uppercase tracking-wide text-muted">Context source</div>
              <div className="mt-1 text-sm font-semibold text-ink">{selected?.source_system ?? "Synthetic"}</div>
            </div>
          </div>

          <div className="rounded-lg border border-slate-300/60 p-3">
            <div className="mb-2 flex items-center gap-2 text-xs font-bold text-ink">
              <Fingerprint size={14} />
              Patient-specific context fingerprint
            </div>
            <code className="block break-all text-[10px] leading-relaxed text-muted">{context.snapshot_sha256}</code>
            <div className="mt-2 flex flex-wrap gap-2">
              {Object.entries(context.resource_counts).map(([kind, count]) => (
                <StatusPill key={kind} tone="info">{kind}: {count}</StatusPill>
              ))}
            </div>
          </div>

          <div className="rounded-lg border border-amber-300/50 bg-amber-50/50 p-3">
            <div className="mb-1 flex items-center gap-2 text-xs font-bold text-amber-900">
              <ShieldCheck size={14} />
              Clinical mapping gate remains closed
            </div>
            <p className="text-xs leading-relaxed text-amber-900">
              Stored context is now selected and fingerprinted per patient. AI clinical draft generation remains disabled until a qualified clinician approves the input mapping, code systems, units, freshness rules, exclusions and conflict handling.
            </p>
          </div>

          <div>
            <h3 className="mb-2 text-xs font-bold text-ink">Source-preserving context records</h3>
            {context.timeline.length === 0 ? (
              <p className="text-xs text-muted">No linked timeline resources are stored for this patient.</p>
            ) : (
              <div className="space-y-2">
                {context.timeline.map((item) => (
                  <details key={item.resource_id} className="rounded-lg border border-slate-300/50 p-3">
                    <summary className="cursor-pointer text-xs font-semibold text-ink">
                      {item.resource_type} · {item.effective_time ?? "No effective time"}
                    </summary>
                    <div className="mt-2 space-y-2">
                      <div className="text-[10px] text-muted">
                        Source: {item.provenance?.source_system ?? "Unavailable"} · Version: {item.provenance?.source_version_id ?? "Unavailable"}
                      </div>
                      <pre className="max-h-48 overflow-auto rounded bg-surface-secondary p-2 text-[10px] leading-relaxed text-ink">
                        {JSON.stringify(item.resource_data, null, 2)}
                      </pre>
                      {item.provenance?.payload_sha256 ? (
                        <code className="block break-all text-[10px] text-muted">
                          SHA-256: {item.provenance.payload_sha256}
                        </code>
                      ) : null}
                    </div>
                  </details>
                ))}
              </div>
            )}
          </div>
        </div>
      ) : null}

      {!loadingPatients && !loadingContext && patients.length === 0 && !error ? (
        <p className="text-xs text-muted">No patient is currently granted to this clinician in this synthetic tenant.</p>
      ) : null}
    </section>
  );
}
