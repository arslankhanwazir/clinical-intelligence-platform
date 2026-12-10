"use client";

import { SessionControl } from "@/components/session-control";
import Link from "next/link";
import { motion, useReducedMotion } from "motion/react";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";
import {
  Activity, Bell, BookOpen, CalendarClock, ChevronDown, ClipboardCheck,
  FileCheck2, LayoutDashboard, LockKeyhole, Menu, Network, Search,
  Settings2, ShieldCheck, Users, Workflow, X
} from "lucide-react";
import { demoEncounters, demoEvidence, demoPatients } from "@/lib/demo-data";

const navigation = [
  { label: "Command Center", href: "/", icon: LayoutDashboard, group: "WORKSPACE" },
  { label: "Patients", href: "/patients", icon: Users, group: "WORKSPACE" },
  { label: "Encounters", href: "/encounters", icon: CalendarClock, group: "WORKSPACE" },
  { label: "Review Queue", href: "/review-queue", icon: ClipboardCheck, group: "WORKSPACE" },
  { label: "Evidence Library", href: "/evidence-library", icon: BookOpen, group: "CLINICAL SYSTEMS" },
  { label: "Rule Packs", href: "/rule-packs", icon: Workflow, group: "CLINICAL SYSTEMS" },
  { label: "Integrations", href: "/integrations", icon: Network, group: "PLATFORM" },
  { label: "Evaluation", href: "/evaluation", icon: Activity, group: "PLATFORM" },
  { label: "Audit & Security", href: "/audit-security", icon: ShieldCheck, group: "GOVERNANCE" },
  { label: "Administration", href: "/administration", icon: Settings2, group: "GOVERNANCE" }
] as const;

