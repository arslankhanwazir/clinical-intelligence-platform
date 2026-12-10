"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import {
  Activity, ArrowRight, CalendarClock, ChevronRight, Clock3, Database, Eye, FileSearch,
  HeartPulse, MoreHorizontal, RefreshCw, ShieldAlert, ShieldCheck, Users, Workflow
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { DataSourceKind, fetchHealthStatus, getAiGatewayStatus, HealthCheckResult } from "@/lib/api-client";
import { demoEncounters, demoEvidence, demoPatients } from "@/lib/demo-data";
import { useSessionAuth } from "@/lib/session-context";

// Synthetic, illustrative weekly trend (labelled as such on screen). Not measured data.
const TREND_LABELS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const TREND_ENCOUNTERS = [40, 60, 76, 52, 72, 86, 92];
const TREND_REVIEWS = [24, 46, 33, 58, 50, 66, 70];

// Synthetic activity log (fixture text, not a live audit feed).
const RECENT_ACTIVITY = [
  { label: "Opened synthetic encounter", time: "2m ago", tone: "blue" },
  { label: "Draft citations validated", time: "5m ago", tone: "pink" },
  { label: "Rule pack held for approval", time: "8m ago", tone: "violet" },
  { label: "Synthetic source catalog loaded", time: "12m ago", tone: "blue" }
] as const;

function smoothPath(points: [number, number][]) {
  if (points.length < 2) return "";
  let d = `M${points[0][0]},${points[0][1]}`;
  for (let i = 0; i < points.length - 1; i++) {
    const p0 = points[i - 1] ?? points[i];
    const p1 = points[i];
    const p2 = points[i + 1];
    const p3 = points[i + 2] ?? p2;
    const c1 = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6];
    const c2 = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6];
    d += ` C${c1[0].toFixed(1)},${c1[1].toFixed(1)} ${c2[0].toFixed(1)},${c2[1].toFixed(1)} ${p2[0].toFixed(1)},${p2[1].toFixed(1)}`;
  }
  return d;
}

function TrendChart() {
  const W = 360, H = 200, L = 28, R = 8, T = 10, B = 26, MAX = 100;
  const x = (i: number) => L + (W - L - R) * (i / (TREND_LABELS.length - 1));
  const y = (v: number) => T + (H - T - B) * (1 - v / MAX);
  const enc = TREND_ENCOUNTERS.map((v, i): [number, number] => [x(i), y(v)]);
  const rev = TREND_REVIEWS.map((v, i): [number, number] => [x(i), y(v)]);
  const encPath = smoothPath(enc);
  const revPath = smoothPath(rev);
  return (
    <svg viewBox={`0 0 ${W} ${H}`} width="100%" role="img" aria-label="Illustrative weekly trend of encounters and reviews (synthetic)">
      <defs>
        <linearGradient id="trend-area" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#3B6BFF" stopOpacity=".28" />
          <stop offset="1" stopColor="#3B6BFF" stopOpacity="0" />
        </linearGradient>
      </defs>
      {[0, 25, 50, 75, 100].map((v) => (
        <g key={v}>
          <line x1={L} x2={W - R} y1={y(v)} y2={y(v)} stroke="#5B4BC8" strokeOpacity=".12" />
          <text x={L - 6} y={y(v) + 4} fontSize="10" textAnchor="end" fill="#6E6A95">{v}</text>
        </g>
      ))}
      {TREND_LABELS.map((l, i) => (
        <text key={l} x={x(i)} y={H - 6} fontSize="10" textAnchor="middle" fill="#6E6A95">{l}</text>
      ))}
      <path d={`${encPath} L${x(6)},${H - B} L${x(0)},${H - B} Z`} fill="url(#trend-area)" />
      <path className="trend-line" pathLength={1} d={encPath} fill="none" stroke="#2563EB" strokeWidth="2.4" strokeLinecap="round" />
      <path className="trend-line" pathLength={1} d={revPath} fill="none" stroke="#F0609A" strokeWidth="2.2" strokeLinecap="round" />
      {enc.map(([cx, cy], i) => <circle key={`e${i}`} cx={cx} cy={cy} r="3.5" fill="#fff" stroke="#2563EB" strokeWidth="2" />)}
      {rev.map(([cx, cy], i) => <circle key={`r${i}`} cx={cx} cy={cy} r="3" fill="#F0609A" />)}
    </svg>
  );
}

