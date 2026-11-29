import Link from "next/link";
import { BookOpenCheck, CalendarClock, CircleCheck, FileClock, GitBranch, ShieldAlert } from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { timelineEvents } from "@/lib/demo-data";

const icons = {
  pending: FileClock,
  evidence: BookOpenCheck,
  rule: GitBranch,
  context: CircleCheck,
};

export function TimelineView() {
  return (
    <>
      <PageHeading
        eyebrow="Scenario history · synthetic"
        title="Patient timeline"
        description="Timeline layout preview using engineering events only. No real patient history, encounter or demographics are displayed."
      />

      <div className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-blue-100 bg-blue-50/70 p-4">
        <div className="flex items-center gap-3">
          <span className="flex size-10 items-center justify-center rounded-xl bg-white text-blue-700">
            <CalendarClock size={18} aria-hidden="true" />
          </span>
          <div>
            <p className="text-xs font-bold text-blue-950">Synthetic reference M8-SYN-001</p>
            <p className="mt-1 text-[11px] text-blue-800/80">Timeline generated from the fixed M6–M8 test fixture.</p>
          </div>
        </div>
        <span className="rounded-full border border-blue-100 bg-white px-3 py-1 text-[10px] font-semibold text-blue-800">30 November 2026</span>
      </div>

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1.5fr)_minmax(260px,0.75fr)]">
        <Card>
          <CardHeader>
            <CardTitle>Scenario activity</CardTitle>
            <CardDescription>Events are shown in reverse chronological order.</CardDescription>
          </CardHeader>
          <CardContent>
            <ol className="timeline-line space-y-6">
              {timelineEvents.map((event) => {
                const Icon = icons[event.type];
                return (
                  <li key={event.time} className="relative flex gap-4">
                    <span className="relative z-10 flex size-7 shrink-0 items-center justify-center rounded-full border border-blue-100 bg-white text-blue-700 shadow-sm">
                      <Icon size={14} aria-hidden="true" />
                    </span>
                    <div className="min-w-0 flex-1 rounded-xl border border-slate-100 bg-white p-4">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <h2 className="text-xs font-bold text-slate-800">{event.title}</h2>
                        <span className="font-mono text-[10px] text-slate-400">{event.time}</span>
                      </div>
                      <p className="mt-2 text-xs leading-5 text-slate-500">{event.detail}</p>
                      <p className="mt-3 text-[10px] font-semibold uppercase tracking-[0.1em] text-slate-400">{event.type} event · synthetic</p>
                    </div>
                  </li>
                );
              })}
            </ol>
          </CardContent>
        </Card>

        <div className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Timeline integrity</CardTitle>
              <CardDescription>What this preview does and does not mean.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex items-start gap-2 rounded-xl bg-emerald-50 p-3">
                <CircleCheck size={15} className="mt-0.5 text-emerald-700" aria-hidden="true" />
                <p className="text-[11px] leading-5 text-emerald-900">Events are fixed project fixtures and contain no patient identifiers.</p>
              </div>
              <div className="flex items-start gap-2 rounded-xl bg-amber-50 p-3">
                <ShieldAlert size={15} className="mt-0.5 text-amber-700" aria-hidden="true" />
                <p className="text-[11px] leading-5 text-amber-950">This is not a clinical timeline and cannot be used to make a care decision.</p>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle>Related views</CardTitle>
              <CardDescription>Move between the linked M6–M8 engineering screens.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-2 text-xs">
              <Link href="/encounter" className="block rounded-lg p-2 font-semibold text-blue-700 hover:bg-blue-50">Encounter workspace →</Link>
              <Link href="/evidence" className="block rounded-lg p-2 font-semibold text-blue-700 hover:bg-blue-50">Evidence ledger →</Link>
              <Link href="/reviews" className="block rounded-lg p-2 font-semibold text-blue-700 hover:bg-blue-50">Review queue →</Link>
            </CardContent>
          </Card>
        </div>
      </div>
    </>
  );
}
