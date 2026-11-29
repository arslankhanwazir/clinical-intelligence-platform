"use client";

import { useState, type ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  BookOpenCheck,
  CalendarClock,
  ChevronDown,
  Command,
  FileCheck2,
  LayoutDashboard,
  Menu,
  ShieldCheck,
  Sparkles,
  X,
  type LucideIcon,
} from "lucide-react";

const navigation: Array<{ label: string; href: string; icon: LucideIcon; section: string }> = [
  { label: "Command center", href: "/command-center", icon: LayoutDashboard, section: "Workspace" },
  { label: "Encounter", href: "/encounter", icon: Activity, section: "Workspace" },
  { label: "Patient timeline", href: "/timeline", icon: CalendarClock, section: "Workspace" },
  { label: "Evidence ledger", href: "/evidence", icon: BookOpenCheck, section: "Knowledge" },
  { label: "Review queue", href: "/reviews", icon: FileCheck2, section: "Knowledge" },
  { label: "Admin & security", href: "/admin", icon: ShieldCheck, section: "Governance" },
];

function NavigationLinks({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();

  return (
    <nav aria-label="Main navigation" className="mt-8 space-y-6">
      {["Workspace", "Knowledge", "Governance"].map((section) => (
        <div key={section}>
          <p className="mb-2 px-3 text-[10px] font-bold uppercase tracking-[0.18em] text-slate-500">
            {section}
          </p>
          <div className="space-y-1">
            {navigation
              .filter((item) => item.section === section)
              .map((item) => {
                const Icon = item.icon;
                const active = pathname === item.href;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    aria-current={active ? "page" : undefined}
                    onClick={onNavigate}
                    className="sidebar-link"
                  >
                    <Icon aria-hidden="true" size={17} strokeWidth={1.8} />
                    <span>{item.label}</span>
                  </Link>
                );
              })}
          </div>
        </div>
      ))}
    </nav>
  );
}

export function WorkspaceShell({ children }: { children: ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const pathname = usePathname();
  const current = navigation.find((item) => item.href === pathname);

  return (
    <div className="workspace-grid">
      <a className="skip-link" href="#main-content">Skip to main content</a>

      <aside className="sidebar px-4 py-6">
        <Link href="/command-center" className="flex items-center gap-3 px-2" aria-label="NORTHSTAR command center">
          <span className="flex size-10 items-center justify-center rounded-xl border border-white/10 bg-white/10 text-blue-200">
            <Command size={20} aria-hidden="true" />
          </span>
          <span className="min-w-0">
            <span className="block text-sm font-bold tracking-[0.17em] text-white">NORTHSTAR</span>
            <span className="mt-0.5 block text-[10px] font-medium tracking-wide text-slate-400">Clinical intelligence workspace</span>
          </span>
        </Link>

        <div className="mt-7 rounded-xl border border-blue-300/15 bg-blue-400/10 px-3 py-3">
          <div className="flex items-center gap-2 text-xs font-semibold text-blue-100">
            <Sparkles size={14} aria-hidden="true" />
            Synthetic development
          </div>
          <p className="mt-1.5 text-[11px] leading-4 text-slate-400">
            Demo environment · no real patient data
          </p>
        </div>

        <NavigationLinks />

        <div className="mt-auto border-t border-white/10 pt-4">
          <div className="flex items-center justify-between rounded-xl px-2 py-2">
            <div>
              <p className="text-xs font-semibold text-slate-200">Local workspace</p>
              <p className="mt-1 text-[10px] text-slate-500">Build M9 · Preview</p>
            </div>
            <span className="size-2 rounded-full bg-emerald-400 shadow-[0_0_0_4px_rgba(52,211,153,0.12)]" aria-label="UI preview loaded" />
          </div>
        </div>
      </aside>

      <div className="main-column">
        <header className="topbar">
          <div className="flex min-w-0 items-center gap-3">
            <div className="mobile-nav">
              <button
                type="button"
                aria-label={mobileOpen ? "Close navigation" : "Open navigation"}
                aria-expanded={mobileOpen}
                aria-controls="mobile-navigation"
                onClick={() => setMobileOpen((value) => !value)}
                className="flex size-10 items-center justify-center rounded-xl border border-slate-200 bg-white text-slate-700"
              >
                {mobileOpen ? <X size={18} /> : <Menu size={18} />}
              </button>
            </div>
            <div className="min-w-0">
              <p className="truncate text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">
                Northstar <span className="px-1 text-slate-300">/</span> {current?.section ?? "Workspace"}
              </p>
              <p className="mt-0.5 truncate text-sm font-semibold text-slate-800">
                {current?.label ?? "Clinical intelligence"}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <span className="hide-small inline-flex items-center gap-2 rounded-full border border-amber-200 bg-amber-50 px-3 py-1.5 text-[11px] font-semibold text-amber-900">
              <span className="size-1.5 rounded-full bg-amber-500" />
              Synthetic only
            </span>
            <div className="flex items-center gap-2 rounded-full border border-slate-200 bg-white py-1 pl-1 pr-2.5">
              <span className="flex size-7 items-center justify-center rounded-full bg-blue-100 text-[10px] font-bold text-blue-800">SD</span>
              <span className="hide-small text-xs font-semibold text-slate-700">Demo reviewer</span>
              <ChevronDown size={13} className="hide-small text-slate-400" aria-hidden="true" />
            </div>
          </div>
        </header>

        {mobileOpen ? (
          <div id="mobile-navigation" className="fixed inset-0 z-40 bg-slate-950/40 md:hidden" role="presentation" onClick={() => setMobileOpen(false)}>
            <div className="h-full w-[min(84vw,300px)] bg-[#101c32] px-4 py-6 shadow-2xl" onClick={(event) => event.stopPropagation()}>
              <div className="flex items-center justify-between px-2">
                <span className="text-sm font-bold tracking-[0.17em] text-white">NORTHSTAR</span>
                <button type="button" aria-label="Close navigation" onClick={() => setMobileOpen(false)} className="rounded-lg p-2 text-slate-300 hover:bg-white/10">
                  <X size={18} />
                </button>
              </div>
              <NavigationLinks onNavigate={() => setMobileOpen(false)} />
            </div>
          </div>
        ) : null}

        <main id="main-content" className="workspace-content">
          {children}
          <footer className="mt-10 flex flex-col gap-2 border-t border-slate-200/80 pt-4 text-[11px] text-slate-400 sm:flex-row sm:items-center sm:justify-between">
            <span>NORTHSTAR · Clinical intelligence workspace</span>
            <span>Engineering preview · Synthetic data only · No clinical use</span>
          </footer>
        </main>
      </div>
    </div>
  );
}
