"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import { ArrowRight, Ban, Clock3, Filter, Search, X, ShieldCheck, CalendarClock, FileSearch } from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { demoEncounters, demoPatients } from "@/lib/demo-data";
import { formatDate } from "@/lib/utils";

// Review pipeline: where each task currently sits (derived from its workflow state).
const STAGES = ["Facts", "Data check", "Rules", "Evidence", "Draft", "Clinician"] as const;
const stageFor = (state: string) =>
  state === "Missing information" ? 1 : state === "Evidence check due" ? 3 : 5;
const accentFor = (state: string) =>
  state === "Draft ready for review" ? "#4F6BFF" : state === "Missing information" ? "#F5A623" : "#A06BFF";

export function ReviewQueue() {
  const [selectedState, setSelectedState] = useState<string>("all");
  const [selectedOwner, setSelectedOwner] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const reduceMotion = useReducedMotion();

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

  const kpis = [
    { label: "Ready for Review", value: readyCount, note: "Grounded evidence drafts awaiting clinician sign-off", icon: ShieldCheck, tone: "from-[#7CD6FF] to-[#3B6BFF]" },
    { label: "Missing / Incomplete Context", value: missingCount, note: "Gating active · No automated extrapolation allowed", icon: Clock3, tone: "from-[#FFD58A] to-[#F5A623]" },
    { label: "Evidence Verification Due", value: evidenceDueCount, note: "Source version or freshness check required", icon: FileSearch, tone: "from-[#C9B6FF] to-[#7A55FF]" }
  ];

  return (
    <>
      <PageHeading
        eyebrow="Human oversight · clinical review gate"
        title="Review Queue"
        description="Encounters requiring clinician review, evidence verification, or missing observation follow-up. Filtered by clinician and reason."
        action={
          <div className="flex flex-wrap items-center gap-2">
            <StatusPill tone="neutral">Synthetic fixture</StatusPill>
            <StatusPill tone="warning">Individual review mandatory</StatusPill>
          </div>
        }
      />

      <section className="rq-kpis" aria-label="Review summary">
        {kpis.map((k, i) => {
          const Icon = k.icon;
          return (
            <div key={k.label} className="rq-kpi glass-panel" style={{ animationDelay: `${i * 0.07}s` }}>
              <span className={`rq-kpi-ico bg-gradient-to-br ${k.tone}`}><Icon size={18} /></span>
              <div className="rq-kpi-body">
                <span className="rq-kpi-label data-label">{k.label}</span>
                <span className="rq-kpi-value">{k.value.toString().padStart(2, "0")}</span>
                <span className="rq-kpi-note">{k.note}</span>
              </div>
            </div>
          );
        })}
      </section>

      <div className="rq-policy glass-panel">
        <Ban size={16} className="rq-policy-ico" aria-hidden="true" />
        <div>
          <strong>Bulk Approval Policy:</strong> Bulk approvals and automated chart sign-offs are strictly disabled. Each encounter must be independently reviewed by a qualified clinician with verified access to the patient record and evidence ledger. Review interactions in this demo update local browser state only; no EHR write-back is executed.
        </div>
      </div>

      <section className="rq-card glass-panel" aria-labelledby="queue-table-heading">
        <div className="rq-head">
          <div>
            <h2 id="queue-table-heading" className="rq-title"><CalendarClock size={16} /> Pending Clinical Tasks</h2>
            <p className="rq-sub">{filteredEncounters.length} {filteredEncounters.length === 1 ? "task" : "tasks"} matching current filters</p>
          </div>
          <div className="rq-filters">
            <div className="rq-search">
              <Search size={14} className="rq-search-ico" aria-hidden="true" />
              <input
                type="text"
                className="rq-input"
                placeholder="Search queue..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                aria-label="Search review queue"
              />
              {searchQuery ? (
                <button type="button" onClick={() => setSearchQuery("")} className="rq-clear" aria-label="Clear filter search">
                  <X size={13} />
                </button>
              ) : null}
            </div>
            <div className="rq-chips" role="group" aria-label="Quick state filter">
              {[
                { value: "all", label: "All" },
                { value: "Draft ready for review", label: "Ready" },
                { value: "Missing information", label: "Missing" },
                { value: "Evidence check due", label: "Evidence" }
              ].map((c) => {
                const on = selectedState === c.value;
                return (
                  <button
                    key={c.value}
                    type="button"
                    className={`rq-chip${on ? " is-on" : ""}`}
                    aria-pressed={on}
                    onClick={() => setSelectedState(c.value)}
                  >
                    {on ? (
                      <motion.span
                        layoutId="rq-chip-pill"
                        className="rq-chip-pill"
                        aria-hidden="true"
                        transition={reduceMotion ? { duration: 0 } : { type: "spring", stiffness: 480, damping: 38 }}
                      />
                    ) : null}
                    <span className="rq-chip-label">{c.label}</span>
                  </button>
                );
              })}
            </div>
            <div className="rq-filter-group">
              <Filter size={13} aria-hidden="true" />
              <select className="rq-select" value={selectedState} onChange={(e) => setSelectedState(e.target.value)} aria-label="Filter queue by workflow state">
                <option value="all">All States</option>
                <option value="Draft ready for review">Draft ready for review</option>
                <option value="Missing information">Missing information</option>
                <option value="Evidence check due">Evidence check due</option>
              </select>
              <select className="rq-select" value={selectedOwner} onChange={(e) => setSelectedOwner(e.target.value)} aria-label="Filter queue by clinician">
                <option value="all">All Clinicians</option>
                <option value="Dr. Demo Clinician">Dr. Demo Clinician</option>
                <option value="Dr. Sarah Khan">Dr. Sarah Khan</option>
                <option value="Dr. Bilal Ahmed">Dr. Bilal Ahmed</option>
              </select>
            </div>
          </div>
        </div>

        <ul className="rq-list">
          {filteredEncounters.length > 0 ? (
            filteredEncounters.map((item, index) => {
              const patient = demoPatients.find((p) => p.id === item.patientId);
              const stage = stageFor(item.state);
              return (
                <li key={item.id} className="rq-task" style={{ ["--accent" as string]: accentFor(item.state), animationDelay: `${0.08 + index * 0.07}s` }}>
                  <span className="rq-accent" aria-hidden="true" />
                  <div className="rq-main">
                    <div className="rq-top">
                      <span className="rq-id">{item.id}</span>
                      <StatusPill tone={item.state === "Draft ready for review" ? "info" : item.state === "Missing information" ? "warning" : "neutral"}>
                        {item.state}
                      </StatusPill>
                      <span className="rq-date">Date: {formatDate(item.date)}</span>
                    </div>
                    <div className="rq-patient">
                      {patient?.name ?? "Synthetic patient"}{" "}
                      <span className="rq-pid">({item.patientId})</span>
                    </div>
                    <div className="rq-meta">
                      <span>Reason: <strong>{item.nextAction}</strong></span>
                      <span>·</span>
                      <span>Assigned to: <strong>{item.owner}</strong></span>
                      <span>·</span>
                      <span>Site: {patient?.site ?? "Demo Site"}</span>
                    </div>
                    <ol className="rq-stages" aria-label={`Review pipeline for ${item.id}: stage ${stage + 1} of ${STAGES.length}`}>
                      {STAGES.map((s, si) => (
                        <li key={s} className={si < stage ? "is-done" : si === stage ? "is-current" : "is-todo"}>
                          <span className="rq-dot" />
                          <span className="rq-stage-label">{s}</span>
                        </li>
                      ))}
                    </ol>
                  </div>
                  <div className="rq-side">
                    <span className="rq-age"><Clock3 size={13} /> {item.ageLabel}</span>
                    <Link href={`/encounters/${item.id}`} className="rq-open" aria-label={`Open review for ${item.id}`}>
                      Open review workspace <ArrowRight size={13} />
                    </Link>
                  </div>
                </li>
              );
            })
          ) : (
            <li className="rq-empty">No review tasks match the selected filters.</li>
          )}
        </ul>
      </section>

      <div className="rq-note glass-panel">
        <strong>Attestation Requirement:</strong> Clinician review actions record reviewer identity, timestamp, decision rationale, and artifact hash in the tamper-evident audit ledger.
      </div>
    </>
  );
}
