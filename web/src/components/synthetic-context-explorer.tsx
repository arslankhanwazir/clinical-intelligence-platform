"use client";

import { useEffect, useState } from "react";
import { AlertTriangle, Archive, Database, Fingerprint, RefreshCw, ShieldCheck } from "lucide-react";
import { StatusPill } from "@/components/status-pill";
import {
  createSyntheticContextReplay,
  fetchAccessibleSyntheticPatients,
  fetchSyntheticContextReplay,
  createSyntheticContextReplayComparison,
  fetchSyntheticContextReplayComparisonById,
  fetchSyntheticContextReplayComparisons,
  fetchSyntheticContextReplays,
  fetchSyntheticDecisionContext,
  type AccessibleSyntheticPatient,
  type AuthContext,
  type SyntheticContextReplay,
  type SyntheticContextReplayComparison,
  type SyntheticContextReplayComparisonSummary,
  type SyntheticContextComparisonRecordDescriptor,
  type SyntheticContextReplaySummary,
  type SyntheticDecisionContextPreview
} from "@/lib/api-client";

export function SyntheticContextExplorer({ auth }: { auth: AuthContext }) {
  const [patients, setPatients] = useState<AccessibleSyntheticPatient[]>([]);
  const [selectedPatientId, setSelectedPatientId] = useState("");
  const [context, setContext] = useState<SyntheticDecisionContextPreview | null>(null);
  const [selectedEncounterId, setSelectedEncounterId] = useState("");
  const [replays, setReplays] = useState<SyntheticContextReplaySummary[]>([]);
  const [activeReplay, setActiveReplay] = useState<SyntheticContextReplay | null>(null);
  const [comparison, setComparison] = useState<SyntheticContextReplayComparison | null>(null);
  const [savedComparisons, setSavedComparisons] = useState<SyntheticContextReplayComparisonSummary[]>([]);
  const [loadingComparison, setLoadingComparison] = useState(false);
  const [loadingPatients, setLoadingPatients] = useState(true);
  const [loadingContext, setLoadingContext] = useState(false);
  const [loadingReplays, setLoadingReplays] = useState(false);
  const [savingReplay, setSavingReplay] = useState(false);
  const [replayError, setReplayError] = useState<string | null>(null);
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
      setSavedComparisons([]);
      return;
    }
    let active = true;
    setLoadingContext(true);
    setError(null);
    setContext(null);
    setSelectedEncounterId("");
    setActiveReplay(null);
    setComparison(null);
    setSavedComparisons([]);
    fetchSyntheticDecisionContext(auth, selectedPatientId)
      .then((result) => {
        if (active) {
          setContext(result);
          setSelectedEncounterId(
            result.timeline.find((item) => item.resource_type === "Encounter")?.resource_id ?? ""
          );
        }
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

  useEffect(() => {
    if (!selectedPatientId) {
      setReplays([]);
      setActiveReplay(null);
      setComparison(null);
      return;
    }
    let active = true;
    setLoadingReplays(true);
    setReplayError(null);
    fetchSyntheticContextReplays(auth, selectedPatientId)
      .then((items) => {
        if (active) setReplays(items);
      })
      .catch((err: unknown) => {
        if (active) {
          setReplayError(err instanceof Error ? err.message : "Unable to load saved context replays.");
        }
      })
      .finally(() => {
        if (active) setLoadingReplays(false);
      });
    return () => {
      active = false;
    };
  }, [auth, selectedPatientId]);

  const selected = patients.find((item) => item.patient_id === selectedPatientId);
  const encounters = context?.timeline.filter((item) => item.resource_type === "Encounter") ?? [];

  const captureReplay = async () => {
    if (!selectedPatientId || !selectedEncounterId) return;
    setSavingReplay(true);
    setReplayError(null);
    try {
      const replay = await createSyntheticContextReplay(auth, selectedPatientId, selectedEncounterId);
      setActiveReplay(replay);
      setComparison(null);
      setSavedComparisons([]);
      setReplays((current) => [
        replay,
        ...current.filter((item) => item.replay_id !== replay.replay_id)
      ]);
    } catch (err) {
      setReplayError(err instanceof Error ? err.message : "Unable to capture the encounter context.");
    } finally {
      setSavingReplay(false);
    }
  };

  const openReplay = async (replayId: string) => {
    if (!selectedPatientId) return;
    setReplayError(null);
    try {
      const replay = await fetchSyntheticContextReplay(auth, selectedPatientId, replayId);
      const comparisonHistory = await fetchSyntheticContextReplayComparisons(
        auth,
        selectedPatientId,
        replayId
      );
      setActiveReplay(replay);
      setComparison(null);
      setSavedComparisons(comparisonHistory);
      setReplays((current) => current.map((item) =>
        item.replay_id === replay.replay_id
          ? { ...item, integrity_status: replay.integrity_status }
          : item
      ));
    } catch (err) {
      setReplayError(err instanceof Error ? err.message : "Unable to verify and open this context replay.");
    }
  };

  const compareCurrent = async () => {
    if (!selectedPatientId || !activeReplay || activeReplay.integrity_status !== "verified") return;
    setLoadingComparison(true);
    setReplayError(null);
    try {
      const result = await createSyntheticContextReplayComparison(
        auth,
        selectedPatientId,
        activeReplay.replay_id
      );
      setComparison(result);
      setSavedComparisons((current) => [
        {
          comparison_id: result.comparison_id,
          comparison_sha256: result.comparison_sha256,
          audit_event_hash: result.audit_event_hash,
          audit_event_previous_hash: result.audit_event_previous_hash,
          compared_at: result.compared_at,
          counts: result.counts,
          integrity_status: result.integrity_status
        },
        ...current.filter((item) => item.comparison_id !== result.comparison_id)
      ]);
    } catch (err) {
      setReplayError(err instanceof Error ? err.message : "Unable to compare the stored and current context.");
    } finally {
      setLoadingComparison(false);
    }
  };

  const verifySavedComparison = async () => {
    if (!selectedPatientId || !activeReplay || !comparison) return;
    setLoadingComparison(true);
    setReplayError(null);
    try {
      const result = await fetchSyntheticContextReplayComparisonById(
        auth,
        selectedPatientId,
        activeReplay.replay_id,
        comparison.comparison_id
      );
      setComparison(result);
      setSavedComparisons((current) => current.map((item) =>
        item.comparison_id === result.comparison_id
          ? {
              ...item,
              comparison_sha256: result.comparison_sha256,
              audit_event_hash: result.audit_event_hash,
              audit_event_previous_hash: result.audit_event_previous_hash,
              compared_at: result.compared_at,
              counts: result.counts,
              integrity_status: "verified"
            }
          : item
      ));
    } catch (err) {
      setReplayError(err instanceof Error ? err.message : "Unable to verify the saved comparison artifact.");
    } finally {
      setLoadingComparison(false);
    }
  };

  const openSavedComparison = async (comparisonId: string) => {
    if (!selectedPatientId || !activeReplay) return;
    setLoadingComparison(true);
    setReplayError(null);
    try {
      const result = await fetchSyntheticContextReplayComparisonById(
        auth,
        selectedPatientId,
        activeReplay.replay_id,
        comparisonId
      );
      setComparison(result);
      setSavedComparisons((current) => current.map((item) =>
        item.comparison_id === result.comparison_id
          ? {
              ...item,
              comparison_sha256: result.comparison_sha256,
              audit_event_hash: result.audit_event_hash,
              audit_event_previous_hash: result.audit_event_previous_hash,
              compared_at: result.compared_at,
              counts: result.counts,
              integrity_status: "verified"
            }
          : item
      ));
    } catch (err) {
      setReplayError(err instanceof Error ? err.message : "Unable to reopen the saved comparison artifact.");
    } finally {
      setLoadingComparison(false);
    }
  };

  const describeComparisonDescriptor = (
    value: SyntheticContextComparisonRecordDescriptor
      | SyntheticContextComparisonRecordDescriptor[]
      | null
  ): string => {
    if (!value) return "No matching record";
    const records = Array.isArray(value) ? value : [value];
    return records.map((item) =>
      "v" + (item.source_version_id ?? "not recorded")
      + " · record SHA-256 " + item.record_sha256.slice(0, 12) + "…"
      + (item.source_payload_sha256
        ? " · source SHA-256 " + item.source_payload_sha256.slice(0, 12) + "…"
        : "")
    ).join("; ");
  };

  const comparisonCounts: Array<{ label: string; count: number }> = comparison ? [
    { label: "Added", count: comparison.counts.added },
    { label: "Changed", count: comparison.counts.changed },
    { label: "Missing", count: comparison.counts.missing },
    { label: "Ambiguous", count: comparison.counts.ambiguous },
    { label: "Unchanged", count: comparison.counts.unchanged }
  ] : [];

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
            disabled={loadingPatients || patients.length === 0 || loadingComparison}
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

          <div className="rounded-lg border border-slate-300/60 p-3">
            <div className="mb-2 flex items-center gap-2 text-xs font-bold text-ink">
              <Archive size={14} />
              Encounter context replay
            </div>
            <p className="mb-3 text-xs leading-relaxed text-muted">
              Capture an immutable copy of this synthetic encounter context. The replay preserves the selected encounter, linked records and patient-level records as they existed at capture time. It does not interpret clinical data or generate a clinical decision.
            </p>
            <div className="flex flex-wrap items-end gap-2">
              <div className="min-w-[220px] flex-1">
                <label htmlFor="synthetic-context-encounter" className="mb-1 block text-xs font-bold text-ink">
                  Select encounter
                </label>
                <select
                  id="synthetic-context-encounter"
                  className="sx-input w-full"
                  value={selectedEncounterId}
                  onChange={(event) => setSelectedEncounterId(event.target.value)}
                  disabled={encounters.length === 0 || savingReplay}
                >
                  {encounters.length === 0 ? <option value="">No linked encounter available</option> : null}
                  {encounters.map((item) => (
                    <option key={item.resource_id} value={item.resource_id}>
                      {(item.effective_time ?? "Encounter date not recorded") + " · " + item.resource_id}
                    </option>
                  ))}
                </select>
              </div>
              <button
                type="button"
                className="button button-primary !py-2 !text-xs"
                onClick={() => void captureReplay()}
                disabled={!selectedEncounterId || savingReplay || loadingComparison}
              >
                {savingReplay ? "Capturing…" : "Capture context replay"}
              </button>
            </div>
            {encounters.length === 0 ? (
              <p className="mt-2 text-[11px] text-muted">
                Import or link a synthetic Encounter resource before capturing an encounter-scoped replay.
              </p>
            ) : null}

            <div className="mt-3 border-t border-slate-300/50 pt-3">
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-xs font-bold text-ink">Saved context replays</h3>
                <span className="text-[10px] text-muted">
                  {loadingReplays ? "Loading…" : replays.length + " capture(s)"}
                </span>
              </div>
              {replays.length === 0 && !loadingReplays ? (
                <p className="text-xs text-muted">No saved encounter context replay exists for this patient yet.</p>
              ) : (
                <div className="space-y-2">
                  {replays.map((replay) => (
                    <div key={replay.replay_id} className="flex flex-wrap items-center justify-between gap-2 rounded-md bg-surface-secondary p-2">
                      <div className="min-w-0">
                        <div className="text-xs font-semibold text-ink">
                          {new Date(replay.created_at).toLocaleString()}
                        </div>
                        <div className="break-all text-[10px] text-muted">
                          {"Encounter " + replay.encounter_id + " · " + replay.resource_count + " resource(s) · " + replay.snapshot_sha256.slice(0, 12) + "…"}
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <StatusPill tone={replay.integrity_status === "verified" ? "success" : "warning"}>
                          {replay.integrity_status}
                        </StatusPill>
                        <button
                          type="button"
                          className="button button-secondary !py-1.5 !text-[11px]"
                          onClick={() => void openReplay(replay.replay_id)}
                        >
                          Reopen
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
            {replayError ? (
              <div className="mt-3 rounded-md border border-rose-300/40 bg-rose-50/60 p-2 text-xs text-rose-800" role="alert">
                {replayError}
              </div>
            ) : null}
          </div>

          {activeReplay ? (
            <div className="rounded-lg border border-emerald-300/40 bg-emerald-50/30 p-3">
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-xs font-bold text-ink">Stored context replay</h3>
                <StatusPill tone={activeReplay.integrity_status === "verified" ? "success" : "danger"}>
                  Integrity {activeReplay.integrity_status}
                </StatusPill>
              </div>
              <div className="mb-2 text-[10px] text-muted">
                {"Captured " + new Date(activeReplay.created_at).toLocaleString() + " · Encounter " + activeReplay.encounter_id}
              </div>
              <code className="block break-all text-[10px] leading-relaxed text-muted">
                {"SHA-256: " + activeReplay.snapshot_sha256}
              </code>
              <p className="mt-2 text-[11px] text-emerald-900">
                This view is loaded from the immutable stored snapshot, not reconstructed from the current patient record.
              </p>
              <div
                className="mt-3 rounded-lg border border-slate-300/60 bg-white/70 p-3"
                role="region"
                aria-label="Patient-specific decision replay envelope"
              >
                <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                  <h4 className="text-xs font-bold text-ink">Patient-specific decision replay envelope</h4>
                  <div className="flex flex-wrap items-center gap-2">
                    <StatusPill tone={activeReplay.decision_replay_envelope.context_integrity_status === "verified" ? "success" : "danger"}>
                      Context {activeReplay.decision_replay_envelope.context_integrity_status}
                    </StatusPill>
                    <StatusPill tone="warning">AI decision not linked</StatusPill>
                  </div>
                </div>
                <div className="grid gap-2 text-[10px] text-muted sm:grid-cols-2">
                  <div className="break-all">Patient: {activeReplay.decision_replay_envelope.patient_id}</div>
                  <div className="break-all">Encounter: {activeReplay.decision_replay_envelope.encounter_id}</div>
                  <div className="break-all">Replay: {activeReplay.decision_replay_envelope.replay_id}</div>
                  <div>Captured: {new Date(activeReplay.decision_replay_envelope.captured_at).toLocaleString()}</div>
                  <div>Source record references: {activeReplay.decision_replay_envelope.source_record_count}</div>
                  <div>Data-quality flags: {activeReplay.decision_replay_envelope.data_quality_flag_count}</div>
                </div>
                <div className="mt-2 space-y-1">
                  <div className="text-[10px] font-bold uppercase tracking-wide text-muted">Context snapshot SHA-256</div>
                  <code className="block break-all text-[10px] text-muted">{activeReplay.decision_replay_envelope.context_snapshot_sha256}</code>
                  <div className="text-[10px] font-bold uppercase tracking-wide text-muted">Envelope SHA-256</div>
                  <code className="block break-all text-[10px] text-muted">{activeReplay.decision_replay_envelope.envelope_sha256}</code>
                </div>
                <p className="mt-2 text-[11px] leading-relaxed text-ink">
                  No patient-specific AI decision is linked. The existing AI route remains the separate fixed regression case SYNTH-CASE-001; this patient replay is not passed into that route.
                </p>
                <p className="mt-1 text-[11px] leading-relaxed text-muted">
                  Clinical input mapping is not approved. This envelope preserves source provenance and data-quality flags only; clinical draft generation remains disabled.
                </p>
                <details className="mt-3 rounded-md bg-surface-secondary p-2">
                  <summary className="cursor-pointer text-[11px] font-semibold text-ink">
                    Source record provenance manifest ({activeReplay.decision_replay_envelope.source_record_manifest.length})
                  </summary>
                  <div className="mt-2 space-y-2">
                    {activeReplay.decision_replay_envelope.source_record_manifest.map((source, index) => (
                      <div key={source.source_record_id ?? source.resource_id ?? index} className="rounded border border-slate-300/50 bg-white/60 p-2">
                        <div className="text-[11px] font-semibold text-ink">
                          {(source.resource_type ?? "Resource") + " · " + (source.source_system ?? "Unknown source")}
                        </div>
                        <div className="break-all text-[10px] text-muted">
                          {(source.source_record_id_external ?? source.source_record_id ?? source.resource_id ?? "Source ID unavailable")}
                          {" · version " + (source.source_version_id ?? "not recorded")}
                        </div>
                        <div className="break-all text-[10px] text-muted">
                          {"Payload SHA-256: " + (source.source_payload_sha256 ?? "not recorded")}
                        </div>
                      </div>
                    ))}
                  </div>
                </details>
                <details className="mt-2 rounded-md bg-surface-secondary p-2">
                  <summary className="cursor-pointer text-[11px] font-semibold text-ink">
                    Data-quality flags ({activeReplay.decision_replay_envelope.data_quality_flags.length})
                  </summary>
                  {activeReplay.decision_replay_envelope.data_quality_flags.length === 0 ? (
                    <p className="mt-2 text-[10px] text-muted">No data-quality flags were stored with this synthetic patient snapshot.</p>
                  ) : (
                    <ul className="mt-2 space-y-1">
                      {activeReplay.decision_replay_envelope.data_quality_flags.map((flag, index) => (
                        <li key={flag.code + ":" + flag.field_path + ":" + index} className="text-[10px] text-muted">
                          {flag.code + " · " + flag.field_path + " · " + flag.reason}
                        </li>
                      ))}
                    </ul>
                  )}
                </details>
              </div>
              <div className="mt-3 flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  className="button button-secondary !py-1.5 !text-[11px]"
                  onClick={() => void compareCurrent()}
                  disabled={loadingComparison || activeReplay.integrity_status !== "verified"}
                >
                  {loadingComparison ? "Comparing…" : "Compare with current context"}
                </button>
                {comparison ? (
                  <button
                    type="button"
                    className="button button-secondary !py-1.5 !text-[11px]"
                    onClick={() => void verifySavedComparison()}
                    disabled={loadingComparison}
                  >
                    Verify saved comparison
                  </button>
                ) : null}
                {activeReplay.integrity_status !== "verified" ? (
                  <span className="text-[10px] text-rose-800">
                    Comparison is disabled because replay integrity is not verified.
                  </span>
                ) : null}
              </div>
              {savedComparisons.length > 0 ? (
                <div
                  className="mt-3 rounded-lg border border-slate-300/60 bg-white/70 p-3"
                  role="region"
                  aria-label="Saved context comparison history"
                >
                  <div className="mb-2 flex items-center justify-between gap-2">
                    <h4 className="text-xs font-bold text-ink">Saved comparison history</h4>
                    <span className="text-[10px] text-muted">{savedComparisons.length} artifact(s)</span>
                  </div>
                  <div className="space-y-2">
                    {savedComparisons.map((item) => (
                      <div
                        key={item.comparison_id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-md bg-surface-secondary p-2"
                      >
                        <div className="min-w-0">
                          <div className="text-[11px] font-semibold text-ink">
                            {item.compared_at ? new Date(item.compared_at).toLocaleString() : "Comparison time unavailable"}
                          </div>
                          <div className="text-[10px] text-muted">
                            {item.counts
                              ? item.counts.added + " added · " + item.counts.changed + " changed · "
                                + item.counts.missing + " missing · " + item.counts.ambiguous + " ambiguous"
                              : "Counts unavailable"}
                          </div>
                          <div className="break-all text-[10px] text-muted">
                            {"SHA-256 " + (item.comparison_sha256?.slice(0, 16) ?? "unavailable") + "…"}
                          </div>
                        </div>
                        <div className="flex items-center gap-2">
                          <StatusPill
                            tone={item.integrity_status === "verified" ? "success" : item.integrity_status === "failed" ? "danger" : "neutral"}
                          >
                            {item.integrity_status}
                          </StatusPill>
                          <button
                            type="button"
                            className="button button-secondary !py-1.5 !text-[11px]"
                            onClick={() => void openSavedComparison(item.comparison_id)}
                            disabled={loadingComparison || item.integrity_status === "failed"}
                          >
                            Open saved comparison
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              ) : null}
              {comparison ? (
                <div
                  className="mt-3 rounded-lg border border-slate-300/60 bg-white/70 p-3"
                  role="region"
                  aria-label="Synthetic context comparison"
                >
                  <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                    <h4 className="text-xs font-bold text-ink">Current stored context comparison</h4>
                    <StatusPill tone="neutral">Non-clinical · synthetic only</StatusPill>
                    <StatusPill tone={comparison.integrity_status === "verified" ? "success" : "neutral"}>
                      {comparison.integrity_status === "verified"
                        ? "Saved payload SHA-256 verified"
                        : "Saved payload SHA-256 recorded"}
                    </StatusPill>
                  </div>
                  <div className="mb-2 space-y-1 text-[10px] text-muted">
                    <div className="break-all">Saved comparison ID: {comparison.comparison_id}</div>
                    <div className="break-all">Comparison SHA-256: {comparison.comparison_sha256}</div>
                    <div className="break-all">Audit event hash: {comparison.audit_event_hash}</div>
                    <div className="break-all">Previous audit hash: {comparison.audit_event_previous_hash}</div>
                  </div>
                  <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
                    {comparisonCounts.map(({ label, count }) => (
                      <div key={label} className="rounded-md bg-surface-secondary p-2">
                        <div className="text-[10px] font-bold uppercase tracking-wide text-muted">{label}</div>
                        <div className="mt-1 text-lg font-semibold tabular-nums text-ink">{count}</div>
                      </div>
                    ))}
                  </div>
                  <p className="mt-3 text-[10px] leading-relaxed text-muted">
                    This comparison reports record identity, source versions and integrity fingerprints only.
                    It does not interpret clinical content or generate a clinical decision.
                  </p>
                  {comparison.changes.length === 0 ? (
                    <p className="mt-2 text-xs text-muted">
                      No record-level differences were observed between the stored replay and current context.
                    </p>
                  ) : (
                    <div className="mt-3 space-y-2">
                      {comparison.changes.map((change) => (
                        <div
                          key={[
                            change.status,
                            change.identity.resource_type,
                            change.identity.source_system,
                            change.identity.source_record_id_external
                          ].join(":")}
                          className="rounded-md border border-slate-300/50 p-2"
                        >
                          <div className="flex flex-wrap items-center gap-2">
                            <StatusPill
                              tone={
                                change.status === "added"
                                  ? "info"
                                  : change.status === "missing"
                                    ? "danger"
                                    : "warning"
                              }
                            >
                              {change.status}
                            </StatusPill>
                            <span className="break-all text-[11px] font-semibold text-ink">
                              {change.identity.resource_type} · {change.identity.source_system} ·{" "}
                              {change.identity.source_record_id_external}
                            </span>
                          </div>
                          <div className="mt-2 grid gap-1 text-[10px] text-muted sm:grid-cols-2">
                            <div>Baseline: {describeComparisonDescriptor(change.baseline)}</div>
                            <div>Current: {describeComparisonDescriptor(change.current)}</div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                  <div className="mt-3 border-t border-slate-300/50 pt-2 text-[10px] text-muted">
                    Mapping not approved · Clinical draft generation disabled · Scope: synthetic context comparison only
                  </div>
                </div>
              ) : null}
              <div className="mt-3 space-y-2">
                {activeReplay.snapshot.timeline.map((item) => (
                  <details key={item.resource_id} className="rounded-md border border-emerald-300/30 bg-white/60 p-2">
                    <summary className="cursor-pointer text-xs font-semibold text-ink">
                      {item.resource_type + " · " + (item.effective_time ?? "No effective time") + " · " + (item.relationship_scope ?? "patient-level")}
                    </summary>
                    <div className="mt-2 text-[10px] text-muted">
                      {"Source: " + (item.provenance?.source_system ?? "Unavailable") + " · Version: " + (item.provenance?.source_version_id ?? "Unavailable")}
                    </div>
                    <pre className="mt-2 max-h-40 overflow-auto rounded bg-surface-secondary p-2 text-[10px] leading-relaxed text-ink">
                      {JSON.stringify(item.resource_data, null, 2)}
                    </pre>
                  </details>
                ))}
              </div>
              <div className="mt-2 text-[10px] text-muted">
                Clinical mapping: not approved · Draft generation: disabled · Scope: synthetic context capture only
              </div>
            </div>
          ) : null}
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
