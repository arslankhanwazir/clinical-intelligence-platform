"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { ArrowRight, Clock3, Filter, FileSearch, Search, ShieldAlert, X, CalendarClock } from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { demoEncounters, demoPatients } from "@/lib/demo-data";
import { formatDate, initials } from "@/lib/utils";

const STATE_ORDER = ["Draft ready for review", "Missing information", "Evidence check due"] as const;

const stateTone = (state: string) =>
  state === "Draft ready for review" ? "info" : state === "Missing information" ? "warning" : "neutral";

const stateBar = (state: string) =>
  state === "Draft ready for review" ? "#4F6BFF" : state === "Missing information" ? "#F5A623" : "#A06BFF";

export function EncounterList() {
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedState, setSelectedState] = useState("all");

  const getPatient = (id: string) => demoPatients.find((patient) => patient.id === id);

  const draftCount = demoEncounters.filter((e) => e.state === "Draft ready for review").length;
  const missingCount = demoEncounters.filter((e) => e.state === "Missing information").length;
  const evidenceCount = demoEncounters.filter((e) => e.state === "Evidence check due").length;
  const total = demoEncounters.length;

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

  const cards = [
    { label: "Draft ready for review", value: draftCount, note: "Awaiting clinician evaluation", icon: FileSearch, tone: "from-[#7CD6FF] to-[#3B6BFF]" },
    { label: "Missing / flagged context", value: missingCount, note: "Required observations unrecorded", icon: ShieldAlert, tone: "from-[#FFD58A] to-[#F5A623]" },
    { label: "Evidence check due", value: evidenceCount, note: "Source freshness verification", icon: Clock3, tone: "from-[#C9B6FF] to-[#7A55FF]" }
  ];

  return (
    <>
      <PageHeading
        eyebrow="Synthetic encounters · clinical schedule"
        title="Encounters"
        description="Clinical encounter workspaces used to demonstrate patient context, deterministic rule gating, evidence retrieval, and human review."
        action={
          <div className="flex flex-wrap items-center gap-2">
            <StatusPill tone="neutral">Synthetic fixture</StatusPill>
            <StatusPill tone="info">{total} demo encounters</StatusPill>
          </div>
        }
      />

      {/* Summary cards */}
      <section className="el-kpis" aria-label="Encounter summary">
        {cards.map((c) => {
          const Icon = c.icon;
          return (
            <div key={c.label} className="el-kpi glass-panel">
              <span className={`el-kpi-ico bg-gradient-to-br ${c.tone}`}><Icon size={18} /></span>
              <div className="el-kpi-body">
                <span className="el-kpi-label">{c.label}</span>
                <span className="el-kpi-value">{c.value.toString().padStart(2, "0")}</span>
                <span className="el-kpi-note">{c.note}</span>
              </div>
            </div>
          );
        })}
      </section>

      {/* Workflow mix — proportional to the same encounter states as the table */}
      <section className="el-mix glass-panel" aria-label="Workflow state mix">
        <div className="el-mix-head">
          <span className="el-mix-title"><CalendarClock size={15} /> Workflow mix</span>
          <span className="el-mix-total">{total} encounters</span>
        </div>
        <div className="el-mix-bar" role="img" aria-label={`Draft ${draftCount}, missing ${missingCount}, evidence check ${evidenceCount} of ${total}`}>
          {STATE_ORDER.map((s) => {
            const n = demoEncounters.filter((e) => e.state === s).length;
            if (n === 0 || total === 0) return null;
            return <span key={s} className="el-mix-seg" style={{ width: `${(n / total) * 100}%`, background: stateBar(s) }} />;
          })}
        </div>
        <div className="el-mix-legend">
          {STATE_ORDER.map((s) => (
            <span key={s}><i style={{ background: stateBar(s) }} />{s}</span>
          ))}
        </div>
      </section>

      <section className="el-card glass-panel" aria-label="Encounter schedule">
        <div className="el-toolbar">
          <div className="el-search">
            <Search size={14} className="el-search-ico" aria-hidden="true" />
            <input
              type="text"
              className="el-input"
              placeholder="Search by encounter ID, patient name, type, or clinician..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              aria-label="Search encounters"
            />
            {searchQuery ? (
              <button type="button" onClick={() => setSearchQuery("")} className="el-clear" aria-label="Clear encounter search">
                <X size={13} />
              </button>
            ) : null}
          </div>

          <div className="el-filters">
            <Filter size={13} aria-hidden="true" />
            <span className="el-filter-label">State:</span>
            <select className="el-select" value={selectedState} onChange={(e) => setSelectedState(e.target.value)} aria-label="Filter encounters by workflow state">
              <option value="all">All States</option>
              <option value="Draft ready for review">Draft ready for review</option>
              <option value="Missing information">Missing information</option>
              <option value="Evidence check due">Evidence check due</option>
            </select>
          </div>
        </div>

        <div className="el-table-wrap">
          <table className="sx-table el-table" aria-label="Encounters table">
            <thead>
              <tr>
                <th>Encounter</th>
                <th>Patient</th>
                <th>Type</th>
                <th>Owner</th>
                <th>Workflow state</th>
                <th>Next action</th>
                <th><span className="sr-only">Actions</span></th>
              </tr>
            </thead>
            <tbody>
              {filtered.length > 0 ? (
                filtered.map((item) => {
                  const patient = getPatient(item.patientId);
                  return (
                    <tr key={item.id}>
                      <td>
                        <Link href={`/encounters/${item.id}`} className="el-id">{item.id}</Link>
                        <div className="el-sub">{formatDate(item.date)}</div>
                      </td>
                      <td>
                        <div className="el-person">
                          <span className="el-avatar">{initials(patient?.name ?? "Demo")}</span>
                          <div>
                            <div className="el-name">{patient?.name ?? "Unknown synthetic record"}</div>
                            <div className="el-mono">{item.patientId}</div>
                          </div>
                        </div>
                      </td>
                      <td className="el-strong">{item.type}</td>
                      <td className="el-strong">{item.owner}</td>
                      <td><StatusPill tone={stateTone(item.state)}>{item.state}</StatusPill></td>
                      <td className="el-next">{item.nextAction}</td>
                      <td>
                        <Link href={`/encounters/${item.id}`} aria-label={`Open encounter ${item.id}`} className="el-open">
                          Open workspace <ArrowRight size={12} />
                        </Link>
                      </td>
                    </tr>
                  );
                })
              ) : (
                <tr>
                  <td colSpan={7} className="el-empty">No encounters match these filters.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      <div className="el-note glass-panel">
        <strong>Context Resolution:</strong> Clicking any encounter above resolves the exact patient record and associated observations, preventing default-first-patient mismatches.
      </div>
    </>
  );
}
