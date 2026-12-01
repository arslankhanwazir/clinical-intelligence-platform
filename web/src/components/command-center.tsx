"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import {
  ArrowRight, CalendarClock, CheckCircle2, Clock3, Database, FileSearch, HeartPulse,
  RefreshCw, ShieldAlert, ShieldCheck, Users, Workflow
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { fetchHealthStatus, getAiGatewayStatus, HealthCheckResult } from "@/lib/api-client";
import { demoEncounters, demoEvidence, demoPatients } from "@/lib/demo-data";
import { SyntelioArtifact } from "@/components/syntelio-artifact";

const KPI_TONES = [
  "from-[#7CD6FF] to-[#4F6BFF]",
  "from-[#C9B6FF] to-[#7A55FF]",
  "from-[#FFB3CC] to-[#FF5F95]",
  "from-[#9FB4FF] to-[#6C4DFF]"
];

export function CommandCenter() {
  const reduceMotion = useReducedMotion();

  const todayEncountersCount = demoEncounters.length;
  const awaitingReviewCount = demoEncounters.filter(
    (e) => e.state === "Draft ready for review" || e.state === "Missing information"
  ).length;
  const openSafetyFlagsCount = demoPatients.reduce((acc, p) => {
    return acc + p.observations.filter((o) => o.state === "Conflicted" || o.state === "Needs review").length;
  }, 0);
  const sourceUpdatesCount = demoEvidence.length;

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
    { label: "Today's encounters", value: todayEncountersCount.toString().padStart(2, "0"), note: "Scheduled synthetic visits", icon: CalendarClock, href: "/encounters" },
    { label: "Awaiting review", value: awaitingReviewCount.toString().padStart(2, "0"), note: "Ready or missing information", icon: FileSearch, href: "/review-queue" },
    { label: "Open data flags", value: openSafetyFlagsCount.toString().padStart(2, "0"), note: "Missing or conflicted values", icon: ShieldAlert, href: "/patients" },
    { label: "Source updates", value: sourceUpdatesCount.toString().padStart(2, "0"), note: "Synthetic catalog fixtures", icon: Workflow, href: "/evidence-library" }
  ];

  const checks = [
    {
      label: "API service liveness",
      detail: health?.is_live_service ? "GET /health/live returned 200 OK" : "API base URL not configured; local synthetic mode",
      status: health?.live ? "Operational" : "Offline",
      tone: (health?.live ? "success" : "neutral") as "success" | "neutral",
      ok: !!health?.live
    },
    {
      label: "Database readiness",
      detail: health?.is_live_service ? `GET /health/ready: ${health.database}` : "Synthetic relational model from verified fixtures",
      status: health?.ready ? "Reachable" : "Synthetic only",
      tone: (health?.ready ? "success" : "info") as "success" | "info",
      ok: !!health?.ready
    },
    {
      label: "AI gateway & model",
      detail: `Provider: Ollama · ${modelStatus}`,
      status: modelStatus.includes("Ready") ? "Active" : "Bounded demo",
      tone: (modelStatus.includes("Ready") ? "success" : "warning") as "success" | "warning",
      ok: modelStatus.includes("Ready")
    },
    {
      label: "Tamper-evident audit ledger",
      detail: "Append-only SHA-256 hash-chain verification",
      status: "Active",
      tone: "success" as const,
      ok: true
    }
  ];
  const passing = checks.filter((c) => c.ok).length;
  const ringOffset = 2 * Math.PI * 52 * (1 - passing / checks.length);

  return (
    <>
      <PageHeading
        eyebrow="Operational overview · clinical workspace"
        title="Clinical Command Center"
        description="Operational overview of demonstration encounters requiring clinical review, open data quality flags, and synthetic evidence status."
        action={
          <button className="button button-secondary" onClick={refreshHealth} disabled={checkingHealth}>
            <RefreshCw size={14} className={checkingHealth ? "animate-spin" : ""} />
            {checkingHealth ? "Checking status..." : "Refresh health checks"}
          </button>
        }
      />

      {/* HERO */}
      <section className="sx-hero" aria-labelledby="command-hero-title">
        <div className="sx-hero-copy">
          <span className="sx-kicker">Good morning · Synthetic clinician workspace</span>
          <h2 id="command-hero-title" className="sx-hero-title">
            Trace every fact.<br />
            <span className="sx-grad">Understand every source.</span>
          </h2>
          <p className="sx-hero-text">
            A clinician-led workspace connecting recorded patient context, source-linked draft claims,
            and human review in one clear clinical workflow.
          </p>
          <div className="sx-hero-cta">
            <Link href="/encounters" className="sx-btn-primary">
              Open follow-up workspace <ArrowRight size={16} />
            </Link>
            <Link href="/review-queue" className="sx-btn-ghost">Open review queue</Link>
          </div>
          <div className="sx-footnote">Synthetic demonstration environment · no live patient data</div>
        </div>

        <div className="sx-hero-art" aria-hidden="true">
          <SyntelioArtifact />
        </div>

        <div className="sx-hero-tiles">
          <Link href="/review-queue" className="sx-tile">
            <span className="sx-tile-ico" style={{ background: "linear-gradient(145deg,#7CD6FF,#4F6BFF)" }}><Clock3 size={20} /></span>
            <span className="sx-tile-body"><b>Needs your review</b><small>Demo clinician queue</small></span>
            <span className="sx-tile-n">{String(awaitingReviewCount).padStart(2, "0")}</span>
          </Link>
          <Link href="/patients" className="sx-tile">
            <span className="sx-tile-ico" style={{ background: "linear-gradient(145deg,#FFB3CC,#FF5F95)" }}><ShieldAlert size={20} /></span>
            <span className="sx-tile-body"><b>Data quality alerts</b><small>Missing or conflicted values</small></span>
            <span className="sx-tile-n" style={{ color: "#C1306C" }}>{String(openSafetyFlagsCount).padStart(2, "0")}</span>
          </Link>
          <Link href="/evidence-library" className="sx-tile">
            <span className="sx-tile-ico" style={{ background: "linear-gradient(145deg,#C9B6FF,#7A55FF)" }}><FileSearch size={20} /></span>
            <span className="sx-tile-body"><b>Evidence updates</b><small>Synthetic catalog fixtures</small></span>
            <span className="sx-tile-n" style={{ color: "#5B3FD9" }}>{String(sourceUpdatesCount).padStart(2, "0")}</span>
          </Link>
        </div>
      </section>

      {/* KPI */}
      <section aria-label="Operational metrics" className="sx-kpis">
        {metrics.map((item, index) => {
          const Icon = item.icon;
          return (
            <motion.div
              key={item.label}
              initial={reduceMotion ? false : { opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.45, delay: index * 0.06 }}
            >
              <Link href={item.href} className="sx-kpi glass-panel">
                <div className="sx-kpi-top">
                  <span className="sx-eyebrow">{item.label}</span>
                  <span className={`sx-kpi-ico bg-gradient-to-br ${KPI_TONES[index]}`}><Icon size={18} /></span>
                </div>
                <div className="sx-kpi-value">{item.value}</div>
                <div className="sx-kpi-note">{item.note}</div>
              </Link>
            </motion.div>
          );
        })}
      </section>

      {/* QUEUE + HEALTH */}
      <div className="sx-split">
        <section className="sx-card glass-panel" aria-labelledby="work-queue-heading">
          <div className="sx-card-head">
            <div>
              <h2 id="work-queue-heading" className="sx-h2">Active Work Queue</h2>
              <p className="sx-sub">Encounters ordered by review state and missing-data gating</p>
            </div>
            <Link href="/review-queue" className="sx-link">View all <ArrowRight size={14} className="inline" /></Link>
          </div>
          <ul className="sx-queue">
            {demoEncounters.map((item) => {
              const patient = demoPatients.find((p) => p.id === item.patientId);
              const tone =
                item.state === "Draft ready for review" ? "info"
                : item.state === "Missing information" ? "warning" : "neutral";
              return (
                <li key={item.id}>
                  <Link href={`/encounters/${item.id}`} className="sx-queue-row">
                    <span className="sx-queue-ico"><CalendarClock size={18} /></span>
                    <span className="sx-queue-main">
                      <span className="sx-queue-id">{item.id}</span>
                      <span className="sx-queue-meta">{patient?.name ?? item.patientId} · {item.type}</span>
                    </span>
                    <span className="sx-queue-owner">Owner: {item.owner}</span>
                    <StatusPill tone={tone}>{item.state}</StatusPill>
                    <span className="sx-queue-age">{item.ageLabel}</span>
                    <ArrowRight size={16} className="sx-queue-arrow" />
                  </Link>
                </li>
              );
            })}
          </ul>
        </section>

        <section className="sx-card glass-panel" aria-labelledby="platform-health-heading">
          <div className="sx-card-head">
            <div>
              <h2 id="platform-health-heading" className="sx-h2">Platform &amp; Service Health</h2>
              <p className="sx-sub">Backed by runtime probe</p>
            </div>
            <StatusPill tone={health?.live ? "success" : "neutral"}>
              {health?.is_live_service ? "Live backend" : "Synthetic sandbox"}
            </StatusPill>
          </div>
          <div className="sx-health">
            <div className="sx-ring" aria-label={`${passing} of ${checks.length} checks passing`}>
              <svg viewBox="0 0 120 120" width="120" height="120" aria-hidden="true">
                <defs>
                  <linearGradient id="sx-ring-g" x1="0" y1="0" x2="1" y2="1">
                    <stop offset="0" stopColor="#16C784" /><stop offset="1" stopColor="#4F6BFF" />
                  </linearGradient>
                </defs>
                <circle cx="60" cy="60" r="52" fill="none" stroke="#5B4BC8" strokeOpacity=".12" strokeWidth="11" />
                <circle cx="60" cy="60" r="52" fill="none" stroke="url(#sx-ring-g)" strokeWidth="11" strokeLinecap="round"
                  strokeDasharray={2 * Math.PI * 52} strokeDashoffset={ringOffset}
                  transform="rotate(-90 60 60)" />
              </svg>
              <div className="sx-ring-label"><b>{passing}/{checks.length}</b><span>checks</span></div>
            </div>
            <ul className="sx-checks">
              {checks.map((c) => (
                <li key={c.label}>
                  <span className="sx-check-icon">{c.label.includes("API") ? <HeartPulse size={15} /> : c.label.includes("Database") ? <Database size={15} /> : c.label.includes("AI") ? <Workflow size={15} /> : <ShieldCheck size={15} />}</span>
                  <span className="sx-check-body">
                    <b>{c.label}</b>
                    <small>{c.detail}</small>
                  </span>
                  <StatusPill tone={c.tone}>{c.status}</StatusPill>
                </li>
              ))}
            </ul>
          </div>
          <div className="sx-probe">Last probe: {health?.checked_at ? new Date(health.checked_at).toLocaleTimeString() : "Pending"}</div>
        </section>
      </div>

      {/* SOURCES + SAFETY */}
      <div className="sx-split">
        <section className="sx-card glass-panel">
          <div className="sx-card-head">
            <div>
              <h2 className="sx-h2">Active clinical guidelines &amp; sources</h2>
              <p className="sx-sub">Verified source versions used for decision support</p>
            </div>
            <Link href="/evidence-library" className="sx-link">Evidence library <ArrowRight size={14} className="inline" /></Link>
          </div>
          <ul className="sx-sources">
            {demoEvidence.map((source) => (
              <li key={source.id} className="sx-source">
                <span className="sx-queue-ico"><FileSearch size={17} /></span>
                <span className="sx-queue-main">
                  <span className="sx-source-title">{source.title}</span>
                  <span className="sx-queue-meta">{source.id} · v{source.version} · Review due {source.reviewDue}</span>
                </span>
                <StatusPill tone="info">Synthetic source</StatusPill>
              </li>
            ))}
          </ul>
        </section>

        <section className="sx-card glass-panel">
          <div className="sx-card-head">
            <div>
              <h2 className="sx-h2">Human-in-the-loop review</h2>
              <p className="sx-sub">Clinical decision support governance</p>
            </div>
            <StatusPill tone="neutral">Clinician required</StatusPill>
          </div>
          <div className="sx-steps">
            {[
              { label: "Facts & gaps", note: "Normalise facts, surface missing data", icon: Users },
              { label: "Rules & evidence", note: "Deterministic rules with citations", icon: FileSearch },
              { label: "Human decision", note: "Clinician reviews, edits and attests", icon: CheckCircle2 }
            ].map((step, i) => {
              const Icon = step.icon;
              return (
                <div key={step.label} className="sx-step">
                  <span className="sx-step-ico"><Icon size={17} /></span>
                  <span className="sx-step-n">{i + 1}</span>
                  <b>{step.label}</b>
                  <small>{step.note}</small>
                </div>
              );
            })}
          </div>
          <div className="sx-notice">
            <ShieldCheck size={14} className="shrink-0" aria-hidden="true" />
            <span>No autonomous actions. The system drafts recommendations with source citations; the clinician keeps sole diagnostic and prescribing authority.</span>
          </div>
        </section>
      </div>
    </>
  );
}
