"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import {
  AlertTriangle, ArrowRight, Ban, CheckCircle2, ChevronRight,
  ClipboardCheck, Clock3, Filter, LockKeyhole, Search, ShieldAlert,
  UserCheck, X
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { demoEncounters, demoPatients, WorkflowState } from "@/lib/demo-data";
import { formatDate } from "@/lib/utils";

export function ReviewQueue() {
  const [selectedState, setSelectedState] = useState<string>("all");
  const [selectedOwner, setSelectedOwner] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState<string>("");

  // Dynamically computed metrics from real dataset
  const readyCount = demoEncounters.filter((e) => e.state === "Draft ready for review").length;
  const missingCount = demoEncounters.filter((e) => e.state === "Missing information").length;
  const evidenceDueCount = demoEncounters.filter((e) => e.state === "Evidence check due").length;

  const filteredEncounters = useMemo(() => {
    return demoEncounters.filter((item) => {
      const patient = demoPatients.find((p) => p.id === item.patientId);
      const q = searchQuery.trim().toLowerCase();

      const matchesQuery =
        !q ||
        item.id.toLowerCase().includes(q) ||
        (patient?.name.toLowerCase().includes(q) ?? false) ||
        item.nextAction.toLowerCase().includes(q) ||
        item.owner.toLowerCase().includes(q);

      const matchesState = selectedState === "all" || item.state === selectedState;
      const matchesOwner = selectedOwner === "all" || item.owner.includes(selectedOwner);

      return matchesQuery && matchesState && matchesOwner;
    });
  }, [searchQuery, selectedState, selectedOwner]);

  return (
    <>
      <PageHeading
        eyebrow="Human oversight · clinical review gate"
        title="Review Queue"
        description="Encounters requiring clinician review, evidence verification, or missing observation follow-up. Filtered by clinician and reason."
        action={
          <div className="flex items-center gap-2">
            <StatusPill tone="warning">Individual review mandatory</StatusPill>
          </div>
        }
      />

      {/* Dynamic Summary Metric Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="panel p-4">
          <div className="data-label">Ready for Review</div>
          <div className="metric-value mt-1 text-2xl font-extrabold text-ink">
            {readyCount.toString().padStart(2, "0")}
          </div>
          <div className="metric-note mt-1">Grounded evidence drafts awaiting clinician sign-off</div>
        </div>

        <div className="panel p-4">
          <div className="data-label">Missing / Incomplete Context</div>
          <div className="metric-value mt-1 text-2xl font-extrabold text-caution">
            {missingCount.toString().padStart(2, "0")}
          </div>
          <div className="metric-note mt-1">Gating active · No automated extrapolation allowed</div>
        </div>

        <div className="panel p-4">
          <div className="data-label">Evidence Verification Due</div>
          <div className="metric-value mt-1 text-2xl font-extrabold text-accent">
            {evidenceDueCount.toString().padStart(2, "0")}
          </div>
          <div className="metric-note mt-1">Source version or freshness check required</div>
        </div>
      </div>

      {/* Safety Policy Notice: Bulk Approvals Disabled */}
      <div className="my-4 flex items-start gap-2.5 rounded-xl border border-[#e1e7ef] bg-white p-3.5 text-xs shadow-xs">
        <Ban size={16} className="mt-0.5 shrink-0 text-caution" />
        <div className="leading-relaxed text-slate-700">
          <strong className="text-ink">Bulk Approval Policy:</strong> Bulk approvals and automated chart sign-offs are strictly disabled. Each encounter must be independently reviewed by a qualified clinician with verified access to the patient record and evidence ledger. Review interactions in this demo update local browser state only; no EHR write-back is executed.
        </div>
      </div>

      {/* Filter and Search Bar */}
      <section className="panel" aria-labelledby="queue-table-heading">
        <div className="panel-header flex-wrap border-b border-slate-100">
          <div>
            <h2 id="queue-table-heading" className="panel-title">Pending Clinical Tasks</h2>
            <p className="panel-subtitle">
              {filteredEncounters.length} {filteredEncounters.length === 1 ? "task" : "tasks"} matching current filters
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            {/* Quick Search */}
            <div className="relative w-full sm:w-60">
              <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
              <input
                type="text"
                className="input pl-9 text-xs"
                placeholder="Search queue..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                aria-label="Search review queue"
              />
              {searchQuery ? (
                <button
                  type="button"
                  onClick={() => setSearchQuery("")}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 text-muted hover:text-ink"
                  aria-label="Clear filter search"
                >
                  <X size={13} />
                </button>
              ) : null}
            </div>

            {/* State Filter */}
            <div className="flex items-center gap-1.5 text-xs">
              <Filter size={13} className="text-muted" />
              <select
                className="input !w-auto !py-1.5 !px-2.5 text-xs"
                value={selectedState}
                onChange={(e) => setSelectedState(e.target.value)}
                aria-label="Filter queue by workflow state"
              >
                <option value="all">All States</option>
                <option value="Draft ready for review">Draft ready for review</option>
                <option value="Missing information">Missing information</option>
                <option value="Evidence check due">Evidence check due</option>
              </select>
            </div>

            {/* Clinician Filter */}
            <select
              className="input !w-auto !py-1.5 !px-2.5 text-xs"
              value={selectedOwner}
              onChange={(e) => setSelectedOwner(e.target.value)}
              aria-label="Filter queue by clinician"
            >
              <option value="all">All Clinicians</option>
              <option value="Dr. Demo Clinician">Dr. Demo Clinician</option>
              <option value="Dr. Sarah Khan">Dr. Sarah Khan</option>
              <option value="Dr. Bilal Ahmed">Dr. Bilal Ahmed</option>
            </select>
          </div>
        </div>

        {/* Task List */}
        <div className="panel-body divide-y divide-slate-100 p-0">
          {filteredEncounters.length > 0 ? (
            filteredEncounters.map((item) => {
              const patient = demoPatients.find((p) => p.id === item.patientId);
              return (
                <div
                  key={item.id}
                  className="flex flex-wrap items-center justify-between gap-4 p-4 hover:bg-slate-50 transition"
                >
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-bold text-accent">{item.id}</span>
                      <StatusPill
                        tone={
                          item.state === "Draft ready for review"
                            ? "info"
                            : item.state === "Missing information"
                            ? "warning"
                            : "neutral"
                        }
                      >
                        {item.state}
                      </StatusPill>
                      <span className="text-[10px] text-muted">
                        Date: {formatDate(item.date)}
                      </span>
                    </div>

                    <div className="mt-1.5 text-sm font-extrabold text-ink">
                      {patient?.name ?? "Synthetic patient"}{" "}
                      <span className="font-mono text-[10px] text-muted font-normal">
                        ({item.patientId})
                      </span>
                    </div>

                    <div className="mt-1 text-xs text-muted flex flex-wrap items-center gap-3">
                      <span>Reason: <strong className="text-ink">{item.nextAction}</strong></span>
                      <span>·</span>
                      <span>Assigned to: <strong className="text-ink">{item.owner}</strong></span>
                      <span>·</span>
                      <span>Site: {patient?.site ?? "Demo Site"}</span>
                    </div>
                  </div>

                  <div className="flex items-center gap-3">
                    <span className="hidden items-center gap-1 text-[11px] text-muted sm:flex">
                      <Clock3 size={13} /> {item.ageLabel}
                    </span>
                    <Link
                      href={`/encounters/${item.id}`}
                      className="button button-primary !py-2 !px-3.5 text-xs"
                      aria-label={`Open review for ${item.id}`}
                    >
                      Open review workspace <ArrowRight size={13} />
                    </Link>
                  </div>
                </div>
              );
            })
          ) : (
            <div className="py-12 text-center text-xs text-muted">
              No review tasks match the selected filters.
            </div>
          )}
        </div>
      </section>

      {/* Audit & Legal Note */}
      <div className="mt-4 rounded-xl border border-slate-200 bg-white/70 p-3.5 text-[11px] text-muted leading-relaxed">
        <strong>Attestation Requirement:</strong> Clinician review actions record reviewer identity, timestamp, decision rationale, and artifact hash in the tamper-evident audit ledger.
      </div>
    </>
  );
}
