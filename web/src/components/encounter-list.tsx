"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { ArrowRight, ArrowUpRight, CalendarClock, Filter, Search, X } from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { demoEncounters, demoPatients } from "@/lib/demo-data";
import { formatDate, initials } from "@/lib/utils";

export function EncounterList() {
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedState, setSelectedState] = useState("all");

  const getPatient = (id: string) => demoPatients.find((patient) => patient.id === id);

  const draftCount = demoEncounters.filter((e) => e.state === "Draft ready for review").length;
  const missingCount = demoEncounters.filter((e) => e.state === "Missing information").length;
  const evidenceCount = demoEncounters.filter((e) => e.state === "Evidence check due").length;

  const filtered = useMemo(() => {
    return demoEncounters.filter((item) => {
      const patient = getPatient(item.patientId);
      const q = searchQuery.trim().toLowerCase();
      const matchesQ =
        !q ||
        item.id.toLowerCase().includes(q) ||
        (patient?.name.toLowerCase().includes(q) ?? false) ||
        item.type.toLowerCase().includes(q) ||
        item.owner.toLowerCase().includes(q);

      const matchesState = selectedState === "all" || item.state === selectedState;
      return matchesQ && matchesState;
    });
  }, [searchQuery, selectedState]);

  return (
    <>
      <PageHeading
        eyebrow="Synthetic encounters · clinical schedule"
        title="Encounters"
        description="Clinical encounter workspaces used to demonstrate patient context, deterministic rule gating, evidence retrieval, and human review."
        action={
          <StatusPill tone="info">{demoEncounters.length} demo encounters</StatusPill>
        }
      />

      {/* Dynamic Metric Cards */}
      <div className="mb-4 grid grid-cols-1 gap-3 sm:grid-cols-3">
        <div className="panel px-4 py-3">
          <div className="data-label">Draft Ready For Review</div>
          <div className="mt-1 text-2xl font-extrabold text-ink">{draftCount.toString().padStart(2, "0")}</div>
          <div className="text-[10px] text-muted">Awaiting clinician evaluation</div>
        </div>
        <div className="panel px-4 py-3">
          <div className="data-label">Missing / Flagged Context</div>
          <div className="mt-1 text-2xl font-extrabold text-caution">{missingCount.toString().padStart(2, "0")}</div>
          <div className="text-[10px] text-muted">Required observations unrecorded</div>
        </div>
        <div className="panel px-4 py-3">
          <div className="data-label">Evidence Check Due</div>
          <div className="mt-1 text-2xl font-extrabold text-accent">{evidenceCount.toString().padStart(2, "0")}</div>
          <div className="text-[10px] text-muted">Source freshness verification</div>
        </div>
      </div>

      <section className="panel mb-5">
        <div className="p-4 border-b border-slate-100 flex flex-wrap items-center justify-between gap-3">
          <div className="relative w-full max-w-md">
            <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
            <input
              type="text"
              className="input pl-9 text-xs"
              placeholder="Search by encounter ID, patient name, type, or clinician..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              aria-label="Search encounters"
            />
            {searchQuery ? (
              <button
                type="button"
                onClick={() => setSearchQuery("")}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-muted hover:text-ink"
              >
                <X size={13} />
              </button>
            ) : null}
          </div>

          <div className="flex items-center gap-1.5 text-xs">
            <Filter size={13} className="text-muted" />
            <span className="font-semibold text-muted">State:</span>
            <select
              className="input !w-auto !py-1.5 !px-2.5 text-xs"
              value={selectedState}
              onChange={(e) => setSelectedState(e.target.value)}
              aria-label="Filter encounters by workflow state"
            >
              <option value="all">All States</option>
              <option value="Draft ready for review">Draft ready for review</option>
              <option value="Missing information">Missing information</option>
              <option value="Evidence check due">Evidence check due</option>
            </select>
          </div>
        </div>

        <div className="table-wrap">
          <table className="data-table" aria-label="Encounters table">
            <thead>
              <tr>
                <th>Encounter</th>
                <th>Patient</th>
                <th>Type</th>
                <th>Owner</th>
                <th>Workflow State</th>
                <th>Next Action</th>
                <th><span className="sr-only">Actions</span></th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((item) => {
                const patient = getPatient(item.patientId);
                return (
                  <tr key={item.id}>
                    <td>
                      <Link href={`/encounters/${item.id}`} className="font-mono text-xs font-bold text-accent hover:underline">
                        {item.id}
                      </Link>
                      <div className="text-[10px] text-muted">{formatDate(item.date)}</div>
                    </td>
                    <td>
                      <div className="flex items-center gap-2.5">
                        <div className="avatar !h-8 !w-8">{initials(patient?.name ?? "Demo")}</div>
                        <div>
                          <div className="text-xs font-extrabold text-ink">{patient?.name ?? "Unknown synthetic record"}</div>
                          <div className="font-mono text-[9px] text-muted">{item.patientId}</div>
                        </div>
                      </div>
                    </td>
                    <td className="text-xs text-ink">{item.type}</td>
                    <td className="text-xs text-ink">{item.owner}</td>
                    <td>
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
                    </td>
                    <td className="max-w-[200px] text-[11px] text-muted">{item.nextAction}</td>
                    <td>
                      <Link
                        href={`/encounters/${item.id}`}
                        aria-label={`Open encounter ${item.id}`}
                        className="button button-secondary !py-1 !px-2.5 text-xs"
                      >
                        Open workspace <ArrowRight size={12} className="inline" />
                      </Link>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      <div className="rounded-xl border border-slate-200 bg-white/70 p-3.5 text-[11px] text-muted leading-relaxed">
        <strong>Context Resolution:</strong> Clicking any encounter above resolves the exact patient record and associated observations, preventing default-first-patient mismatches.
      </div>
    </>
  );
}
