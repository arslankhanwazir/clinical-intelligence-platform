"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import {
  AlertTriangle, ArrowRight, ArrowUpRight, CheckCircle2, Filter,
  GitMerge, Info, Search, ShieldCheck, UserCheck, Users, X
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { demoPatients } from "@/lib/demo-data";
import { formatDate, initials } from "@/lib/utils";

export function PatientDirectory() {
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedSite, setSelectedSite] = useState<string>("all");
  const [qualityFilter, setQualityFilter] = useState<"all" | "attention_needed" | "valid">("all");
  const [showReconcileDialog, setShowReconcileDialog] = useState(false);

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

      const hasAttention = p.observations.some(
        (o) => o.state === "Needs review" || o.state === "Conflicted" || o.state === "Stale"
      );
      const matchesQuality =
        qualityFilter === "all" ||
        (qualityFilter === "attention_needed" && hasAttention) ||
        (qualityFilter === "valid" && !hasAttention);

      return matchesQuery && matchesSite && matchesQuality;
    });
  }, [searchQuery, selectedSite, qualityFilter]);

  return (
    <>
      <PageHeading
        eyebrow="Patient context · directory & matching"
        title="Patients"
        description="Patient search with conservative matching guard. Displays verified synthetic records, longitudinal timelines, and source-attributed observations."
        action={
          <button
            className="button button-secondary"
            onClick={() => setShowReconcileDialog(true)}
          >
            <GitMerge size={14} /> Merge & Reconcile Guard
          </button>
        }
      />

      {/* Matching Guard and Architecture Notice */}
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-boundary bg-white p-3 text-xs shadow-xs">
        <div className="flex items-center gap-2 text-muted">
          <ShieldCheck size={16} className="text-teal" />
          <span>
            <strong>Patient Matching Guard Active:</strong> Tenant-scoped conservative lookup. Symptom-based open discovery is restricted to authorized care relationships.
          </span>
        </div>
        <div className="flex items-center gap-2">
          <StatusPill tone="info">Tenant: Demo Clinic</StatusPill>
          <StatusPill tone="neutral">Synthetic cohort</StatusPill>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <section className="panel mb-5">
        <div className="p-4 border-b border-slate-100 flex flex-wrap items-center justify-between gap-3">
          <div className="relative w-full max-w-md">
            <Search size={15} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-muted" />
            <input
              type="text"
              className="input pl-10 pr-8 text-xs"
              placeholder="Search by patient name, MRN, ID (e.g. SYNTH-P-1042), or condition..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              aria-label="Search patients by name or ID"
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
              <span className="font-semibold">Site:</span>
            </div>
            <select
              className="input !w-auto !py-1.5 !px-3 text-xs"
              value={selectedSite}
              onChange={(e) => setSelectedSite(e.target.value)}
              aria-label="Filter by site"
            >
              <option value="all">All Sites</option>
              <option value="North Clinic">North Clinic</option>
              <option value="East Clinic">East Clinic</option>
              <option value="Central Clinic">Central Clinic</option>
            </select>

            <select
              className="input !w-auto !py-1.5 !px-3 text-xs"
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

        {/* Patients Table */}
        <div className="table-wrap">
          <table className="data-table" aria-label="Patients list">
            <thead>
              <tr>
                <th>Patient Name</th>
                <th>Patient ID / MRN</th>
                <th>Demographics & Site</th>
                <th>Latest Observations</th>
                <th>Recorded Conditions</th>
                <th>Data Quality State</th>
                <th><span className="sr-only">Actions</span></th>
              </tr>
            </thead>
            <tbody>
              {filteredPatients.length > 0 ? (
                filteredPatients.map((patient) => {
                  const hasIssues = patient.observations.some(
                    (o) => o.state === "Needs review" || o.state === "Conflicted" || o.state === "Stale"
                  );
                  const bp = patient.observations.find((o) => o.label.toLowerCase().includes("blood pressure"));

                  return (
                    <tr key={patient.id}>
                      <td>
                        <Link href={`/patients/${patient.id}`} className="flex items-center gap-3 group">
                          <div className="avatar">{initials(patient.name)}</div>
                          <div>
                            <div className="font-extrabold text-ink group-hover:text-accent group-hover:underline">
                              {patient.name}
                            </div>
                            <div className="text-[10px] text-muted">
                              Last visit: {formatDate(patient.lastEncounter)}
                            </div>
                          </div>
                        </Link>
                      </td>
                      <td>
                        <code className="rounded bg-slate-100 px-2 py-0.5 font-mono text-[10px] text-ink font-semibold">
                          {patient.id}
                        </code>
                      </td>
                      <td>
                        <div className="text-xs text-ink">{patient.age} yrs · {patient.sex}</div>
                        <div className="text-[10px] text-muted">{patient.site}</div>
                      </td>
                      <td>
                        {bp ? (
                          <div className="text-xs font-bold text-ink">
                            BP: {bp.value} <span className="text-[10px] text-muted">{bp.unit}</span>
                          </div>
                        ) : (
                          <span className="text-xs text-muted">No BP recorded</span>
                        )}
                        <div className="text-[10px] text-muted">{patient.observations.length} observations</div>
                      </td>
                      <td>
                        <div className="max-w-[200px] truncate text-xs text-ink">
                          {patient.conditions[0] ?? "None recorded"}
                        </div>
                        {patient.conditions.length > 1 ? (
                          <div className="text-[10px] text-muted">+{patient.conditions.length - 1} more</div>
                        ) : null}
                      </td>
                      <td>
                        {hasIssues ? (
                          <StatusPill tone="warning">Gaps / Review due</StatusPill>
                        ) : (
                          <StatusPill tone="success">Validated</StatusPill>
                        )}
                      </td>
                      <td>
                        <Link
                          href={`/patients/${patient.id}`}
                          aria-label={`Open profile for ${patient.name}`}
                          className="button button-secondary !py-1 !px-2.5 text-xs"
                        >
                          View timeline <ArrowRight size={12} className="inline" />
                        </Link>
                      </td>
                    </tr>
                  );
                })
              ) : (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-xs text-muted">
                    No matching patient records found in this synthetic cohort.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      {/* Architecture Disclaimer */}
      <div className="rounded-xl border border-boundary bg-white/80 p-4 text-xs text-muted leading-relaxed">
        <strong>API Boundary Note:</strong> Backend exposes point lookup by Patient ID (<code className="font-mono text-ink">GET /api/v1/patient-context/patients/&#123;id&#125;</code>) and longitudinal timeline (<code className="font-mono text-ink">GET /api/v1/patient-context/patients/&#123;id&#125;/timeline</code>). The directory above represents the authorized local tenant cohort with client-side matching guard.
      </div>

      {/* Patient Merge & Reconciliation Guard Modal */}
      {showReconcileDialog ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4 backdrop-blur-xs">
          <div className="w-full max-w-lg rounded-2xl border border-boundary bg-white p-6 shadow-2xl">
            <div className="flex items-start justify-between gap-3 border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <GitMerge size={20} className="text-accent" />
                <h3 className="text-base font-extrabold text-ink">Patient Matching & Reconciliation Guard</h3>
              </div>
              <button
                type="button"
                className="rounded-lg p-1.5 text-muted hover:bg-slate-100"
                onClick={() => setShowReconcileDialog(false)}
              >
                <X size={18} />
              </button>
            </div>
            <div className="my-4 space-y-3 text-xs leading-relaxed text-slate-700">
              <p>
                In compliance with clinical safety guidelines (Document 02), cross-facility patient matching is conservative and tenant-scoped.
              </p>
              <div className="rounded-lg bg-slate-50 p-3 space-y-2">
                <div className="font-bold text-ink">Reconciliation Protocol:</div>
                <ul className="list-disc pl-4 space-y-1 text-muted text-[11px]">
                  <li>Duplicate detection compares verified national identifier / MRN, DOB, and demographic vectors.</li>
                  <li>Original source system, source ID, and observation timestamps are preserved without silent overwrite.</li>
                  <li>Cross-facility merges require two-person verification by qualified records staff or tenant administrators.</li>
                </ul>
              </div>
              <p className="text-[11px] text-muted">
                No automatic merges or unapproved fuzzy matches are executed by client software.
              </p>
            </div>
            <div className="flex justify-end pt-3 border-t border-slate-100">
              <button
                type="button"
                className="button button-secondary"
                onClick={() => setShowReconcileDialog(false)}
              >
                Close guard details
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </>
  );
}
