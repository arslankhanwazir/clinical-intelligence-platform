import Link from "next/link";
import { ArrowUpRight, CalendarClock, Search } from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { demoEncounters, demoPatients } from "@/lib/demo-data";
import { formatDate, initials } from "@/lib/utils";

export function EncounterList() {
  const getPatient = (id: string) => demoPatients.find((patient) => patient.id === id);
  return (
    <>
      <PageHeading eyebrow="Synthetic encounters · schedule" title="Encounters" description="Sample workspaces used to demonstrate patient context, evidence review and human oversight." action={<button className="button button-secondary" disabled title="No scheduling backend is connected"><CalendarClock size={14} /> Create encounter · disabled</button>} />
      <div className="mb-4 grid grid-cols-1 gap-3 sm:grid-cols-3">
        {[
          { label: "Draft review", value: "01", note: "Synthetic sample" },
          { label: "Missing information", value: "01", note: "Requires source check" },
          { label: "Evidence review", value: "01", note: "Freshness reminder" }
        ].map((item) => <div className="panel px-4 py-3" key={item.label}><div className="data-label">{item.label}</div><div className="mt-1 text-2xl font-extrabold text-ink">{item.value}</div><div className="text-[10px] text-muted">{item.note}</div></div>)}
      </div>
      <section className="panel">
        <div className="panel-header"><div><h2 className="panel-title">Today's sample encounters</h2><p className="panel-subtitle">30 November 2026 · illustrative only</p></div><div className="text-[10px] text-muted">3 synthetic items</div></div>
        <div className="table-wrap">
          <table className="data-table">
            <thead><tr><th>Encounter</th><th>Patient</th><th>Type</th><th>Owner</th><th>Workflow state</th><th>Next action</th><th /></tr></thead>
            <tbody>{demoEncounters.map((item) => {
              const patient = getPatient(item.patientId);
              return <tr key={item.id}>
                <td><Link href={"/encounters/" + item.id} className="font-mono text-[10px] font-bold text-[#315fc6]">{item.id}</Link><div className="text-[10px] text-muted">{formatDate(item.date)}</div></td>
                <td><div className="flex items-center gap-2"><div className="avatar !h-8 !w-8">{initials(patient?.name ?? "Demo")}</div><div><div className="text-xs font-bold text-ink">{patient?.name ?? "Unknown synthetic record"}</div><div className="font-mono text-[9px] text-muted">{item.patientId}</div></div></div></td>
                <td>{item.type}</td><td>{item.owner}</td>
                <td><StatusPill tone={item.state === "Draft ready for review" ? "info" : "warning"}>{item.state}</StatusPill></td>
                <td className="max-w-[180px] text-[10px]">{item.nextAction}</td>
                <td><Link href={"/encounters/" + item.id} aria-label={"Open " + item.id} className="inline-flex rounded-lg p-2 text-muted hover:bg-slate-100"><ArrowUpRight size={15} /></Link></td>
              </tr>;
            })}</tbody>
          </table>
        </div>
      </section>
      <div className="mt-4 flex items-start gap-2 rounded-xl border border-slate-200 bg-white/70 p-3 text-[10px] text-muted"><Search size={13} className="mt-0.5 shrink-0" />Scheduling and encounter creation are disabled. This page reads only the local synthetic fixture file.</div>
    </>
  );
}
