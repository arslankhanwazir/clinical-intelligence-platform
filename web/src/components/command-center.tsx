"use client";

import Link from "next/link";
import { motion, useReducedMotion } from "motion/react";
import {
  ArrowRight, ArrowUpRight, CalendarClock, CheckCircle2, Clock3, FileSearch,
  HeartPulse, ShieldAlert, Users, Workflow
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { demoEncounters, demoEvidence } from "@/lib/demo-data";

const metrics = [
  { label: "Today's encounters", value: "24", note: "Illustrative scheduled count", icon: CalendarClock },
  { label: "Awaiting review", value: "06", note: "Synthetic draft queue", icon: FileSearch },
  { label: "Open safety flags", value: "02", note: "Demo issues · not patient risk", icon: ShieldAlert },
  { label: "Source updates", value: "03", note: "Synthetic review reminders", icon: Workflow }
];

function MetricCard({ item, index }: { item: (typeof metrics)[number]; index: number }) {
  const reduceMotion = useReducedMotion();
  const Icon = item.icon;
  return (
    <motion.div
      className="panel glass-panel metric-card"
      initial={reduceMotion ? false : { opacity: 0, y: 9 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.22, delay: index * 0.04 }}
    >
      <div className="flex items-center justify-between gap-2">
        <div className="metric-label">{item.label}</div>
        <div className="grid h-8 w-8 place-items-center rounded-lg bg-[#eff4ff] text-accent"><Icon size={16} /></div>
      </div>
      <div className="metric-value">{item.value}</div>
      <div className="metric-note">{item.note}</div>
    </motion.div>
  );
}

export function CommandCenter() {
  return (
    <>
      <PageHeading
        eyebrow="Operational overview · demo tenant"
        title="Command Center"
        description="A clear view of sample work that would need a clinician or administrator. All counts are fixed synthetic fixtures, not live activity."
        action={<button className="button button-secondary" onClick={() => window.location.reload()}><ArrowUpRight size={14} /> Refresh demo view</button>}
      />
      <section aria-label="Illustrative synthetic operational metrics" className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {metrics.map((item, index) => <MetricCard key={item.label} item={item} index={index} />)}
      </section>
      <div className="mt-5 grid grid-cols-1 gap-5 xl:grid-cols-[1.55fr_1fr]">
        <section className="panel">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">Work queue</h2>
              <p className="panel-subtitle">Three sample tasks requiring review or follow-up</p>
            </div>
            <Link href="/review-queue" className="evidence-link text-[11px]">Open queue <ArrowRight className="inline" size={13} /></Link>
          </div>
          <div className="panel-body space-y-1">
            {demoEncounters.map((item) => (
              <Link key={item.id} href={item.id === "SYNTH-E-104" ? "/encounters/SYNTH-E-104" : "/encounters"} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-transparent px-3 py-3 transition hover:border-slate-100 hover:bg-slate-50">
                <div className="flex min-w-0 items-center gap-3">
                  <div className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-[#eff4ff] text-accent"><CalendarClock size={17} /></div>
                  <div className="min-w-0">
                    <div className="text-xs font-extrabold text-ink">{item.id}</div>
                    <div className="truncate text-[10px] text-muted">{item.type} · {item.owner}</div>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <StatusPill tone={item.state === "Draft ready for review" ? "info" : "warning"}>{item.state}</StatusPill>
                  <span className="hidden text-[10px] text-muted sm:inline">{item.ageLabel}</span>
                  <ArrowUpRight size={14} className="text-muted" />
                </div>
              </Link>
            ))}
          </div>
        </section>
        <section className="panel">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">Platform health</h2>
              <p className="panel-subtitle">No live service checks are connected in this demo</p>
            </div>
            <StatusPill tone="warning">Not connected</StatusPill>
          </div>
          <div className="panel-body space-y-4">
            {[
              { label: "API service", detail: "Backend health endpoint not queried", icon: HeartPulse },
              { label: "Model service", detail: "Ollama gateway is disabled by default", icon: Workflow },
              { label: "Evidence sync", detail: "Static synthetic fixtures only", icon: FileSearch },
              { label: "Audit integrity", detail: "Live verifier not connected", icon: ShieldAlert }
            ].map((item) => {
              const Icon = item.icon;
              return (
                <div key={item.label} className="flex items-start gap-3">
                  <div className="grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-slate-50 text-slate-500"><Icon size={15} /></div>
                  <div className="min-w-0 flex-1">
                    <div className="text-xs font-bold text-ink">{item.label}</div>
                    <div className="mt-0.5 text-[10px] text-muted">{item.detail}</div>
                  </div>
                  <span className="text-[10px] font-bold text-caution">Unknown</span>
                </div>
              );
            })}
          </div>
        </section>
      </div>
      <div className="mt-5 grid grid-cols-1 gap-5 lg:grid-cols-2">
        <section className="panel">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">Evidence review reminders</h2>
              <p className="panel-subtitle">Synthetic references used by the demonstration</p>
            </div>
            <Link href="/evidence-library" className="evidence-link text-[11px]">Evidence library <ArrowRight className="inline" size={13} /></Link>
          </div>
          <div className="panel-body space-y-3">
            {demoEvidence.map((source) => (
              <div key={source.id} className="flex items-center gap-3 rounded-xl bg-slate-50 p-3">
                <div className="grid h-9 w-9 place-items-center rounded-lg bg-white text-accent shadow-sm"><FileSearch size={16} /></div>
                <div className="min-w-0 flex-1">
                  <div className="truncate text-xs font-bold text-ink">{source.title}</div>
                  <div className="text-[10px] text-muted">{source.id} · v{source.version} · page {source.page}</div>
                </div>
                <StatusPill tone="info">Demo source</StatusPill>
              </div>
            ))}
          </div>
        </section>
        <section className="panel">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">Review pathway</h2>
              <p className="panel-subtitle">A draft never bypasses clinician review</p>
            </div>
            <StatusPill tone="neutral">Human decision</StatusPill>
          </div>
          <div className="panel-body">
            <div className="grid grid-cols-3 gap-2">
              {[
                { label: "Read context", note: "Facts & timestamps", icon: Users },
                { label: "Check sources", note: "Evidence & rules", icon: FileSearch },
                { label: "Clinician review", note: "Edit or reject draft", icon: CheckCircle2 }
              ].map((step) => {
                const Icon = step.icon;
                return <div key={step.label} className="rounded-xl border border-slate-100 p-3 text-center">
                  <div className="mx-auto grid h-9 w-9 place-items-center rounded-xl bg-[#eff4ff] text-accent"><Icon size={16} /></div>
                  <div className="mt-2 text-[11px] font-extrabold text-ink">{step.label}</div>
                  <div className="mt-1 text-[9px] text-muted">{step.note}</div>
                </div>;
              })}
            </div>
            <div className="mt-3 flex items-center gap-2 rounded-lg bg-[#fff7e9] p-3 text-[10px] text-[#865716]">
              <Clock3 size={14} /> No action here is a clinical attestation or write-back.
            </div>
          </div>
        </section>
      </div>
    </>
  );
}
