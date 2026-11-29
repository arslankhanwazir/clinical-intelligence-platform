"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import {
  Activity,
  ArrowDownRight,
  ArrowRight,
  BookOpenCheck,
  ClipboardCheck,
  Clock3,
  Search,
  ShieldAlert,
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { demoCases } from "@/lib/demo-data";

const metrics = [
  {
    label: "Synthetic scenarios",
    value: "03",
    detail: "Fixed test fixtures",
    icon: Activity,
    tone: "blue",
  },
  {
    label: "Waiting on local runtime",
    value: "01",
    detail: "M8 workstation check",
    icon: Clock3,
    tone: "amber",
  },
  {
    label: "Evidence examples",
    value: "02",
    detail: "Project-authored excerpts",
    icon: BookOpenCheck,
    tone: "mint",
  },
  {
    label: "Governance gates",
    value: "04",
    detail: "Roles and review controls",
    icon: ShieldAlert,
    tone: "violet",
  },
];

export function CommandCenter() {
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("all");

  const filteredCases = useMemo(() => {
    const normalized = query.trim().toLowerCase();
    return demoCases.filter((item) => {
      const matchesQuery =
        !normalized ||
        [item.id, item.title, item.status, item.nextStep].some((value) =>
          value.toLowerCase().includes(normalized),
        );
      const matchesStatus = status === "all" || item.status === status;
      return matchesQuery && matchesStatus;
    });
  }, [query, status]);

  return (
    <>
      <PageHeading
        eyebrow="Workspace overview · synthetic only"
        title="Command center"
        description="A single view of the engineering scenarios, evidence status and human review gates. This is not a live patient caseload."
        action={
          <Button asChild>
            <Link href="/encounter"><ClipboardCheck size={16} aria-hidden="true" /> Open encounter</Link>
          </Button>
        }
      />

      <div className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-blue-100 bg-blue-50/80 px-4 py-3">
        <div className="flex items-center gap-3">
          <span className="flex size-9 items-center justify-center rounded-xl bg-white text-blue-700 shadow-sm">
            <ShieldAlert size={17} aria-hidden="true" />
          </span>
          <div>
            <p className="text-xs font-bold text-blue-950">Development workspace</p>
            <p className="mt-0.5 text-xs text-blue-800/80">All cases, source excerpts and values on this screen are synthetic fixtures.</p>
          </div>
        </div>
        <StatusBadge status="No clinical use" />
      </div>

      <div className="metric-grid mb-6">
        {metrics.map((metric) => {
          const Icon = metric.icon;
          const tone =
            metric.tone === "blue"
              ? "bg-blue-50 text-blue-700"
              : metric.tone === "amber"
                ? "bg-amber-50 text-amber-700"
                : metric.tone === "mint"
                  ? "bg-emerald-50 text-emerald-700"
                  : "bg-violet-50 text-violet-700";
          return (
            <Card key={metric.label}>
              <CardContent className="p-5">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <p className="text-xs font-medium text-slate-500">{metric.label}</p>
                    <p className="mt-2 text-[28px] font-semibold tracking-tight text-slate-950">{metric.value}</p>
                    <p className="mt-1 text-[11px] text-slate-400">{metric.detail}</p>
                  </div>
                  <span className={"flex size-10 items-center justify-center rounded-xl " + tone}>
                    <Icon size={18} aria-hidden="true" />
                  </span>
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1.65fr)_minmax(280px,0.9fr)]">
        <Card>
          <CardHeader className="gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <CardTitle>Scenario worklist</CardTitle>
              <CardDescription>Three fixed scenarios used to exercise M6–M8 gates.</CardDescription>
            </div>
            <span className="rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-semibold text-slate-600">3 fixtures</span>
          </CardHeader>
          <CardContent>
            <div className="mb-4 flex flex-col gap-2 sm:flex-row">
              <div className="relative min-w-0 flex-1">
                <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" aria-hidden="true" />
                <Input
                  aria-label="Search synthetic scenarios"
                  className="pl-9"
                  placeholder="Search ID, status or next step"
                  value={query}
                  onChange={(event) => setQuery(event.target.value)}
                />
              </div>
              <label className="sr-only" htmlFor="scenario-status">Filter by status</label>
              <select
                id="scenario-status"
                className="h-10 rounded-xl border border-slate-200 bg-white px-3 text-sm text-slate-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
                value={status}
                onChange={(event) => setStatus(event.target.value)}
              >
                <option value="all">All statuses</option>
                <option value="Awaiting local model">Awaiting local model</option>
                <option value="Evidence not found">Evidence not found</option>
                <option value="Data conflict">Data conflict</option>
              </select>
            </div>

            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Scenario</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="hide-small">Updated</TableHead>
                  <TableHead><span className="sr-only">Open</span></TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredCases.map((item) => (
                  <TableRow key={item.id}>
                    <TableCell>
                      <Link href={item.route} className="group block min-w-[180px]">
                        <span className="block text-xs font-bold text-slate-800 group-hover:text-blue-700">{item.title}</span>
                        <span className="mt-1 block font-mono text-[10px] text-slate-400">{item.id}</span>
                      </Link>
                    </TableCell>
                    <TableCell><StatusBadge status={item.status} /></TableCell>
                    <TableCell className="hide-small whitespace-nowrap text-xs text-slate-400">{item.updated}</TableCell>
                    <TableCell className="text-right">
                      <Link href={item.route} aria-label={"Open " + item.id} className="inline-flex size-8 items-center justify-center rounded-lg text-slate-400 hover:bg-blue-50 hover:text-blue-700">
                        <ArrowRight size={16} aria-hidden="true" />
                      </Link>
                    </TableCell>
                  </TableRow>
                ))}
                {filteredCases.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={4} className="py-8 text-center text-xs text-slate-500">
                      No synthetic scenarios match these filters.
                    </TableCell>
                  </TableRow>
                ) : null}
              </TableBody>
            </Table>
          </CardContent>
        </Card>

        <div className="space-y-4">
          <Card className="overflow-hidden">
            <div className="bg-gradient-to-br from-[#17294a] to-[#263e69] p-5 text-white">
              <div className="flex items-center justify-between">
                <span className="rounded-full border border-white/15 bg-white/10 px-2.5 py-1 text-[10px] font-bold uppercase tracking-[0.12em] text-blue-100">M8 gateway</span>
                <Clock3 size={17} className="text-blue-200" aria-hidden="true" />
              </div>
              <h2 className="mt-5 text-lg font-semibold">Local model check pending</h2>
              <p className="mt-2 text-xs leading-5 text-blue-100/80">The workstation Ollama service and installed model have not yet been smoke-tested.</p>
              <Link href="/encounter" className="mt-4 inline-flex items-center gap-2 text-xs font-semibold text-white hover:text-blue-200">
                View synthesis workspace <ArrowDownRight size={15} aria-hidden="true" />
              </Link>
            </div>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Governance status</CardTitle>
              <CardDescription>External approvals remain outside this software build.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex items-center justify-between gap-3">
                <span className="text-xs text-slate-600">Source rights verification</span>
                <StatusBadge status="External gate" />
              </div>
              <div className="flex items-center justify-between gap-3">
                <span className="text-xs text-slate-600">Clinical approval</span>
                <StatusBadge status="External gate" />
              </div>
              <div className="flex items-center justify-between gap-3">
                <span className="text-xs text-slate-600">Institutional clearance</span>
                <StatusBadge status="External gate" />
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </>
  );
}
