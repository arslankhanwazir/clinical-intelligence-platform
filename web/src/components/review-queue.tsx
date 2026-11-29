import Link from "next/link";
import { ArrowRight, ClipboardCheck, Clock3 } from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { demoEncounters, demoPatients } from "@/lib/demo-data";

export function ReviewQueue() {
  return (
    <>
      <PageHeading eyebrow="Human oversight · review queue" title="Review Queue" description="Drafts and source checks that need a human reviewer in the synthetic demonstration. Nothing here is a real clinical task." action={<StatusPill tone="warning">Demo workflow only</StatusPill>} />
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <div className="panel p-4"><div className="data-label">Ready for review</div><div className="metric-value">01</div><div className="metric-note">Evidence-linked draft fixture</div></div>
        <div className="panel p-4"><div className="data-label">Missing information</div><div className="metric-value">01</div><div className="metric-note">No inference permitted</div></div>
        <div className="panel p-4"><div className="data-label">Evidence check due</div><div className="metric-value">01</div><div className="metric-note">Source freshness sample</div></div>
      </div>
      <section className="panel mt-5">
        <div className="panel-header"><div><h2 className="panel-title">Items requiring review</h2><p className="panel-subtitle">The system surfaces context; it does not make the decision</p></div><ClipboardCheck size={17} className="text-muted" /></div>
        <div className="panel-body space-y-3">
          {demoEncounters.map((item) => {
            const patient = demoPatients.find((entry) => entry.id === item.patientId);
            return <div key={item.id} className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-100 p-4">
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2"><span className="font-mono text-[10px] font-bold text-[#315fc6]">{item.id}</span><StatusPill tone={item.state === "Draft ready for review" ? "info" : "warning"}>{item.state}</StatusPill></div>
                <div className="mt-2 text-sm font-extrabold text-ink">{patient?.name ?? "Synthetic patient"}</div>
                <div className="mt-1 text-[11px] text-muted">{item.nextAction} · Owner: {item.owner}</div>
              </div>
              <div className="flex items-center gap-3"><span className="hidden items-center gap-1 text-[10px] text-muted sm:flex"><Clock3 size={12} /> {item.ageLabel}</span><Link href={item.id === "SYNTH-E-104" ? "/encounters/" + item.id : "/encounters"} className="button button-secondary">Open review <ArrowRight size={13} /></Link></div>
            </div>;
          })}
        </div>
      </section>
      <p className="mt-4 text-[10px] text-muted">Accept/reject controls in an encounter are local UI simulations only. No signature, audit event or chart write-back is created.</p>
    </>
  );
}
