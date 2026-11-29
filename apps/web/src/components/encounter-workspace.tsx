import Link from "next/link";
import {
  ArrowUpRight,
  BookOpenCheck,
  CalendarClock,
  CheckCircle2,
  CircleAlert,
  FileClock,
  Fingerprint,
  ShieldCheck,
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ruleRows, timelineEvents, evidenceRows } from "@/lib/demo-data";

export function EncounterWorkspace() {
  return (
    <>
      <PageHeading
        eyebrow="Encounter workspace · M8-SYN-001"
        title="Synthetic follow-up scenario"
        description="The three-column review workspace brings context, deterministic checks and exact evidence provenance together. It does not create or update a patient record."
        action={
          <Button variant="secondary" asChild>
            <Link href="/timeline"><CalendarClock size={16} aria-hidden="true" /> View timeline</Link>
          </Button>
        }
      />

      <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3">
        <div className="flex items-center gap-2 text-xs font-semibold text-amber-950">
          <CircleAlert size={16} aria-hidden="true" />
          Synthetic case · no real patient data
        </div>
        <div className="flex items-center gap-2">
          <span className="font-mono text-[11px] text-amber-900">M8-SYN-001</span>
          <StatusBadge status="Preview only" />
        </div>
      </div>

      <div className="encounter-grid">
        <div className="space-y-4">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle>Context snapshot</CardTitle>
                <Fingerprint size={16} className="text-slate-400" aria-hidden="true" />
              </div>
              <CardDescription>Fixed synthetic fixture metadata.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="rounded-xl bg-slate-50 p-3">
                <p className="text-[10px] font-bold uppercase tracking-[0.12em] text-slate-400">Synthetic reference</p>
                <p className="mt-1 font-mono text-lg font-semibold text-slate-900">M8-SYN-001</p>
                <p className="mt-1 text-[11px] text-slate-500">Data classification: synthetic</p>
              </div>
              <div className="space-y-3">
                <div className="flex items-center justify-between gap-2 text-xs">
                  <span className="text-slate-500">Required data checks</span>
                  <StatusBadge status="Fixture only" />
                </div>
                <div className="flex items-center justify-between gap-2 text-xs">
                  <span className="text-slate-500">FHIR / live patient link</span>
                  <span className="font-semibold text-slate-500">Not connected</span>
                </div>
                <div className="flex items-center justify-between gap-2 text-xs">
                  <span className="text-slate-500">Write-back</span>
                  <span className="font-semibold text-slate-500">Disabled</span>
                </div>
              </div>
              <Link href="/timeline" className="inline-flex items-center gap-1.5 text-xs font-semibold text-blue-700 hover:text-blue-900">
                Open synthetic timeline <ArrowUpRight size={14} aria-hidden="true" />
              </Link>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Recent timeline</CardTitle>
              <CardDescription>Engineering events, not patient encounters.</CardDescription>
            </CardHeader>
            <CardContent>
              <ol className="timeline-line space-y-4">
                {timelineEvents.slice(0, 3).map((event) => (
                  <li key={event.time} className="relative flex gap-3">
                    <span className="relative z-10 mt-0.5 flex size-5 shrink-0 items-center justify-center rounded-full border border-blue-100 bg-white text-blue-600">
                      <span className="size-1.5 rounded-full bg-current" />
                    </span>
                    <div className="min-w-0">
                      <p className="text-xs font-semibold text-slate-800">{event.title}</p>
                      <p className="mt-1 text-[11px] leading-4 text-slate-500">{event.detail}</p>
                      <p className="mt-1 font-mono text-[10px] text-slate-400">{event.time}</p>
                    </div>
                  </li>
                ))}
              </ol>
            </CardContent>
          </Card>
        </div>

        <div className="space-y-4">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between gap-2">
                <CardTitle>Deterministic checks</CardTitle>
                <StatusBadge status="M6 kernel" />
              </div>
              <CardDescription>Neutral applicability metadata only. No clinical thresholds are executed.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              {ruleRows.map((rule) => (
                <div key={rule.id} className="rounded-xl border border-slate-100 p-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="text-xs font-semibold text-slate-800">{rule.label}</p>
                    <StatusBadge status={rule.state} />
                  </div>
                  <p className="mt-1.5 text-[11px] leading-4 text-slate-500">{rule.detail}</p>
                  <p className="mt-2 font-mono text-[10px] text-slate-400">{rule.id}</p>
                </div>
              ))}
              <div className="flex items-start gap-2 rounded-xl bg-slate-50 px-3 py-2.5 text-[11px] leading-4 text-slate-500">
                <ShieldCheck size={15} className="mt-0.5 shrink-0 text-slate-400" aria-hidden="true" />
                The evaluator reports applicability only. It does not diagnose, prescribe or choose treatment.
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <div className="flex items-center justify-between gap-2">
                <CardTitle>Synthesis preview</CardTitle>
                <StatusBadge status="Awaiting local model" />
              </div>
              <CardDescription>M8 structured selection and independent verification.</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="rounded-xl border border-dashed border-blue-200 bg-blue-50/50 p-4">
                <div className="flex items-center gap-2 text-blue-800">
                  <FileClock size={17} aria-hidden="true" />
                  <p className="text-xs font-bold">No live preview has been run</p>
                </div>
                <p className="mt-2 text-xs leading-5 text-slate-600">
                  Connect the local Ollama runtime and authenticated API session before requesting the fixed synthetic preview.
                </p>
                <p className="mt-3 rounded-lg bg-white/80 px-3 py-2 text-[11px] font-semibold text-slate-700">
                  Expected outcome: Draft - clinician review required, or a safe abstention.
                </p>
              </div>
              <p className="mt-3 text-[10px] leading-4 text-slate-400">
                The model cannot write free-form clinical prose. The server verifies fact IDs, exact source excerpts and hashes.
              </p>
            </CardContent>
          </Card>
        </div>

        <div className="space-y-4">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between gap-2">
                <CardTitle>Evidence ledger</CardTitle>
                <BookOpenCheck size={16} className="text-blue-600" aria-hidden="true" />
              </div>
              <CardDescription>Project-authored provenance fixture.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <div>
                <StatusBadge status={evidenceRows[0].status} />
                <p className="mt-2 text-xs font-semibold leading-5 text-slate-800">{evidenceRows[0].title}</p>
                <p className="mt-1 font-mono text-[10px] text-slate-400">{evidenceRows[0].sourceId}</p>
              </div>
              <blockquote className="rounded-xl bg-slate-50 p-3 text-[11px] leading-5 text-slate-600">
                “{evidenceRows[0].quote}”
              </blockquote>
              <div className="grid grid-cols-2 gap-2 text-[10px]">
                <div className="rounded-lg border border-slate-100 p-2">
                  <p className="text-slate-400">Version</p>
                  <p className="mt-1 font-semibold text-slate-700">{evidenceRows[0].version}</p>
                </div>
                <div className="rounded-lg border border-slate-100 p-2">
                  <p className="text-slate-400">Page / section</p>
                  <p className="mt-1 font-semibold text-slate-700">{evidenceRows[0].page} · {evidenceRows[0].section}</p>
                </div>
              </div>
              <Link href="/evidence" className="inline-flex items-center gap-1.5 text-xs font-semibold text-blue-700 hover:text-blue-900">
                Open full Evidence Ledger <ArrowUpRight size={14} aria-hidden="true" />
              </Link>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Review gate</CardTitle>
              <CardDescription>Human decision remains separate from the engine.</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="flex items-start gap-2 rounded-xl bg-amber-50 p-3">
                <CircleAlert size={16} className="mt-0.5 shrink-0 text-amber-700" aria-hidden="true" />
                <div>
                  <p className="text-xs font-semibold text-amber-950">No clinical approval recorded</p>
                  <p className="mt-1 text-[11px] leading-4 text-amber-900/80">
                    This synthetic workspace cannot approve a real source or patient-care draft.
                  </p>
                </div>
              </div>
              <Link href="/reviews" className="mt-3 inline-flex items-center gap-1.5 text-xs font-semibold text-blue-700 hover:text-blue-900">
                Review queue <ArrowUpRight size={14} aria-hidden="true" />
              </Link>
            </CardContent>
          </Card>
        </div>
      </div>

      <div className="mt-4 flex items-center gap-2 text-[11px] text-slate-400">
        <CheckCircle2 size={14} aria-hidden="true" />
        Read-only demonstration view · no patient chart or external system is modified
      </div>
    </>
  );
}