function Sidebar({ open, onClose }: { open: boolean; onClose: () => void }) {
  const pathname = usePathname();
  const reduceMotion = useReducedMotion();
  const groups = ["WORKSPACE", "CLINICAL SYSTEMS", "PLATFORM", "GOVERNANCE"];
  return (
    <>
      {open ? <button className="sidebar-overlay" aria-label="Close navigation" onClick={onClose} /> : null}
      <aside className={open ? "sidebar sidebar-open" : "sidebar"} aria-label="Primary navigation">
        <div className="sidebar-brand">
          <div className="brand-lockup">
            <div className="brand-card" role="img" aria-label="SYNTELIO" style={{ backgroundImage: "url(/brand/syntelio-wordmark.png)" }} />
            <div className="brand-sub">Clinical Intelligence Platform</div>
          </div>
          <button className="ml-auto mobile-only text-slate-300" aria-label="Close navigation" onClick={onClose}><X size={18} /></button>
        </div>
        <div className="px-2">
          {groups.map((group) => (
            <div key={group}>
              <div className="nav-group-label">{group}</div>
              {navigation.filter((item) => item.group === group).map((item) => {
                const Icon = item.icon;
                const active = item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
                return (
                  <Link key={item.href} href={item.href} className={`nav-link nav-link-${item.group.toLowerCase().replace(/\s+/g, "-")}`} aria-current={active ? "page" : undefined} onClick={onClose}>
                    {active ? <motion.span layoutId="nav-active-pill" className="nav-active-pill" aria-hidden="true" transition={reduceMotion ? { duration: 0 } : { type: "spring", stiffness: 420, damping: 36 }} /> : null}
                    <Icon size={16} strokeWidth={1.8} /><span>{item.label}</span>
                  </Link>
                );
              })}
            </div>
          ))}
        </div>
        <div className="sidebar-bottom">
          <div className="tenant-mini">
            <div className="flex items-center gap-2.5">
              <div className="tenant-avatar">DC</div>
              <div className="min-w-0">
                <div className="text-xs font-bold text-white">Demo Clinic</div>
                <div className="truncate text-[10px] text-slate-400">Synthetic tenant · ZZ</div>
              </div>
              <ChevronDown size={14} className="ml-auto text-slate-400" />
            </div>
          </div>
          <div className="mt-3 flex items-center gap-2 px-2 text-[10px] text-slate-400">
            <LockKeyhole size={12} /> Synthetic workspace · no live data
          </div>
        </div>
      </aside>
    </>
  );
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const reduceMotion = useReducedMotion();
  const router = useRouter();
  const searchRef = useRef<HTMLInputElement>(null);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [isOffline, setIsOffline] = useState(false);
  const normalized = query.trim().toLowerCase();
  const matches = useMemo(() => {
    const pages = navigation.map((item) => ({ label: item.label, href: item.href, detail: "Navigate to section" }));
    if (!normalized) return pages.slice(0, 5);
    const patients = demoPatients.map((item) => ({ label: item.name, href: `/patients/${item.id}`, detail: item.id }));
    const encounters = demoEncounters.map((item) => ({ label: item.id, href: "/encounters/" + item.id, detail: item.nextAction }));
    const evidence = demoEvidence.map((item) => ({ label: item.title, href: "/evidence-library", detail: item.id }));
    return [...pages, ...patients, ...encounters, ...evidence]
      .filter((item) => (item.label + " " + item.detail).toLowerCase().includes(normalized))
      .slice(0, 8);
  }, [normalized]);

  useEffect(() => {
    const handleKey = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setPaletteOpen(true);
        requestAnimationFrame(() => searchRef.current?.focus());
      }
      if (event.key === "Escape") setPaletteOpen(false);
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, []);

  useEffect(() => {
    setPaletteOpen(false);
    setQuery("");
  }, [pathname]);

  useEffect(() => {
    const syncNetworkStatus = () => {
      setIsOffline(typeof navigator !== "undefined" ? !navigator.onLine : false);
    };
    syncNetworkStatus();
    window.addEventListener("online", syncNetworkStatus);
    window.addEventListener("offline", syncNetworkStatus);
    return () => {
      window.removeEventListener("online", syncNetworkStatus);
      window.removeEventListener("offline", syncNetworkStatus);
    };
  }, []);

  const selectResult = (href: string) => {
    router.push(href);
    setPaletteOpen(false);
    setMobileOpen(false);
  };

  return (
    <div className="app-frame flex">
      <Sidebar open={mobileOpen} onClose={() => setMobileOpen(false)} />
      <div className="workspace min-w-0">
        <header className="topbar">
          <div className="flex min-w-0 flex-1 items-center gap-3">
            <button className="button button-secondary mobile-only !px-2.5" aria-label="Open navigation" onClick={() => setMobileOpen(true)}><Menu size={17} /></button>
            <div className="top-search relative">
              <Search size={16} className="shrink-0" />
              <input
                ref={searchRef}
                aria-label="Search patients, encounters and evidence"
                placeholder="Search patients, encounters, evidence..."
                value={query}
                onFocus={() => setPaletteOpen(true)}
                onChange={(event) => setQuery(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter" && matches[0]) selectResult(matches[0].href);
                }}
              />
              <kbd>Ctrl K</kbd>
              {paletteOpen ? (
                <div className="absolute left-0 right-0 top-[calc(100%+9px)] z-50 overflow-hidden rounded-xl border border-boundary bg-white shadow-2xl">
                  <div className="border-b border-slate-100 px-3 py-2 text-[10px] font-extrabold uppercase tracking-wider text-slate-400">Quick navigation · synthetic records</div>
                  {matches.length ? matches.map((item, index) => (
                    <button key={item.label + index} className="flex w-full items-center justify-between gap-3 px-3 py-2.5 text-left hover:bg-slate-50" onClick={() => selectResult(item.href)}>
                      <span className="text-xs font-bold text-ink">{item.label}</span>
                      <span className="truncate text-[10px] text-muted">{item.detail}</span>
                    </button>
                  )) : <div className="px-3 py-5 text-center text-xs text-muted">No matching synthetic record.</div>}
                  <div className="border-t border-slate-100 px-3 py-2 text-[10px] text-muted">Press Esc to close</div>
                </div>
              ) : null}
            </div>
          </div>
          <div className="flex shrink-0 items-center gap-3">
            <span className="hidden rounded-md border border-[#d8e6ff] bg-[#f0f5ff] px-2 py-1 text-[9px] font-extrabold tracking-wider text-[#315fc6] sm:inline-flex">SYNTHETIC DEMO</span>
            <SessionControl />
            <button className="button button-quiet !px-2" aria-label="Notifications are disabled in demo"><Bell size={17} /><span className="hide-small text-[11px]">Notifications</span></button>
            <div className="flex items-center gap-2 border-l border-slate-200 pl-3">
              <div className="avatar !h-8 !w-8 !rounded-full">DC</div>
              <div className="hidden sm:block">
                <div className="text-[11px] font-extrabold text-ink">Demo Clinician</div>
                <div className="text-[10px] text-muted">Clinician · Demo tenant</div>
              </div>
              <ChevronDown size={14} className="text-muted" />
            </div>
          </div>
        </header>
        <main id="main-content" className="content">
          <a href="#main-content" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-[100] focus:rounded-md focus:bg-white focus:p-3">Skip to main content</a>
          <div className="demo-ribbon">
            <FileCheck2 size={15} />
            <span>DEMO DATA ONLY — Every patient, encounter, observation and evidence item below is synthetic. No live clinical system is connected.</span>
          </div>
          {isOffline ? (
            <div role="status" className="glass-panel mt-3 p-3 text-xs leading-relaxed">
              <strong>Offline:</strong> Browser network connection lost. Cached views only; live API actions are unavailable until reconnected.
            </div>
          ) : null}
          <motion.div key={pathname} className="route-enter" initial={reduceMotion ? false : { y: 12 }} animate={{ y: 0 }} transition={{ duration: reduceMotion ? 0 : 0.45, ease: [0.2, 0.8, 0.2, 1] }}>
            {children}
          </motion.div>
          <footer className="mt-10 flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 pt-4 text-[10px] text-slate-600">
            <span>NORTHSTAR Clinical Intelligence · Synthetic demonstrator</span>
            <span>Not for diagnosis, treatment or patient care · Build M9</span>
          </footer>
        </main>
      </div>
    </div>
  );
}
