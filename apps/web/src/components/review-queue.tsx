"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { ArrowRight, ClipboardCheck, Filter, Info } from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { demoCases } from "@/lib/demo-data";

export function ReviewQueue() {
  const [filter, setFilter] = useState("all");
  const [query, setQuery] = useState("");

  const rows = useMemo(() => {
    const search = query.trim().toLowerCase();
    return demoCases.filter((item) => {
      const matchesSearch =
        !search || [item.id, item.title, item.status, item.nextStep].some((value) => value.toLowerCase().includes(search));
      const matchesFilter =
        filter === "all" ||
        (filter === "pending" && item.status === "Awaiting local model") ||
        (filter === "blocked" && item.status !== "Awaiting local model");
      return matchesSearch && matchesFilter;
    });
  }, [filter, query]);

  return (
    <>
      <PageHeading
        eyebrow="Human oversight · M8"
        title="Review queue"
        description="A preview of the human review gate and its abstention states. No clinical approval is created from this static demo."
      />

      <div className="mb-5 rounded-2xl border border-amber-200 bg-amber-50 p-4">
        <div className="flex items-start gap-3">
          <Info size={17} className="mt-0.5 shrink-0 text-amber-800" aria-hidden="true" />
          <div>
            <p className="text-xs font-bold text-amber-950">Demo queue, not a clinical worklist</p>
            <p className="mt-1 text-xs leading-5 text-amber-900/80">
              These items are engineering fixtures. A real reviewer, signed approval artifact and source-rights check are not simulated here.
            </p>
          </div>
        </div>
      </div>

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between gap-3">
            <div>
              <CardTitle>Scenario review status</CardTitle>
              <CardDescription>Search and filter the fixed synthetic cases.</CardDescription>
            </div>
            <span className="flex size-10 items-center justify-center rounded-xl bg-blue-50 text-blue-700">
              <ClipboardCheck size={18} aria-hidden="true" />
            </span>
          </div>
        </CardHeader>
        <CardContent>
          <div className="mb-5 flex flex-col gap-3 sm:flex-row">
            <div className="min-w-0 flex-1">
              <Input
                aria-label="Search review scenarios"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Search scenario ID or status"
              />
            </div>
            <div className="flex flex-wrap gap-2" aria-label="Review status filters">
              {[
                ["all", "All"],
                ["pending", "Waiting"],
                ["blocked", "Blocked / abstain"],
              ].map(([value, label]) => (
                <Button
                  key={value}
                  variant={filter === value ? "subtle" : "secondary"}
                  size="sm"
                  aria-pressed={filter === value}
                  onClick={() => setFilter(value)}
                >
                  <Filter size={13} aria-hidden="true" /> {label}
                </Button>
              ))}
            </div>
          </div>

          <div className="space-y-3">
            {rows.map((item) => (
              <article key={item.id} className="flex flex-col gap-3 rounded-xl border border-slate-100 p-4 md:flex-row md:items-center md:justify-between">
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <StatusBadge status={item.status} />
                    <span className="font-mono text-[10px] text-slate-400">{item.id}</span>
                  </div>
                  <h2 className="mt-2 text-sm font-semibold text-slate-800">{item.title}</h2>
                  <p className="mt-1 max-w-2xl text-xs leading-5 text-slate-500">{item.nextStep}</p>
                </div>
                <Link href={item.route} className="inline-flex h-9 shrink-0 items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-3 text-xs font-semibold text-slate-700 hover:bg-slate-50">
                  Inspect fixture <ArrowRight size={14} aria-hidden="true" />
                </Link>
              </article>
            ))}
            {rows.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-200 py-10 text-center text-xs text-slate-500">
                No items match the current filters.
              </div>
            ) : null}
          </div>
        </CardContent>
      </Card>
    </>
  );
}
