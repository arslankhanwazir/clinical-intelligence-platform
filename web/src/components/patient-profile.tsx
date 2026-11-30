"use client";

import Link from "next/link";
import { useState } from "react";
import {
  AlertTriangle, ArrowLeft, ArrowRight, CalendarClock, Clock3,
  FileText, HeartPulse, Info, Pill, PlusCircle, ShieldAlert,
  ShieldCheck, UserCheck
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { demoEncounters, demoPatients } from "@/lib/demo-data";
import { formatDate, initials } from "@/lib/utils";

export function PatientProfile({ patientId }: { patientId: string }) {
  const patient = demoPatients.find((item) => item.id === patientId);
  const relatedEncounters = demoEncounters.filter((e) => e.patientId === patientId);

  if (!patient) {
    return (
      <div className="panel p-8 text-center max-w-lg mx-auto mt-10">
        <ShieldAlert size={36} className="mx-auto text-caution mb-3" />
        <h2 className="text-base font-extrabold text-ink">Synthetic Patient Not Found</h2>
        <p className="mt-2 text-xs text-muted leading-relaxed">
          The requested synthetic patient identifier <code className="font-mono text-ink font-bold">{patientId}</code> does not exist in this tenant’s synthetic cohort.
        </p>
        <div className="mt-5">
          <Link href="/patients" className="button button-primary">
            <ArrowLeft size={14} /> Return to patient directory
          </Link>
        </div>
      </div>
    );
  }

  return (
    <>
      <PageHeading
        eyebrow="Patient workspace · longitudinal timeline"
        title={patient.name}
        description={`Synthetic clinical profile · ${patient.id} · ${patient.age} years old · ${patient.sex} · ${patient.site}`}
        action={
          <div className="flex items-center gap-2">
            <Link href="/patients" className="button button-secondary">
              <ArrowLeft size={14} /> Patient list
            </Link>
            {relatedEncounters[0] ? (
              <Link href={`/encounters/${relatedEncounters[0].id}`} className="button button-primary">
                Open active encounter <ArrowRight size={14} />
              </Link>
            ) : null}
          </div>
        }
      />

      <div className="grid grid-cols-1 gap-5 xl:grid-cols-[1fr_1.85fr]">
        
        {/* Left Column: Demographics, History, Medicines */}
        <div className="space-y-5">
          <section className="panel" aria-labelledby="patient-identity-heading">
            <div className="panel-body !pt-5">
              <div className="flex items-center gap-3.5">
                <div className="grid h-14 w-14 place-items-center rounded-2xl bg-[#eaf0ff] text-lg font-extrabold text-[#315fc6]">
                  {initials(patient.name)}
                </div>
                <div>
                  <h2 id="patient-identity-heading" className="text-base font-extrabold text-ink">{patient.name}</h2>
                  <div className="font-mono text-xs text-muted">{patient.id}</div>
                  <div className="mt-1 flex items-center gap-2">
                    <StatusPill tone="info">Synthetic record</StatusPill>
                    <StatusPill tone="neutral">Tenant: Demo Clinic</StatusPill>
                  </div>
                </div>
              </div>

              <div className="mt-5 grid grid-cols-2 gap-3">
                <div className="rounded-lg bg-slate-50 p-3">
                  <div className="data-label">Age</div>
                  <div className="data-value mt-1">{patient.age} years</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3">
                  <div className="data-label">Sex</div>
                  <div className="data-value mt-1">{patient.sex}</div>
                </div>
                <div className="col-span-2 rounded-lg bg-slate-50 p-3">
                  <div className="data-label">Registered Facility</div>
                  <div className="data-value mt-1">{patient.site}</div>
                </div>
              </div>

              <div className="mt-4 flex items-center gap-2 text-[10px] text-muted">
                <CalendarClock size={13} /> Last activity recorded on {formatDate(patient.lastEncounter)}
              </div>
            </div>
          </section>

          {/* Recorded History */}
          <section className="panel" aria-labelledby="conditions-heading">
            <div className="panel-header">
              <div>
                <h3 id="conditions-heading" className="panel-title">Recorded Conditions</h3>
                <p className="panel-subtitle">Source-attributed diagnosis labels</p>
              </div>
              <HeartPulse size={16} className="text-muted" />
            </div>
            <div className="panel-body space-y-2">
              {patient.conditions.map((item) => (
                <div key={item} className="rounded-lg border border-slate-100 bg-white px-3 py-2 text-xs font-semibold text-ink">
                  {item}
                </div>
              ))}
              <div className="text-[10px] leading-relaxed text-muted pt-1">
                Labels are normalized from synthetic intake records; not autonomous diagnostic classifications.
              </div>
            </div>
          </section>

          {/* Medicines & Allergies */}
          <section className="panel" aria-labelledby="meds-allergies-heading">
            <div className="panel-header">
              <h3 id="meds-allergies-heading" className="panel-title">Medicines & Allergies</h3>
              <Pill size={16} className="text-muted" />
            </div>
            <div className="panel-body space-y-3">
              <div>
                <span className="data-label">Active Medicines</span>
                <div className="mt-1.5 space-y-1.5">
                  {patient.medicines.map((item) => (
                    <div key={item} className="rounded-md bg-slate-50 p-2 text-xs text-ink font-medium">
                      {item}
                    </div>
                  ))}
                </div>
              </div>

              <div className="divider" />

              <div>
                <span className="data-label">Documented Allergies</span>
                <div className="mt-1.5 space-y-1.5">
                  {patient.allergies.map((item) => (
                    <div key={item} className="rounded-md bg-slate-50 p-2 text-xs text-ink font-medium">
                      {item}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </section>

          {/* Associated Encounters */}
          {relatedEncounters.length > 0 ? (
            <section className="panel" aria-labelledby="associated-encounters-heading">
              <div className="panel-header">
                <div>
                  <h3 id="associated-encounters-heading" className="panel-title">Associated Encounters</h3>
                  <p className="panel-subtitle">Direct workspaces for this patient</p>
                </div>
                <CalendarClock size={16} className="text-muted" />
              </div>
              <div className="panel-body space-y-2">
                {relatedEncounters.map((enc) => (
                  <Link
                    key={enc.id}
                    href={`/encounters/${enc.id}`}
                    className="flex items-center justify-between rounded-lg border border-slate-100 p-2.5 hover:bg-slate-50 transition"
                  >
                    <div>
                      <div className="font-mono text-xs font-bold text-accent">{enc.id}</div>
                      <div className="text-[10px] text-muted">{enc.type} · {enc.date}</div>
                    </div>
                    <StatusPill tone={enc.state === "Draft ready for review" ? "info" : "warning"}>
                      {enc.state}
                    </StatusPill>
                  </Link>
                ))}
              </div>
            </section>
          ) : null}
        </div>

        {/* Right Column: Observations & Longitudinal Timeline */}
        <div className="space-y-5">
          
          {/* Observations Table */}
          <section className="panel" aria-labelledby="observations-heading">
            <div className="panel-header">
              <div>
                <h3 id="observations-heading" className="panel-title">Clinical Observations</h3>
                <p className="panel-subtitle">Observation value, timestamp, source provenance & quality state</p>
              </div>
              <StatusPill tone="info">Source-attributed</StatusPill>
            </div>
            <div className="table-wrap">
              <table className="data-table" aria-label="Clinical observations table">
                <thead>
                  <tr>
                    <th>Observation</th>
                    <th>Value & Unit</th>
                    <th>Recorded At</th>
                    <th>Source Attribution</th>
                    <th>Quality State</th>
                  </tr>
                </thead>
                <tbody>
                  {patient.observations.map((item) => (
                    <tr key={item.label}>
                      <td className="font-bold text-ink">{item.label}</td>
                      <td>
                        <span className="font-extrabold tabular-nums text-ink">{item.value}</span>{" "}
                        {item.unit ? <span className="text-[10px] text-muted font-semibold">{item.unit}</span> : null}
                      </td>
                      <td className="text-[10px]">{item.recordedAt}</td>
                      <td className="font-mono text-[10px] text-muted">{item.source}</td>
                      <td>
                        <StatusPill
                          tone={
                            item.state === "Recorded"
                              ? "success"
                              : item.state === "Conflicted"
                              ? "danger"
                              : "warning"
                          }
                        >
                          {item.state}
                        </StatusPill>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="px-5 pb-4 pt-3 text-[10px] text-muted border-t border-slate-100">
              Synthetic fixture observations are displayed with recorded units, ingestion timestamps, and source attribution. Observations are not currently evaluated against active clinical guidelines; automated clinical scoring is disabled.
            </div>
          </section>

          {/* Longitudinal Timeline */}
          <section className="panel" aria-labelledby="longitudinal-timeline-heading">
            <div className="panel-header">
              <div>
                <h3 id="longitudinal-timeline-heading" className="panel-title">Longitudinal Clinical Timeline</h3>
                <p className="panel-subtitle">Chronological event stream with source links</p>
              </div>
              <FileText size={16} className="text-muted" />
            </div>
            <div className="panel-body space-y-5 pt-3">
              {patient.timeline.map((event, idx) => (
                <div key={event.source + idx} className="timeline-line">
                  <span className="timeline-dot" />
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="text-xs font-extrabold text-ink">{event.title}</div>
                    <span className="text-[10px] text-muted">{formatDate(event.date)}</span>
                  </div>
                  <p className="mb-1 mt-1 text-[11px] text-muted leading-relaxed">{event.description}</p>
                  <div className="flex items-center gap-2 text-[10px]">
                    <span className="font-mono text-[#315fc6] font-semibold">{event.source}</span>
                    <span className="text-slate-300">·</span>
                    <StatusPill tone="neutral">{event.state}</StatusPill>
                  </div>
                </div>
              ))}
            </div>
          </section>

          {/* Governance Notice */}
          <div className="flex items-start gap-2.5 rounded-xl border border-boundary bg-white/80 p-3.5 text-[11px] text-muted leading-relaxed">
            <Info size={15} className="mt-0.5 shrink-0 text-accent" />
            <span>
              All patient context events retain original source IDs, received timestamps, and transformation versions. Incomplete or conflicting observations are surfaced as explicit data-quality states.
            </span>
          </div>
        </div>
      </div>
    </>
  );
}
