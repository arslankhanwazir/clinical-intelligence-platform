import { BookOpen, CalendarClock, FileSearch, Fingerprint, Info, ShieldCheck } from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { demoEvidence } from "@/lib/demo-data";

export function EvidenceLibrary() {
  return (
    <>
      <PageHeading eyebrow="M7 · source provenance" title="Evidence Library" description="Source versions and exact locations used in the synthetic demo. Real guideline permissions and clinical approval have not been established." action={<button className="button button-secondary" disabled title="Source ingestion is not connected to this screen"><BookOpen size={14} /> Add source · disabled</button>} />
      <div className="mb-4 grid grid-cols-1 gap-3 sm:grid-cols-3">
        <div className="panel p-4"><div className="data-label">Synthetic source versions</div><div className="metric-value">{demoEvidence.length.toString().padStart(2,"0")}</div><div className="metric-note">Local demo fixtures only</div></div>
        <div className="panel p-4"><div className="data-label">Live source sync</div><div className="mt-3"><StatusPill tone="warning">Not connected</StatusPill></div><div className="metric-note">No external source connection</div></div>
        <div className="panel p-4"><div className="data-label">Rights authority</div><div className="mt-3"><StatusPill tone="warning">Not independently verified</StatusPill></div><div className="metric-note">Demo labels are not permission</div></div>
      </div>
      <section className="panel">
        <div className="panel-header"><div><h2 className="panel-title">Source register</h2><p className="panel-subtitle">Version · jurisdiction · section/page · hash · review due</p></div><FileSearch size={17} className="text-muted" /></div>
        <div className="table-wrap">
          <table className="data-table">
            <thead><tr><th>Source</th><th>Version</th><th>Location</th><th>Integrity reference</th><th>Review date</th><th>State</th></tr></thead>
            <tbody>{demoEvidence.map((item) => <tr key={item.id}>
              <td><div className="text-xs font-extrabold text-ink">{item.title}</div><div className="font-mono text-[9px] text-muted">{item.id}</div><div className="text-[10px] text-muted">{item.publisher}</div></td>
              <td>{item.version}</td>
              <td><div className="text-xs font-semibold text-ink">Page {item.page}</div><div className="text-[10px] text-muted">{item.section}</div><div className="text-[10px] text-muted">Jurisdiction {item.jurisdiction}</div></td>
              <td><div className="flex items-center gap-1 font-mono text-[10px] text-muted"><Fingerprint size={12} /> {item.hash}</div></td>
              <td><div className="flex items-center gap-1 text-[10px] text-muted"><CalendarClock size={12} /> {item.reviewDue}</div></td>
              <td><StatusPill tone="info">Synthetic fixture</StatusPill></td>
            </tr>)}</tbody>
          </table>
        </div>
        <div className="px-5 py-4 text-[10px] text-muted">The “approved demo only” label describes a static UI fixture, not a real rights clearance or qualified clinician approval.</div>
      </section>
      <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2">
        <div className="panel p-4"><div className="flex items-center gap-2 text-xs font-bold text-ink"><ShieldCheck size={15} className="text-teal" /> Review controls</div><p className="mt-2 text-[11px] leading-relaxed text-muted">M7 backend workflow stores rights and reviewer events. This UI currently does not call those routes or assert that anyone has approved a real source.</p></div>
        <div className="panel p-4"><div className="flex items-center gap-2 text-xs font-bold text-ink"><Info size={15} className="text-accent" /> Exact citation policy</div><p className="mt-2 text-[11px] leading-relaxed text-muted">Evidence shown with a draft must resolve to a source version and location. Unapproved, expired, wrong-jurisdiction or superseded sources must not be presented as current.</p></div>
      </div>
    </>
  );
}
