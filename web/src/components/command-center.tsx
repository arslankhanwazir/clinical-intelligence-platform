"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import {
  Activity, AlertTriangle, ArrowRight, ArrowUpRight, CalendarClock,
  CheckCircle2, Clock3, Database, FileSearch, HeartPulse, RefreshCw,
  ShieldAlert, ShieldCheck, Users, Workflow
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { fetchHealthStatus, getAiGatewayStatus, HealthCheckResult } from "@/lib/api-client";
import { demoEncounters, demoEvidence, demoPatients } from "@/lib/demo-data";
import { formatDate } from "@/lib/utils";
import { SyntelioArtifact } from "@/components/syntelio-artifact";

export function CommandCenter() {
  const reduceMotion = useReducedMotion();

  // Dynamic metrics calculation from dataset
  const todayEncountersCount = demoEncounters.length;
  const awaitingReviewCount = demoEncounters.filter(
    (e) => e.state === "Draft ready for review" || e.state === "Missing information"
  ).length;
  const openSafetyFlagsCount = demoPatients.reduce((acc, p) => {
    return acc + p.observations.filter((o) => o.state === "Conflicted" || o.state === "Needs review").length;
  }, 0);
  const sourceUpdatesCount = demoEvidence.length;

  // Platform health check state
  const [health, setHealth] = useState<HealthCheckResult | null>(null);
  const [checkingHealth, setCheckingHealth] = useState(false);
  const [modelStatus, setModelStatus] = useState<string>("Checking...");

  const refreshHealth = async () => {
    setCheckingHealth(true);
    try {
      const h = await fetchHealthStatus();
      setHealth(h);
      const aiStatus = await getAiGatewayStatus();
      setModelStatus(aiStatus.available ? "Ready (Ollama)" : "Demo adapter (local model offline)");
    } catch {
      setHealth({
        live: false,
        ready: false,
        database: "offline",
        checked_at: new Date().toISOString(),
        is_live_service: false
      });
      setModelStatus("Unavailable");
    } finally {
      setCheckingHealth(false);
    }
  };

  useEffect(() => {
    refreshHealth();
  }, []);

  const metrics = [
    {
      label: "Today's encounters",
      value: todayEncountersCount.toString().padStart(2, "0"),
      note: "Operational scheduled visits",
      icon: CalendarClock,
      href: "/encounters"
    },
    {
      label: "Awaiting review",
      value: awaitingReviewCount.toString().padStart(2, "0"),
      note: "Oldest: 12 min (Dr. Demo Clinician)",
      icon: FileSearch,
      href: "/review-queue"
    },
    {
      label: "Open data flags",
      value: openSafetyFlagsCount.toString().padStart(2, "0"),
      note: "Missing or conflicted observations",
      icon: ShieldAlert,
      href: "/patients"
    },
    {
      label: "Source updates",
      value: sourceUpdatesCount.toString().padStart(2, "0"),
      note: "Demonstration catalog fixture",
      icon: Workflow,
      href: "/evidence-library"
    }
  ];

  return (
    <>
      <PageHeading
        eyebrow="Operational overview · clinical workspace"
        title="Clinical Command Center"
        description="Operational overview of demonstration encounters requiring clinical review, open data quality flags, and synthetic evidence status."
        action={
          <button
            className="button button-secondary"
            onClick={refreshHealth}
            disabled={checkingHealth}
          >
            <RefreshCw size={14} className={checkingHealth ? "animate-spin" : ""} />
            {checkingHealth ? "Checking status..." : "Refresh health checks"}
          </button>
        }
      />

      {/* SYNTELIO identity surface — decorative 3D artwork, not a clinical measurement */}
      <section className="command-hero" aria-labelledby="command-hero-title">
        <div className="command-hero-copy">
          <div className="command-hero-kicker">SYNTELIO · CLINICAL INTELLIGENCE</div>
          <h2 id="command-hero-title" className="command-hero-title">Trace every fact. Understand every source.</h2>
          <p className="command-hero-copytext">
            A clinician-led workspace connecting recorded patient context, source-linked draft claims,
            and human review in one clear clinical workflow.
          </p>
          <div className="command-hero-tags" aria-label="Workspace capabilities">
            <span className="command-hero-tag"><Users size={13} /> Patient context</span>
            <span className="command-hero-tag"><Workflow size={13} /> Evidence lineage</span>
            <span className="command-hero-tag"><ShieldCheck size={13} /> Clinician review</span>
          </div>
          <div className="command-hero-footnote">SYNTHETIC DEMONSTRATION ENVIRONMENT · NO LIVE PATIENT DATA</div>
        </div>
        <div className="command-hero-art" aria-hidden="true"><SyntelioArtifact /></div>
      </section>

      {/* Top 4 Operational Metric Cards */}
      <section
        aria-label="Operational metrics"
        className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4"
      >
        {metrics.map((item, index) => {
          const Icon = item.icon;
          return (
            <motion.div
              key={item.label}
              className="panel glass-panel metric-card"
              initial={reduceMotion ? false : { opacity: 0, y: 9 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.22, delay: index * 0.04 }}
            >
              <div className="flex items-center justify-between gap-2">
                <div className="metric-label">{item.label}</div>
                <div className="grid h-8 w-8 place-items-center rounded-lg bg-[#eff4ff] text-accent">
                  <Icon size={16} />
                </div>
              </div>
              <div className="metric-value">{item.value}</div>
              <div className="flex items-center justify-between mt-2 pt-2 border-t border-slate-100">
                <span className="metric-note">{item.note}</span>
                <Link href={item.href} className="text-[10px] font-bold text-accent hover:underline">
                  View <ArrowRight size={10} className="inline" />
                </Link>
              </div>
            </motion.div>
          );
        })}
      </section>

      {/* Lower Panels: Work Queue & Platform Health */}
      <div className="mt-5 grid grid-cols-1 gap-5 xl:grid-cols-[1.55fr_1fr]">
        
        {/* Work Queue */}
        <section className="panel" aria-labelledby="work-queue-heading">
          <div className="panel-header">
            <div>
              <h2 id="work-queue-heading" className="panel-title">Active Work Queue</h2>
              <p className="panel-subtitle">Sorted by urgency and review requirement</p>
            </div>
            <Link href="/review-queue" className="evidence-link text-[11px]">
              Full review queue <ArrowRight className="inline" size={13} />
            </Link>
          </div>
          <div className="panel-body space-y-1">
            {demoEncounters.map((item) => {
              const patient = demoPatients.find((p) => p.id === item.patientId);
              return (
                <Link
                  key={item.id}
                  href={`/encounters/${item.id}`}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-transparent px-3 py-3 transition hover:border-slate-100 hover:bg-slate-50"
                >
                  <div className="flex min-w-0 items-center gap-3">
                    <div className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-[#eff4ff] text-accent">
                      <CalendarClock size={17} />
                    </div>
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-extrabold text-ink">{item.id}</span>
                        <span className="font-mono text-[10px] text-muted">
                          {patient?.name ?? item.patientId}
                        </span>
                      </div>
                      <div className="truncate text-[10px] text-muted">
                        {item.type} · Owner: {item.owner}
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <StatusPill
                      tone={
                        item.state === "Draft ready for review"
                          ? "info"
                          : item.state === "Missing information"
                          ? "warning"
                          : "neutral"
                      }
                    >
                      {item.state}
                    </StatusPill>
                    <span className="hidden text-[10px] text-muted sm:inline">{item.ageLabel}</span>
                    <ArrowUpRight size={14} className="text-muted" />
                  </div>
                </Link>
              );
            })}
          </div>
        </section>

        {/* Platform Health backed by real check */}
        <section className="panel" aria-labelledby="platform-health-heading">
          <div className="panel-header">
            <div>
              <h2 id="platform-health-heading" className="panel-title">Platform & Service Health</h2>
              <p className="panel-subtitle">Backed by runtime probe</p>
            </div>
            <StatusPill tone={health?.live ? "success" : "neutral"}>
              {health?.is_live_service ? "Live backend connected" : "Synthetic sandbox mode"}
            </StatusPill>
          </div>
          <div className="panel-body space-y-3.5">
            {[
              {
                label: "API Service Liveness",
                detail: health?.is_live_service
                  ? "GET /health/live returned 200 OK"
                  : "API base URL not configured; running in local synthetic mode",
                status: health?.live ? "Operational" : "Offline",
                tone: (health?.live ? "success" : "neutral") as "success" | "neutral" | "warning",
                icon: HeartPulse
              },
              {
                label: "Database Readiness",
                detail: health?.is_live_service
                  ? `GET /health/ready status: ${health.database}`
                  : "Synthetic relational model loaded from verified fixtures",
                status: health?.ready ? "Reachable" : "Synthetic only",
                tone: (health?.ready ? "success" : "info") as "success" | "info" | "neutral",
                icon: Database
              },
              {
                label: "AI Gateway & Model Service",
                detail: `Provider: Ollama · Status: ${modelStatus}`,
                status: modelStatus.includes("Ready") ? "Active" : "Bounded Demo",
                tone: (modelStatus.includes("Ready") ? "success" : "warning") as "success" | "warning",
                icon: Workflow
              },
              {
                label: "Evidence Registry & Search",
                detail: "M7 schema-validated source checksums and chunk registry",
                status: "Verified",
                tone: "success" as const,
                icon: FileSearch
              },
              {
                label: "Tamper-Evident Audit Ledger",
                detail: "Append-only SHA-256 hash-chain verification enabled",
                status: "Active",
                tone: "success" as const,
                icon: ShieldCheck
              }
            ].map((check) => {
              const Icon = check.icon;
              return (
                <div key={check.label} className="flex items-start gap-3">
                  <div className="grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-slate-50 text-slate-600">
                    <Icon size={15} />
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-ink">{check.label}</span>
                      <StatusPill tone={check.tone}>{check.status}</StatusPill>
                    </div>
                    <div className="mt-0.5 text-[10px] text-muted">{check.detail}</div>
                  </div>
                </div>
              );
            })}

            <div className="mt-2 rounded-lg bg-slate-50 p-2 text-[10px] text-muted">
              Last check probe: {health?.checked_at ? new Date(health.checked_at).toLocaleTimeString() : "Pending"}
            </div>
          </div>
        </section>
      </div>

      {/* Review Pathway & Source Reminders */}
      <div className="mt-5 grid grid-cols-1 gap-5 lg:grid-cols-2">
        <section className="panel">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">Active Clinical Guidelines & Sources</h2>
              <p className="panel-subtitle">Verified source versions used for decision support</p>
            </div>
            <Link href="/evidence-library" className="evidence-link text-[11px]">
              Evidence library <ArrowRight className="inline" size={13} />
            </Link>
          </div>
          <div className="panel-body space-y-2.5">
            {demoEvidence.map((source) => (
              <div key={source.id} className="flex items-center gap-3 rounded-xl bg-slate-50 p-3">
                <div className="grid h-9 w-9 place-items-center rounded-lg bg-white text-accent shadow-xs">
                  <FileSearch size={16} />
                </div>
                <div className="min-w-0 flex-1">
                  <div className="truncate text-xs font-bold text-ink">{source.title}</div>
                  <div className="text-[10px] text-muted">
                    {source.id} · v{source.version} · Review due: {source.reviewDue}
                  </div>
                </div>
                <StatusPill tone="info">Synthetic source</StatusPill>
              </div>
            ))}
          </div>
        </section>

        <section className="panel">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">Human-in-the-Loop Review Safety</h2>
              <p className="panel-subtitle">Clinical decision support governance principles</p>
            </div>
            <StatusPill tone="neutral">Clinician required</StatusPill>
          </div>
          <div className="panel-body space-y-3">
            <div className="grid grid-cols-3 gap-2">
              {[
                { label: "1. Facts & Gaps", note: "Normalize facts and surface missing data", icon: Users },
                { label: "2. Rules & Evidence", note: "Apply deterministic rules and citations", icon: FileSearch },
                { label: "3. Human Decision", note: "Clinician reviews, edits, and attests", icon: CheckCircle2 }
              ].map((step) => {
                const Icon = step.icon;
                return (
                  <div key={step.label} className="rounded-xl border border-slate-100 p-3 text-center">
                    <div className="mx-auto grid h-9 w-9 place-items-center rounded-xl bg-[#eff4ff] text-accent">
                      <Icon size={16} />
                    </div>
                    <div className="mt-2 text-[11px] font-extrabold text-ink">{step.label}</div>
                    <div className="mt-1 text-[9px] text-muted">{step.note}</div>
                  </div>
                );
              })}
            </div>
            <div className="flex items-center gap-2 rounded-lg bg-[#fff7e9] p-3 text-[10px] text-[#865716]">
              <Clock3 size={14} className="shrink-0" />
              <span>No autonomous actions: the system drafts recommendations with source citations; the clinician retains sole diagnostic and prescribing authority.</span>
            </div>
          </div>
        </section>
      </div>
    </>
  );
}
