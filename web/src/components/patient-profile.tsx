import Link from "next/link";
import { ArrowLeft, CalendarClock, FileText, HeartPulse, Info, Pill, ShieldCheck } from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { demoPatients } from "@/lib/demo-data";
import { formatDate, initials } from "@/lib/utils";

export function PatientProfile({ patientId }: { patientId: string }) {
  const patient = demoPatients.find((item) => item.id === patientId);
  if (!patient) return null;

  return (
    <>
      <PageHeading
        eyebrow="Patient workspace · synthetic record"
        title={patient.name}
        description="This is a sample patient profile. No real person, medical record or clinical interpretation is represented."
        action={<Link href="/patients" className="button button-secondary"><ArrowLeft size={14} /> Patient list</Link>}
      />
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-[1fr_1.8fr]">
        <div className="space-y-5">
          <section className="panel">
            <div className="panel-body !pt-5">
              <div className="flex items-center gap-3">
                <div className="grid h-14 w-14 place-items-center rounded-2xl bg-[#eaf0ff] text-lg font-extrabold text-[#315fc6]">{initials(patient.name)}</div>
                <div>
                  <div className="text-base font-extrabold text-ink">{patient.name}</div>
                  <div className="font-mono text-[10px] text-muted">{patient.id}</div>
                  <div className="mt-1"><StatusPill tone="info">Synthetic record</StatusPill></div>
                </div>
              </div>
              <div className="mt-5 grid grid-cols-2 gap-3">
                <div className="rounded-lg bg-slate-50 p-3"><div className="data-label">Age</div><div className="data-value mt-1">{patient.age} years</div></div>
                <div className="rounded-lg bg-slate-50 p-3"><div className="data-label">Sex</div><div className="data-value mt-1">{patient.sex}</div></div>
                <div className="col-span-2 rounded-lg bg-slate-50 p-3"><div className="data-label">Demo site</div><div className="data-value mt-1">{patient.site}</div></div>
              </div>
              <div className="mt-4 flex items-center gap-2 text-[10px] text-muted"><CalendarClock size={13} /> Last sample activity {formatDate(patient.lastEncounter)}</div>
            </div>
          </section>
          <section className="panel">
            <div className="panel-header"><div><h2 className="panel-title">Recorded history</h2><p className="panel-subtitle">Source-labelled sample entries</p></div><HeartPulse size={16} className="text-muted" /></div>
            <div className="panel-body space-y-3">
              {patient.conditions.map((item) => <div key={item} className="rounded-lg border border-slate-100 px-3 py-2.5 text-xs font-semibold text-ink">{item}</div>)}
              <div className="text-[10px] leading-relaxed text-muted">These are copied labels in a synthetic fixture, not verified diagnoses.</div>
            </div>
          </section>
          <section className="panel">
            <div className="panel-header"><h2 className="panel-title">Medicines & allergies</h2><Pill size={16} className="text-muted" /></div>
            <div className="panel-body space-y-2">
              <div className="data-label">Sample medicine records</div>
              {patient.medicines.map((item) => <div key={item} className="text-xs text-ink">{item}</div>)}
              <div className="divider my-3" />
              <div className="data-label">Sample allergy records</div>
              {patient.allergies.map((item) => <div key={item} className="text-xs text-ink">{item}</div>)}
            </div>
          </section>
        </div>
        <div className="space-y-5">
          <section className="panel">
            <div className="panel-header"><div><h2 className="panel-title">Observations</h2><p className="panel-subtitle">Each value includes a recorded timestamp and source label</p></div><StatusPill tone="warning">No clinical interpretation</StatusPill></div>
            <div className="table-wrap">
              <table className="data-table">
                <thead><tr><th>Observation</th><th>Value</th><th>Recorded</th><th>Source</th><th>State</th></tr></thead>
                <tbody>{patient.observations.map((item) => (
                  <tr key={item.label}>
                    <td className="font-bold text-ink">{item.label}</td>
                    <td><span className="font-extrabold tabular-nums text-ink">{item.value}</span> <span className="text-[10px] text-muted">{item.unit}</span></td>
                    <td className="text-[10px]">{item.recordedAt}</td>
                    <td className="text-[10px] text-muted">{item.source}</td>
                    <td><StatusPill tone={item.state === "Recorded" ? "success" : "warning"}>{item.state}</StatusPill></td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
            <div className="px-5 pb-4 pt-3 text-[10px] text-muted">No thresholds, target ranges or treatment advice are calculated here.</div>
          </section>
          <section className="panel">
            <div className="panel-header"><div><h2 className="panel-title">Patient timeline</h2><p className="panel-subtitle">Chronological synthetic events</p></div><FileText size={16} className="text-muted" /></div>
            <div className="panel-body space-y-5 pt-1">
              {patient.timeline.map((event) => (
                <div key={event.source} className="timeline-line">
                  <span className="timeline-dot" />
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="text-xs font-extrabold text-ink">{event.title}</div>
                    <span className="text-[10px] text-muted">{formatDate(event.date)}</span>
                  </div>
                  <p className="mb-1 mt-1 text-[11px] text-muted">{event.description}</p>
                  <div className="flex items-center gap-2 text-[10px]">
                    <span className="font-mono text-[#315fc6]">{event.source}</span><span className="text-slate-300">·</span><StatusPill tone="neutral">{event.state}</StatusPill>
                  </div>
                </div>
              ))}
            </div>
          </section>
          <div className="flex items-start gap-2 rounded-xl border border-[#dce6f3] bg-white/70 p-3 text-[10px] text-muted">
            <Info size={14} className="mt-0.5 shrink-0 text-accent" />
            <span>Source labels, timestamps and missing information are visible. This screen does not verify the underlying source or represent a signed medical chart.</span>
          </div>
        </div>
      </div>
    </>
  );
}