export function CommandCenter() {
  const reduceMotion = useReducedMotion();
  const [ambientPaused, setAmbientPaused] = useState(false);

  const awaitingReviewCount = demoEncounters.filter(
    (e) => e.state === "Draft ready for review" || e.state === "Missing information"
  ).length;
  const openSafetyFlagsCount = demoPatients.reduce((acc, p) => {
    return acc + p.observations.filter((o) => o.state === "Conflicted" || o.state === "Needs review").length;
  }, 0);
  const sourceUpdatesCount = demoEvidence.length;

  const { auth } = useSessionAuth();
  const [health, setHealth] = useState<HealthCheckResult | null>(null);
  const [checkingHealth, setCheckingHealth] = useState(false);
  const [modelStatus, setModelStatus] = useState<string>("Checking...");
  const [aiSource, setAiSource] = useState<DataSourceKind>("synthetic");
  const [aiError, setAiError] = useState<string | null>(null);

  const refreshHealth = useCallback(async () => {
    setCheckingHealth(true);
    setAiError(null);
    try {
      const h = await fetchHealthStatus();
      setHealth(h);
    } catch {
      setHealth({ live: false, ready: false, database: "offline", checked_at: new Date().toISOString(), is_live_service: false, status: "offline" });
    }
    try {
      const aiResult = await getAiGatewayStatus(auth ?? undefined);
      setAiSource(aiResult.source);
      setModelStatus(
        aiResult.data.available
          ? `Ready (${aiResult.data.configured_model ?? "Ollama"})`
          : aiResult.source === "live"
            ? "Offline (local model unavailable)"
            : "Demo adapter (local model offline)"
      );
    } catch (err) {
      setAiSource("live");
      setAiError(err instanceof Error ? err.message : "Failed to load AI gateway status");
      setModelStatus("Error loading AI gateway status");
    } finally {
      setCheckingHealth(false);
    }
  }, [auth]);

  useEffect(() => {
    refreshHealth();
  }, [refreshHealth]);

  const tiles = [
    { label: "Awaiting review", note: "Ready or missing information", value: awaitingReviewCount, href: "/review-queue", icon: Clock3, tone: "from-[#7CD6FF] to-[#3B6BFF]" },
    { label: "Data quality flags", note: "Missing or conflicted values", value: openSafetyFlagsCount, href: "/patients", icon: ShieldAlert, tone: "from-[#FFB3CC] to-[#FF5F95]" },
    { label: "Evidence updates", note: "Synthetic catalog fixtures", value: sourceUpdatesCount, href: "/evidence-library", icon: FileSearch, tone: "from-[#C9B6FF] to-[#7A55FF]" }
  ];

  const checks = [
    { label: "API service liveness", detail: health?.is_live_service ? "GET /health/live returned 200 OK" : "API base URL not configured; local synthetic mode", status: health?.status === "not configured" ? "Not configured" : health?.live ? "Operational" : "Offline", tone: (health?.live ? "success" : "neutral") as "success" | "neutral", ok: !!health?.live },
    { label: "Database readiness", detail: health?.is_live_service ? `GET /health/ready: ${health.database}` : "Synthetic relational model from verified fixtures", status: health?.ready ? "Reachable" : "Synthetic only", tone: (health?.ready ? "success" : "info") as "success" | "info", ok: !!health?.ready },
    {
      label: "AI gateway & model",
      detail: aiError ? `Live API error: ${aiError}` : `Provider: Ollama · ${modelStatus}`,
      status: aiError ? "Unavailable" : modelStatus.includes("Ready") ? "Active" : aiSource === "synthetic" ? "Synthetic fixture" : "Offline",
      tone: (aiError ? "danger" : modelStatus.includes("Ready") ? "success" : "warning") as "danger" | "success" | "warning",
      ok: !aiError && modelStatus.includes("Ready")
    },
    { label: "Tamper-evident audit ledger", detail: "Append-only SHA-256 hash-chain verification", status: "Not verified in demo", tone: "neutral" as const, ok: false }
  ];
  const passing = checks.filter((c) => c.ok).length;
  const ringOffset = 2 * Math.PI * 52 * (1 - passing / checks.length);

  return (
    <>
      <PageHeading
        eyebrow="Operational overview · clinical workspace"
        title="Clinical Command Center"
        description="Demonstration encounters requiring clinical review, open quality checks, and synthetic evidence status."
        action={
          <button className="button button-secondary" onClick={refreshHealth} disabled={checkingHealth}>
            <RefreshCw size={14} className={checkingHealth ? "animate-spin" : ""} />
            {checkingHealth ? "Checking status..." : "Refresh health checks"}
          </button>
        }
      />

      {/* HERO — reference layout: crystal sphere artwork, copy left, three action tiles right */}
      <section className={ambientPaused ? "sx-hero sx-paused" : "sx-hero"} aria-labelledby="command-hero-title">
        <div className="sx-hero-art-left" aria-hidden="true" style={{ backgroundImage: "url(/brand/hero-ribbons.png)" }} />
        <div className="sx-orb" aria-hidden="true"><div className="sx-orb-img" style={{ backgroundImage: "url(/brand/syntelio-logo.jpg)" }} /><span className="sx-orb-sheen" /></div>
        <div className="sx-hero-copy">
          <span className="sx-kicker">Good morning · Synthetic clinician workspace</span>
          <h2 id="command-hero-title" className="sx-hero-title">
            Trace every fact.<br />
            <span className="sx-grad">Understand every source.</span>
          </h2>
          <p className="sx-hero-text">A clinician-led workspace connecting recorded patient context, source-linked draft claims, and human review.</p>
          <div className="sx-hero-cta">
            <Link href="/encounters" className="sx-btn-primary">Open follow-up workspace <ArrowRight size={16} /></Link>
            <Link href="/review-queue" className="sx-btn-ghost">Open review queue</Link>
          </div>
          <div className="sx-footnote">Synthetic demonstration environment · no live patient data</div>
          <button type="button" className="sx-motion-toggle" aria-pressed={ambientPaused} onClick={() => setAmbientPaused((v) => !v)}>
            {ambientPaused ? "Play hero motion" : "Pause hero motion"}
          </button>
        </div>
        <div className="sx-hero-tiles">
          {tiles.map((t) => {
            const Icon = t.icon;
            return (
              <Link key={t.label} href={t.href} className="sx-tile">
                <span className={`sx-tile-ico bg-gradient-to-br ${t.tone}`}><Icon size={20} /></span>
                <span className="sx-tile-body"><b>{t.label}</b><small>{t.note}</small></span>
                <span className="sx-tile-n">{String(t.value).padStart(2, "0")}</span>
                <ChevronRight size={18} className="sx-tile-chev" aria-hidden="true" />
              </Link>
            );
          })}
        </div>
      </section>

      {/* ROW: Work queue + Activity trend */}
      <div className="sx-row sx-row-main">
        <motion.section
          className="sx-card glass-panel"
          aria-labelledby="work-queue-heading"
          initial={false}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: reduceMotion ? 0 : 0.4 }}
        >
          <div className="sx-card-head">
            <h2 id="work-queue-heading" className="sx-h2"><Activity size={18} className="sx-h2-ico" /> Active Work Queue</h2>
            <Link href="/review-queue" className="sx-link">View all <ArrowRight size={14} className="inline" /></Link>
          </div>
          <div className="sx-table-wrap">
            <table className="sx-table">
              <thead>
                <tr><th>Encounter</th><th>Patient context</th><th>Status</th><th>Owner</th><th>Last updated</th><th><span className="sr-only">Actions</span></th></tr>
              </thead>
              <tbody>
                {demoEncounters.map((item) => {
                  const patient = demoPatients.find((p) => p.id === item.patientId);
                  const tone = item.state === "Draft ready for review" ? "info" : item.state === "Missing information" ? "warning" : "neutral";
                  return (
                    <tr key={item.id}>
                      <td className="sx-enc">{item.id}</td>
                      <td>
                        <div className="sx-ctx">
                          <span className="sx-ctx-ico"><Users size={15} /></span>
                          <span>{patient?.name ?? item.patientId} <small>· {item.type}</small></span>
                        </div>
                      </td>
                      <td><StatusPill tone={tone}>{item.state}</StatusPill></td>
                      <td className="sx-muted">{item.owner}</td>
                      <td className="sx-muted sx-nowrap">{item.ageLabel}</td>
                      <td>
                        <div className="sx-actions">
                          <Link href={`/encounters/${item.id}`} className="sx-icon-btn" aria-label={`Open ${item.id}`}><Eye size={15} /></Link>
                          <span className="sx-icon-btn" aria-hidden="true"><MoreHorizontal size={15} /></span>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </motion.section>

        <section className="sx-card glass-panel sx-draw" aria-labelledby="trend-heading">
          <div className="sx-card-head">
            <h2 id="trend-heading" className="sx-h2"><Workflow size={18} className="sx-h2-ico" /> Activity Trend</h2>
            <span className="sx-chip">Synthetic · last 7 days</span>
          </div>
          <div className="sx-legend"><span><i style={{ background: "#2563EB" }} />Encounters</span><span><i style={{ background: "#F0609A" }} />Reviews</span></div>
          <TrendChart />
          <p className="sx-note">Illustrative fixture trend, not measured clinical activity.</p>
        </section>
      </div>

      {/* ROW: Recent activity + promo */}
      <div className="sx-row sx-row-second">
        <section className="sx-card glass-panel" aria-labelledby="recent-heading">
          <div className="sx-card-head">
            <h2 id="recent-heading" className="sx-h2"><Clock3 size={18} className="sx-h2-ico" /> Recent Activity</h2>
            <Link href="/audit-security" className="sx-link">View all <ArrowRight size={14} className="inline" /></Link>
          </div>
          <div className="sx-activity">
            {RECENT_ACTIVITY.map((a) => (
              <div key={a.label} className="sx-activity-item">
                <span className={`sx-activity-ico sx-tone-${a.tone}`}><Activity size={16} /></span>
                <div><b>{a.label}</b><small>{a.time}</small></div>
              </div>
            ))}
          </div>
        </section>

        <section className="sx-promo" aria-labelledby="promo-heading">
          <div className="sx-promo-art" aria-hidden="true" style={{ backgroundImage: "url(/brand/promo-flower.png)" }} />
          <div className="sx-promo-copy">
            <h2 id="promo-heading">Smarter. Safer.<br />Together.</h2>
            <Link href="/evaluation" className="sx-btn-primary sx-btn-sm">Explore SYNTELIO <ArrowRight size={14} /></Link>
          </div>
        </section>
      </div>

      {/* Platform health — real probe */}
      <section className="sx-card glass-panel" aria-labelledby="platform-health-heading">
        <div className="sx-card-head">
          <div>
            <h2 id="platform-health-heading" className="sx-h2">Platform &amp; Service Health</h2>
            <p className="sx-sub">Backed by runtime probe</p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <StatusPill tone={aiSource === "live" ? "success" : "neutral"}>
              {aiSource === "live" ? "Live API" : "Synthetic fixture"}
            </StatusPill>
            <StatusPill tone={health?.live ? "success" : "neutral"}>{health?.is_live_service ? "Live backend" : "Synthetic sandbox"}</StatusPill>
          </div>
        </div>
        {aiError ? (
          <div role="alert" className="mb-3 flex items-center justify-between gap-3 rounded-lg border border-rose-300 bg-rose-50/90 p-3 text-xs text-rose-900">
            <span><strong>Live API request failed:</strong> {aiError}</span>
            <button type="button" className="button button-secondary !py-1 !text-xs" onClick={refreshHealth}>Retry</button>
          </div>
        ) : null}
        <div className="sx-health">
          <div className="sx-ring" aria-label={`${passing} of ${checks.length} checks passing`}>
            <svg viewBox="0 0 120 120" width="120" height="120" aria-hidden="true">
              <defs><linearGradient id="sx-ring-g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#16C784" /><stop offset="1" stopColor="#3B6BFF" /></linearGradient></defs>
              <circle cx="60" cy="60" r="52" fill="none" stroke="#5B4BC8" strokeOpacity=".12" strokeWidth="11" />
              <circle cx="60" cy="60" r="52" fill="none" stroke="url(#sx-ring-g)" strokeWidth="11" strokeLinecap="round" strokeDasharray={2 * Math.PI * 52} strokeDashoffset={ringOffset} transform="rotate(-90 60 60)" />
            </svg>
            <div className="sx-ring-label"><b>{passing}/{checks.length}</b><span>checks</span></div>
          </div>
          <ul className="sx-checks">
            {checks.map((c) => (
              <li key={c.label}>
                <span className="sx-check-icon">{c.label.includes("API") ? <HeartPulse size={15} /> : c.label.includes("Database") ? <Database size={15} /> : c.label.includes("AI") ? <Workflow size={15} /> : <ShieldCheck size={15} />}</span>
                <span className="sx-check-body"><b>{c.label}</b><small>{c.detail}</small></span>
                <StatusPill tone={c.tone}>{c.status}</StatusPill>
              </li>
            ))}
          </ul>
        </div>
        <div className="sx-probe">Last probe: {health?.checked_at ? new Date(health.checked_at).toLocaleTimeString() : "Pending"}</div>
      </section>

      {/* Sources + review steps */}
      <div className="sx-row sx-row-second">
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
              { label: "Human decision", note: "Clinician reviews, edits and attests", icon: ShieldCheck }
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
          <div className="sx-notice"><ShieldCheck size={14} className="shrink-0" aria-hidden="true" /><span>No autonomous actions. The system drafts recommendations with source citations; the clinician keeps sole diagnostic and prescribing authority.</span></div>
        </section>
      </div>
    </>
  );
}
