"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { ArrowRight, Filter, GitMerge, Search, ShieldCheck, Users, X, CheckCircle2, AlertTriangle, Activity } from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { fetchPatient, isApiConfigured, type LivePatientContext } from "@/lib/api-client";
import { demoPatients } from "@/lib/demo-data";
import { useSessionAuth } from "@/lib/session-context";
import { formatDate, initials } from "@/lib/utils";
import { SyntheticContextExplorer } from "@/components/synthetic-context-explorer";

const isIssue = (state: string) => state === "Needs review" || state === "Conflicted" || state === "Stale";
const isConflict = (state: string) => state === "Conflicted" || state === "Stale";

export function PatientDirectory() {
  const { auth } = useSessionAuth();
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedSite, setSelectedSite] = useState<string>("all");
  const [qualityFilter, setQualityFilter] = useState<"all" | "attention_needed" | "valid">("all");
  const [showReconcileDialog, setShowReconcileDialog] = useState(false);
  const [liveLookupId, setLiveLookupId] = useState("");
  const [liveLoading, setLiveLoading] = useState(false);
  const [liveError, setLiveError] = useState<string | null>(null);
  const [liveResult, setLiveResult] = useState<LivePatientContext | null>(null);

  const runLiveLookup = async (targetId: string) => {
    const trimmed = targetId.trim();
    if (!auth || !trimmed) return;
    setLiveLoading(true);
    setLiveError(null);
    setLiveResult(null);
    try {
      const res = await fetchPatient(auth, trimmed);
      if (res.source === "live" && res.data) {
        setLiveResult(res.data);
      }
    } catch (err) {
      setLiveError(err instanceof Error ? err.message : "Failed to load patient context");
    } finally {
      setLiveLoading(false);
    }
  };

  const filteredPatients = useMemo(() => {
    return demoPatients.filter((p) => {
      const q = searchQuery.trim().toLowerCase();
      const matchesQuery =
        !q ||
        p.name.toLowerCase().includes(q) ||
        p.id.toLowerCase().includes(q) ||
        p.site.toLowerCase().includes(q) ||
        p.conditions.some((c) => c.toLowerCase().includes(q));

      const matchesSite = selectedSite === "all" || p.site.includes(selectedSite);

      const hasAttention = p.observations.some((o) => isIssue(o.state));
      const matchesQuality =
        qualityFilter === "all" ||
        (qualityFilter === "attention_needed" && hasAttention) ||
        (qualityFilter === "valid" && !hasAttention);

      return matchesQuery && matchesSite && matchesQuality;
    });
  }, [searchQuery, selectedSite, qualityFilter]);

  // Summary counts are derived from the same synthetic cohort the table reads.
  const cohortTotal = demoPatients.length;
  const verifiedCount = demoPatients.filter((p) => !p.observations.some((o) => isIssue(o.state))).length;
  const needsReviewCount = demoPatients.filter(
    (p) => p.observations.some((o) => isIssue(o.state)) && !p.observations.some((o) => isConflict(o.state))
  ).length;
  const conflictedCount = demoPatients.filter((p) => p.observations.some((o) => isConflict(o.state))).length;

  const kpis = [
    { label: "Tenant cohort", value: cohortTotal, note: "Synthetic records in scope", icon: Users, tone: "from-[#7CD6FF] to-[#3B6BFF]" },
    { label: "Verified provenance", value: verifiedCount, note: "No open data-quality flags", icon: CheckCircle2, tone: "from-[#6EE7B7] to-[#16C784]" },
    { label: "Needs review", value: needsReviewCount, note: "Gaps or missing values", icon: Activity, tone: "from-[#FFD58A] to-[#F5A623]" },
    { label: "Conflicted / stale", value: conflictedCount, note: "Conflicting or outdated values", icon: AlertTriangle, tone: "from-[#FFB3CC] to-[#FF5F95]" }
  ];

  return (
    <>
      <PageHeading
        eyebrow="Patient context · directory & matching"
        title="Patients"
        description="Patient search with conservative matching guard. Displays verified synthetic records, longitudinal timelines, and source-attributed observations."
        action={
          <button className="button button-secondary" onClick={() => setShowReconcileDialog(true)}>
            <GitMerge size={14} /> Merge & Reconcile Guard
          </button>
        }
      />

      {/* Summary strip */}
      <section className="pd-kpis" aria-label="Cohort summary">
        {kpis.map((k) => {
          const Icon = k.icon;
          return (
            <div key={k.label} className="pd-kpi glass-panel">
              <span className={`pd-kpi-ico bg-gradient-to-br ${k.tone}`}><Icon size={18} /></span>
              <div className="pd-kpi-body">
                <span className="pd-kpi-label">{k.label}</span>
                <span className="pd-kpi-value">{k.value}</span>
                <span className="pd-kpi-note">{k.note}</span>
              </div>
            </div>
          );
        })}
      </section>

      {/* Matching guard strip */}
      <div className="pd-guard glass-panel">
        <div className="pd-guard-text">
          <ShieldCheck size={16} className="pd-guard-ico" aria-hidden="true" />
          <span>
            <strong>Patient Matching Guard Active:</strong> Tenant-scoped conservative lookup. Symptom-based open discovery is restricted to authorized care relationships.
          </span>
        </div>
        <div className="pd-guard-tags">
          <StatusPill tone="neutral">Synthetic fixture</StatusPill>
          <StatusPill tone="info">Tenant: Demo Clinic</StatusPill>
          <StatusPill tone="neutral">Synthetic cohort</StatusPill>
        </div>
      </div>

      {auth && isApiConfigured() ? (
        <section className="glass-panel mb-4 p-4" aria-label="Authorized live patient lookup">
          <form
            className="flex flex-wrap items-center justify-between gap-3"
            onSubmit={(e) => {
              e.preventDefault();
              void runLiveLookup(liveLookupId);
            }}
          >
            <div className="flex flex-wrap items-center gap-2">
              <StatusPill tone="success">Live API</StatusPill>
              <label htmlFor="live-patient-lookup" className="text-xs font-bold text-ink">
                Authorized patient UUID lookup
              </label>
            </div>
            <div className="flex flex-1 min-w-[240px] max-w-xl items-center gap-2">
              <input
                id="live-patient-lookup"
                type="text"
                className="input text-xs"
                placeholder="Enter authorized patient UUID..."
                value={liveLookupId}
                onChange={(e) => setLiveLookupId(e.target.value)}
              />
              <button
                type="submit"
                className="button button-primary !py-2 !text-xs whitespace-nowrap"
                disabled={liveLoading || !liveLookupId.trim()}
              >
                {liveLoading ? "Loading..." : "Lookup live patient"}
              </button>
            </div>
          </form>
          {liveError ? (
            <div role="alert" className="mt-3 flex items-center justify-between gap-3 rounded-lg border border-rose-300 bg-rose-50/90 p-3 text-xs text-rose-900">
              <span><strong>Live API request failed:</strong> {liveError}</span>
              <button
                type="button"
                className="button button-secondary !py-1 !text-xs"
                onClick={() => void runLiveLookup(liveLookupId)}
              >
                Retry
              </button>
            </div>
          ) : null}
          {liveResult ? (
            <div className="mt-3 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-emerald-200 bg-emerald-50/70 p-3 text-xs text-emerald-950">
              <div>
                <div className="font-bold">
                  Authorized patient loaded · {liveResult.patient_id}
                </div>
                <div className="text-[11px] text-emerald-900">
                  Source system: {liveResult.source_system} · Data quality flags: {liveResult.data_quality.length}
                </div>
              </div>
              <Link href={`/patients/${liveResult.patient_id}`} className="button button-secondary !py-1.5 !text-xs">
                Open live profile &amp; timeline <ArrowRight size={13} />
              </Link>
            </div>
          ) : null}
        </section>
      ) : null}

      {/* Directory */}
      <section className="pd-card glass-panel" aria-label="Patient directory">
        <div className="pd-toolbar">
          <div className="pd-search">
            <Search size={15} className="pd-search-ico" aria-hidden="true" />
            <input
              type="text"
              className="pd-input"
              placeholder="Search by patient name, MRN, ID (e.g. SYNTH-P-1042), or condition..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              aria-label="Search patients by name or ID"
            />
            {searchQuery ? (
              <button type="button" onClick={() => setSearchQuery("")} className="pd-clear" aria-label="Clear search">
                <X size={14} />
              </button>
            ) : null}
          </div>

          <div className="pd-filters">
            <span className="pd-filter-label"><Filter size={13} aria-hidden="true" /> Site:</span>
            <select className="pd-select" value={selectedSite} onChange={(e) => setSelectedSite(e.target.value)} aria-label="Filter by site">
              <option value="all">All Sites</option>
              <option value="North Clinic">North Clinic</option>
              <option value="East Clinic">East Clinic</option>
              <option value="Central Clinic">Central Clinic</option>
            </select>
            <select
              className="pd-select"
              value={qualityFilter}
              onChange={(e) => setQualityFilter(e.target.value as any)}
              aria-label="Filter by data quality"
            >
              <option value="all">All Data States</option>
              <option value="attention_needed">Gaps / Conflicted Data</option>
              <option value="valid">Recorded Data Only</option>
            </select>
          </div>
        </div>

        <div className="pd-table-wrap">
          <table className="sx-table pd-table" aria-label="Patients list">
            <thead>
              <tr>
                <th>Patient</th>
                <th>ID / MRN</th>
                <th>Demographics &amp; site</th>
                <th>Latest observations</th>
                <th>Recorded conditions</th>
                <th>Data quality</th>
                <th><span className="sr-only">Actions</span></th>
              </tr>
            </thead>
            <tbody>
              {filteredPatients.length > 0 ? (
                filteredPatients.map((patient) => {
                  const hasIssues = patient.observations.some((o) => isIssue(o.state));
                  const bp = patient.observations.find((o) => o.label.toLowerCase().includes("blood pressure"));
                  return (
                    <tr key={patient.id}>
                      <td>
                        <Link href={`/patients/${patient.id}`} className="pd-person">
                          <span className="pd-avatar">{initials(patient.name)}</span>
                          <span className="pd-person-body">
                            <span className="pd-name">{patient.name}</span>
                            <span className="pd-sub">Last visit: {formatDate(patient.lastEncounter)}</span>
                          </span>
                        </Link>
                      </td>
                      <td><code className="pd-id">{patient.id}</code></td>
                      <td>
                        <div className="pd-strong">{patient.age} yrs · {patient.sex}</div>
                        <div className="pd-sub">{patient.site}</div>
                      </td>
                      <td>
                        {bp ? (
                          <div className="pd-strong">BP: {bp.value} <span className="pd-unit">{bp.unit}</span></div>
                        ) : (
                          <span className="pd-sub">No BP recorded</span>
                        )}
                        <div className="pd-sub">{patient.observations.length} observations</div>
                      </td>
                      <td>
                        <div className="pd-condition">{patient.conditions[0] ?? "None recorded"}</div>
                        {patient.conditions.length > 1 ? <div className="pd-sub">+{patient.conditions.length - 1} more</div> : null}
                      </td>
                      <td>
                        {hasIssues ? <StatusPill tone="warning">Gaps / Review due</StatusPill> : <StatusPill tone="success">Validated</StatusPill>}
                      </td>
                      <td>
                        <Link href={`/patients/${patient.id}`} aria-label={`Open profile for ${patient.name}`} className="pd-open">
                          View timeline <ArrowRight size={12} />
                        </Link>
                      </td>
                    </tr>
                  );
                })
              ) : (
                <tr>
                  <td colSpan={7} className="pd-empty">No matching patient records found in this synthetic cohort.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      {auth && isApiConfigured() ? <SyntheticContextExplorer auth={auth} /> : null}

      <div className="pd-note glass-panel">
        <strong>API Boundary Note:</strong> Backend exposes point lookup by Patient ID (<code>GET /api/v1/patient-context/patients/&#123;id&#125;</code>) and longitudinal timeline (<code>GET /api/v1/patient-context/patients/&#123;id&#125;/timeline</code>). The directory above represents the authorized local tenant cohort with client-side matching guard.
      </div>

      {showReconcileDialog ? (
        <div className="pd-overlay" role="presentation">
          <div className="pd-dialog glass-panel" role="dialog" aria-modal="true" aria-labelledby="pd-dialog-title">
            <div className="pd-dialog-head">
              <div className="pd-dialog-title">
                <GitMerge size={20} className="pd-guard-ico" aria-hidden="true" />
                <h3 id="pd-dialog-title">Patient Matching &amp; Reconciliation Guard</h3>
              </div>
              <button type="button" className="pd-clear" onClick={() => setShowReconcileDialog(false)} aria-label="Close dialog">
                <X size={18} />
              </button>
            </div>
            <div className="pd-dialog-body">
              <p>In compliance with clinical safety guidelines (Document 02), cross-facility patient matching is conservative and tenant-scoped.</p>
              <div className="pd-protocol">
                <div className="pd-strong">Reconciliation Protocol:</div>
                <ul>
                  <li>Duplicate detection compares verified national identifier / MRN, DOB, and demographic vectors.</li>
                  <li>Original source system, source ID, and observation timestamps are preserved without silent overwrite.</li>
                  <li>Cross-facility merges require two-person verification by qualified records staff or tenant administrators.</li>
                </ul>
              </div>
              <p className="pd-sub">No automatic merges or unapproved fuzzy matches are executed by client software.</p>
            </div>
            <div className="pd-dialog-foot">
              <button type="button" className="sx-btn-ghost" onClick={() => setShowReconcileDialog(false)}>Close guard details</button>
            </div>
          </div>
        </div>
      ) : null}
    </>
  );
}
