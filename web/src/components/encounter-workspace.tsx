"use client";

import Link from "next/link";
import { useState } from "react";
import {
  AlertTriangle, ArrowLeft, ArrowRight, CheckCircle2, ClipboardCheck,
  FileSearch, Info, LockKeyhole, MessageSquareText, ShieldCheck
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { demoEvidence, demoPatients, demoWorkflowSteps } from "@/lib/demo-data";

export function EncounterWorkspace({ encounterId }: { encounterId: string }) {
  const [reviewState, setReviewState] = useState<"Pending" | "Accepted in demo" | "Rejected in demo">("Pending");
  const [note, setNote] = useState("");
  const patient = demoPatients[0];

  return (
    <>
      <PageHeading
        eyebrow="Encounter workspace · synthetic only"
        title="Follow-up review"
        description={encounterId + " · A draft review surface, not a medical record write-back or clinical decision."}
        action={<Link href="/encounters" className="button button-secondary"><ArrowLeft size={14} /> Encounter list</Link>}
      />
      <div className="mb-4 flex flex-wrap items-center gap-2">
        <StatusPill tone="info">Synthetic encounter</StatusPill>
        <StatusPill tone="warning">No live chart connection</StatusPill>
        <span className="ml-auto text-[10px] text-muted">Demo patient <span className="font-mono text-ink">{patient.id}</span></span>
      </div>
      <div className="grid grid-cols-1 items-start gap-4 2xl:grid-cols-[minmax(220px,.82fr)_minmax(380px,1.45fr)_minmax(260px,.92fr)]">
        <aside className="space-y-4">
          <section className="panel">
            <div className="panel-header"><div><h2 className="panel-title">Patient context</h2><p className="panel-subtitle">{patient.name} · {patient.age} years</p></div></div>
            <div className="panel-body space-y-3">
              {patient.observations.map((item) => (
                <div key={item.label} className="rounded-lg bg-slate-50 p-3">
                  <div className="data-label">{item.label}</div>
                  <div className="mt-1 text-lg font-extrabold tracking-tight text-ink">{item.value} <span className="text-[10px] font-semibold text-muted">{item.unit}</span></div>
                  <div className="mt-1 text-[9px] text-muted">{item.recordedAt} · {item.source}</div>
                </div>
              ))}
              <Link href={"/patients/" + patient.id} className="evidence-link block text-[11px]">Open full synthetic timeline <ArrowRight size={13} className="inline" /></Link>
            </div>
          </section>
          <section className="panel">
            <div className="panel-header"><h2 className="panel-title">Workflow steps</h2><StatusPill tone="neutral">Human-led</StatusPill></div>
            <div className="panel-body">
              {demoWorkflowSteps.map((step) => (
                <div className="workflow-step" key={step.number}>
                  <div className={step.state === "Complete" ? "step-number step-done" : "step-number"}>{step.number}</div>
                  <div className="min-w-0 flex-1">
                    <div className="text-[11px] font-extrabold text-ink">{step.title}</div>
                    <div className="text-[10px] text-muted">{step.detail}</div>
                    <div className="mt-1 text-[9px] font-bold text-muted">{step.state}</div>
                  </div>
                </div>
              ))}
            </div>
          </section>
        </aside>
        <section className="space-y-4">
          <div className="panel">
            <div className="panel-header"><div><h2 className="panel-title">Encounter summary</h2><p className="panel-subtitle">Evidence-linked draft preview · synthetic text only</p></div><StatusPill tone="warning">Needs review</StatusPill></div>
            <div className="panel-body">
              <div className="rounded-xl border border-[#dce6f3] bg-[#f8faff] p-4">
                <div className="mb-2 flex items-center gap-2 text-[10px] font-extrabold uppercase tracking-wider text-[#315fc6]"><MessageSquareText size={13} /> Draft preview</div>
                <p className="text-[13px] leading-relaxed text-ink">The synthetic record contains a blood pressure observation of 128/78 mmHg, recorded on 28 November 2026. The source-labelled history and supplied observations are shown for clinician inspection.</p>
                <div className="mt-3 flex flex-wrap gap-2">
                  <span className="rounded-md border border-[#d9e5ff] bg-white px-2 py-1 text-[10px] font-mono text-[#315fc6]">SYNTH-P-1042</span>
                  <span className="rounded-md border border-[#d9e5ff] bg-white px-2 py-1 text-[10px] font-mono text-[#315fc6]">SYNTH-SRC-014 · p.2</span>
                </div>
              </div>
              <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div className="rounded-lg border border-slate-100 p-3">
                  <div className="data-label">Missing information</div>
                  <div className="mt-1 text-xs font-bold text-ink">Last review date</div>
                  <div className="mt-1 text-[10px] text-muted">Not recorded in the synthetic input.</div>
                  <StatusPill tone="warning">Do not infer</StatusPill>
                </div>
                <div className="rounded-lg border border-slate-100 p-3">
                  <div className="data-label">Rule engine</div>
                  <div className="mt-1 text-xs font-bold text-ink">Not run</div>
                  <div className="mt-1 text-[10px] text-muted">No approved clinical rule result is supplied.</div>
                  <StatusPill tone="neutral">No rule result</StatusPill>
                </div>
              </div>
              <div className="mt-4 flex items-start gap-2 rounded-lg bg-[#fff7e9] p-3 text-[10px] leading-relaxed text-[#865716]">
                <AlertTriangle size={14} className="mt-0.5 shrink-0" />
                This example is descriptive only. It contains no diagnosis, treatment recommendation, threshold interpretation or clinical instruction.
              </div>
            </div>
          </div>
          <div className="panel">
            <div className="panel-header"><div><h2 className="panel-title">Clinician review</h2><p className="panel-subtitle">Edit, accept or reject a demonstration draft</p></div><LockKeyhole size={16} className="text-muted" /></div>
            <div className="panel-body">
              <label htmlFor="review-note" className="mb-2 block text-[11px] font-bold text-ink">Reviewer note (local demo only)</label>
              <textarea id="review-note" className="input min-h-24 resize-y" placeholder="Write a note for this local demonstration..." value={note} onChange={(event) => setNote(event.target.value)} />
              <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
                <StatusPill tone={reviewState === "Pending" ? "warning" : reviewState === "Accepted in demo" ? "success" : "danger"}>{reviewState}</StatusPill>
                <div className="flex flex-wrap gap-2">
                  <button className="button button-danger" onClick={() => setReviewState("Rejected in demo")}>Reject demo draft</button>
                  <button className="button button-primary" onClick={() => setReviewState("Accepted in demo")}>Accept in demo</button>
                </div>
              </div>
              <p className="mt-3 text-[10px] text-muted">These buttons change only this browser's temporary screen state. Nothing is saved, signed, audited, or written to a patient chart. This is not a clinical attestation.</p>
            </div>
          </div>
        </section>
        <aside className="space-y-4">
          <section className="panel">
            <div className="panel-header"><div><h2 className="panel-title">Evidence ledger</h2><p className="panel-subtitle">Exact source and location shown with draft</p></div><FileSearch size={16} className="text-muted" /></div>
            <div className="panel-body space-y-3">
              {demoEvidence.map((item) => (
                <div key={item.id} className="rounded-xl border border-slate-100 p-3">
                  <div className="flex items-center justify-between gap-2"><StatusPill tone="info">Synthetic source</StatusPill><span className="font-mono text-[9px] text-muted">{item.id}</span></div>
                  <div className="mt-2 text-xs font-extrabold text-ink">{item.title}</div>
                  <div className="mt-1 text-[10px] text-muted">{item.publisher} · v{item.version}</div>
                  <div className="mt-2 flex flex-wrap gap-2 text-[10px]">
                    <span className="rounded bg-slate-50 px-2 py-1">Page {item.page}</span>
                    <span className="rounded bg-slate-50 px-2 py-1">{item.section}</span>
                    <span className="rounded bg-slate-50 px-2 py-1">SHA {item.hash}</span>
                  </div>
                  <button className="mt-3 text-[10px] font-bold text-[#315fc6] underline underline-offset-2" type="button" onClick={() => window.alert("Synthetic evidence preview only. The actual M7 source API is not connected to this UI.")}>Open source preview</button>
                </div>
              ))}
            </div>
          </section>
          <section className="panel">
            <div className="panel-header"><h2 className="panel-title">Verification</h2><ShieldCheck size={16} className="text-muted" /></div>
            <div className="panel-body space-y-3">
              <div className="flex items-center justify-between gap-2"><span className="text-[11px] text-muted">Verifier service</span><StatusPill tone="warning">Not connected</StatusPill></div>
              <div className="flex items-center justify-between gap-2"><span className="text-[11px] text-muted">Evidence API</span><StatusPill tone="warning">Not connected</StatusPill></div>
              <div className="flex items-center justify-between gap-2"><span className="text-[11px] text-muted">Clinical rule status</span><StatusPill tone="neutral">Not provided</StatusPill></div>
              <div className="mt-2 rounded-lg bg-slate-50 p-3 text-[10px] text-muted"><Info size={13} className="mb-1 text-accent" />The UI does not claim that a live verifier or evidence API has run.</div>
            </div>
          </section>
        </aside>
      </div>
    </>
  );
}
