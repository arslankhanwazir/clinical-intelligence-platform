"use client";

import { useMemo, useState } from "react";
import { Search, SlidersHorizontal } from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusBadge } from "@/components/status-badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { evidenceRows } from "@/lib/demo-data";

export function EvidenceLibrary() {
  const [query, setQuery] = useState("");
  const [jurisdiction, setJurisdiction] = useState("all");
  const [language, setLanguage] = useState("all");

  const filtered = useMemo(() => {
    const normalized = query.trim().toLowerCase();
    return evidenceRows.filter((row) => {
      const matchesQuery =
        !normalized ||
        [row.sourceId, row.title, row.publisher, row.section, row.quote].some((value) =>
          value.toLowerCase().includes(normalized),
        );
      const matchesJurisdiction = jurisdiction === "all" || row.jurisdiction === jurisdiction;
      const matchesLanguage = language === "all" || row.language === language;
      return matchesQuery && matchesJurisdiction && matchesLanguage;
    });
  }, [query, jurisdiction, language]);

  return (
    <>
      <PageHeading
        eyebrow="Knowledge service · M7"
        title="Evidence ledger"
        description="Every displayed excerpt is linked to its synthetic source ID, version, page, section locator and content hash. No third-party guideline text is loaded."
      />

      <Card className="mb-5">
        <CardHeader>
          <div className="flex items-center gap-2">
            <SlidersHorizontal size={16} className="text-blue-600" aria-hidden="true" />
            <CardTitle>Source filters</CardTitle>
          </div>
          <CardDescription>Filter by source text, jurisdiction and language.</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid gap-3 md:grid-cols-[minmax(0,1fr)_180px_160px]">
            <div className="relative">
              <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" aria-hidden="true" />
              <Input
                aria-label="Search evidence sources"
                className="pl-9"
                placeholder="Search source, section or excerpt"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
              />
            </div>
            <div>
              <label htmlFor="evidence-jurisdiction" className="mb-1.5 block text-[11px] font-semibold text-slate-500">Jurisdiction</label>
              <select
                id="evidence-jurisdiction"
                className="h-10 w-full rounded-xl border border-slate-200 bg-white px-3 text-sm text-slate-700"
                value={jurisdiction}
                onChange={(event) => setJurisdiction(event.target.value)}
              >
                <option value="all">All jurisdictions</option>
                <option value="ZZ">ZZ · Synthetic</option>
              </select>
            </div>
            <div>
              <label htmlFor="evidence-language" className="mb-1.5 block text-[11px] font-semibold text-slate-500">Language</label>
              <select
                id="evidence-language"
                className="h-10 w-full rounded-xl border border-slate-200 bg-white px-3 text-sm text-slate-700"
                value={language}
                onChange={(event) => setLanguage(event.target.value)}
              >
                <option value="all">All languages</option>
                <option value="en">English</option>
              </select>
            </div>
          </div>
        </CardContent>
      </Card>

      <div className="mb-4 flex items-center justify-between gap-3">
        <p className="text-xs font-semibold text-slate-700">{filtered.length} source sections</p>
        <StatusBadge status="Synthetic fixture" />
      </div>

      <div className="space-y-4">
        {filtered.map((row) => (
          <Card key={row.locator}>
            <CardContent className="p-5">
              <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <StatusBadge status={row.status} />
                    <span className="font-mono text-[10px] text-slate-400">{row.sourceId}</span>
                  </div>
                  <h2 className="mt-3 text-sm font-semibold text-slate-900">{row.title}</h2>
                  <p className="mt-1 text-xs text-slate-500">{row.publisher}</p>
                </div>
                <div className="grid grid-cols-2 gap-2 sm:grid-cols-4 lg:min-w-[390px]">
                  {[
                    ["Version", row.version],
                    ["Jurisdiction", row.jurisdiction],
                    ["Language", row.language.toUpperCase()],
                    ["Page", String(row.page)],
                  ].map(([label, value]) => (
                    <div key={label} className="rounded-xl border border-slate-100 bg-slate-50/70 p-2.5">
                      <p className="text-[10px] text-slate-400">{label}</p>
                      <p className="mt-1 text-[11px] font-semibold text-slate-700">{value}</p>
                    </div>
                  ))}
                </div>
              </div>

              <div className="mt-4 rounded-xl border border-slate-100 bg-slate-50/80 p-4">
                <p className="text-[10px] font-bold uppercase tracking-[0.12em] text-slate-400">{row.section}</p>
                <blockquote className="mt-2 text-xs leading-6 text-slate-700">“{row.quote}”</blockquote>
              </div>

              <div className="mt-4 flex flex-col gap-2 border-t border-slate-100 pt-3 sm:flex-row sm:items-center sm:justify-between">
                <div className="flex flex-wrap gap-x-4 gap-y-1 font-mono text-[10px] text-slate-400">
                  <span>Locator: {row.locator}</span>
                  <span>Page: {row.page}</span>
                </div>
                <span className="text-[10px] font-semibold text-emerald-700">Fixture rights: project-authored</span>
              </div>
            </CardContent>
          </Card>
        ))}
        {filtered.length === 0 ? (
          <Card><CardContent className="p-8 text-center">
            <p className="text-sm font-semibold text-slate-700">No evidence sections found</p>
            <p className="mt-1 text-xs text-slate-500">The system does not invent a source or citation when a search has no match.</p>
          </CardContent></Card>
        ) : null}
      </div>
    </>
  );
}
