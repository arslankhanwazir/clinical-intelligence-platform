import Link from "next/link";
import { ArrowUpRight, Search, Users } from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { demoPatients } from "@/lib/demo-data";
import { formatDate, initials } from "@/lib/utils";

export function PatientDirectory() {
  return (
    <>
      <PageHeading eyebrow="Synthetic records · patient index" title="Patients" description="Searchable demonstration records. These identities and observations are generated sample data and are not real patients." action={<button className="button button-secondary" disabled title="Patient creation is not connected in demo"><Users size={14} /> New patient · disabled</button>} />
      <section className="panel">
        <div className="panel-header">
          <div>
            <h2 className="panel-title">Patient directory</h2>
            <p className="panel-subtitle">{demoPatients.length} synthetic records · Demo Clinic tenant</p>
          </div>
          <div className="relative w-full max-w-[260px]">
            <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
            <input className="input pl-9" aria-label="Filter patients" placeholder="Filter is available in quick search" disabled />
          </div>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead><tr><th>Patient</th><th>Demo ID</th><th>Last activity</th><th>Record notes</th><th>Source state</th><th /></tr></thead>
            <tbody>
              {demoPatients.map((patient) => (
                <tr key={patient.id}>
                  <td>
                    <Link href={"/patients/" + patient.id} className="flex items-center gap-3">
                      <div className="avatar">{initials(patient.name)}</div>
                      <div><div className="font-extrabold text-ink">{patient.name}</div><div className="text-[10px] text-muted">{patient.age} years · {patient.sex}</div></div>
                    </Link>
                  </td>
                  <td className="font-mono text-[10px] text-muted">{patient.id}</td>
                  <td>{formatDate(patient.lastEncounter)}</td>
                  <td><span className="text-xs text-ink">{patient.conditions.length} recorded history items</span><div className="text-[10px] text-muted">No automated interpretation</div></td>
                  <td><StatusPill tone="info">Synthetic fixture</StatusPill></td>
                  <td><Link href={"/patients/" + patient.id} aria-label={"Open " + patient.name} className="inline-flex rounded-lg p-2 text-muted hover:bg-slate-100"><ArrowUpRight size={15} /></Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      <div className="mt-4 rounded-xl border border-[#dce6f3] bg-white/70 px-4 py-3 text-[11px] text-muted">
        This directory uses local, static fixtures. It does not query the clinical API or store patient records.
      </div>
    </>
  );
}
