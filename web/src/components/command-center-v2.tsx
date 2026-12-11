"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import {
  Activity, ArrowRight, ArrowUpRight, BookOpen, CheckCircle2, ChevronRight,
  Clock3, Database, FileCheck2, FileSearch, HeartPulse, LayoutDashboard,
  RefreshCw, ShieldAlert, ShieldCheck, Users, Workflow, CalendarClock, ClipboardCheck
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import {
  fetchHealthStatus, getAiGatewayStatus,
  type AiGatewayStatus, type DataSourceKind, type HealthCheckResult
} from "@/lib/api-client";
import { demoAuditRows, demoEncounters, demoEvidence, demoPatients } from "@/lib/demo-data";
import { useSessionAuth } from "@/lib/session-context";
import styles from "./command-center-v2.module.css";

type ServiceTone = "healthy" | "warning" | "demo" | "offline" | "unknown";

function ServiceDot({ tone }: { tone: ServiceTone }) {
  return (
    <span
      aria-hidden="true"
      className={[
        styles.serviceDot,
        tone === "healthy" ? styles.dotHealthy : "",
        tone === "warning" ? styles.dotWarning : "",
        tone === "demo" ? styles.dotDemo : "",
        tone === "offline" ? styles.dotOffline : "",
        tone === "unknown" ? styles.dotUnknown : ""
      ].filter(Boolean).join(" ")}
    />
  );
}

function formatCheckTime(value?: string) {
  if (!value) return "Waiting for first check";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Check time unavailable";
  return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export function CommandCenterV2() {
  const reduceMotion = useReducedMotion() ?? false;
  const { auth } = useSessionAuth();
  const [health, setHealth] = useState<HealthCheckResult | null>(null);
  const [aiStatus, setAiStatus] = useState<AiGatewayStatus | null>(null);
  const [aiSource, setAiSource] = useState<DataSourceKind>("synthetic");
  const [refreshing, setRefreshing] = useState(false);
  const [probeError, setProbeError] = useState<string | null>(null);

  const refreshChecks = useCallback(async () => {
    setRefreshing(true);
    setProbeError(null);
    const [healthResult, aiResult] = await Promise.allSettled([
      fetchHealthStatus(),
      getAiGatewayStatus(auth ?? undefined)
    ]);

    if (healthResult.status === "fulfilled") {
      setHealth(healthResult.value);
    } else {
      setHealth({
        live: false, ready: false, database: "unavailable",
        checked_at: new Date().toISOString(), is_live_service: true, status: "offline"
      });
      setProbeError("The API health check could not be completed.");
    }

    if (aiResult.status === "fulfilled") {
      setAiStatus(aiResult.value.data);
      setAiSource(aiResult.value.source);
    } else {
      setAiStatus(null);
      setAiSource("live");
      setProbeError((previous) =>
        previous ? previous + " The AI gateway status could not be loaded." : "The AI gateway status could not be loaded."
      );
    }
    setRefreshing(false);
  }, [auth]);

  useEffect(() => {
    void refreshChecks();
  }, [refreshChecks]);

  const workflow = useMemo(() => {
    const draftReady = demoEncounters.filter((item) => item.state === "Draft ready for review").length;
    const missing = demoEncounters.filter((item) => item.state === "Missing information").length;
    const evidenceDue = demoEncounters.filter((item) => item.state === "Evidence check due").length;
    const inProgress = demoEncounters.filter((item) => item.state === "In progress").length;
    const complete = demoEncounters.filter((item) => item.state === "Review complete").length;
    const total = demoEncounters.length || 1;
    return {
      draftReady, missing, evidenceDue, inProgress, complete, total,
      open: total - complete,
      draftPercent: (draftReady / total) * 100,
      missingPercent: (missing / total) * 100,
      evidencePercent: (evidenceDue / total) * 100
    };
  }, []);

  const qualityFlags = demoPatients.reduce(
    (total, patient) => total + patient.observations.filter(
      (observation) =>
        observation.state === "Needs review" ||
        observation.state === "Conflicted" ||
        observation.state === "Stale"
    ).length,
    0
  );

  const metrics = [
    { label: "Synthetic patient cohort", value: demoPatients.length, detail: "Records in this demo tenant", icon: Users, href: "/patients", tone: "blue" },
    { label: "Awaiting review", value: workflow.draftReady + workflow.missing, detail: "Drafts and missing information", icon: ClipboardCheck, href: "/review-queue", tone: "violet" },
    { label: "Data quality flags", value: qualityFlags, detail: "Gaps or values needing review", icon: ShieldAlert, href: "/patients", tone: "rose" },
    { label: "Evidence catalogue", value: demoEvidence.length, detail: "Synthetic source records", icon: BookOpen, href: "/evidence-library", tone: "teal" }
  ] as const;

  const apiTone: ServiceTone = !health ? "unknown" : health.live ? "healthy" : health.is_live_service ? "offline" : "demo";
  const databaseTone: ServiceTone = !health ? "unknown" : health.ready ? "healthy" : health.is_live_service ? "warning" : "demo";
  const aiTone: ServiceTone = !aiStatus ? "unknown" : aiStatus.available ? "healthy" : aiSource === "synthetic" ? "demo" : "warning";

  const services = [
    {
      label: "API service",
      detail: health?.is_live_service ? "Live health endpoint" : "No API base URL configured",
      status: !health ? "Checking" : health.is_live_service ? (health.live ? "Operational" : "Offline") : "Not configured",
      tone: apiTone, icon: HeartPulse
    },
    {
      label: "Database readiness",
      detail: health?.is_live_service ? "Live readiness probe" : "Synthetic fixture mode",
      status: !health ? "Checking" : health.is_live_service ? (health.ready ? "Reachable" : "Unavailable") : "Synthetic only",
      tone: databaseTone, icon: Database
    },
    {
      label: "AI gateway",
      detail: aiStatus?.configured_model
        ? "Configured model · " + aiStatus.configured_model
        : aiStatus?.is_synthetic_fixture
          ? "Synthetic adapter · no live model result"
          : "Model availability not confirmed",
      status: !aiStatus ? "Checking" : aiStatus.available ? "Available" : aiSource === "synthetic" ? "Demo adapter" : "Unavailable",
      tone: aiTone, icon: Workflow
    }
  ];

  const quickLinks = [
    { label: "Patient directory", detail: "Synthetic cohort and longitudinal records", href: "/patients", icon: Users, tone: "blue" },
    { label: "Encounter workspace", detail: "Context, source facts and replay tools", href: "/encounters", icon: CalendarClock, tone: "violet" },
    { label: "Review queue", detail: "Clinician review and follow-up", href: "/review-queue", icon: ClipboardCheck, tone: "rose" },
    { label: "Evidence library", detail: "Source provenance and freshness", href: "/evidence-library", icon: FileSearch, tone: "teal" }
  ] as const;

  const ringBackground =
    "conic-gradient(from -90deg, " +
    "#4c7cf2 0 " + workflow.draftPercent + "%, " +
    "#e6a34b " + workflow.draftPercent + "% " + (workflow.draftPercent + workflow.missingPercent) + "%, " +
    "#8b72dc " + (workflow.draftPercent + workflow.missingPercent) + "% " +
    (workflow.draftPercent + workflow.missingPercent + workflow.evidencePercent) + "%, " +
    "#dbe4f2 " + (workflow.draftPercent + workflow.missingPercent + workflow.evidencePercent) + "% 100%)";

  const activeQueue = demoEncounters.filter((item) => item.state !== "Review complete");

  return (
    <div className={styles.dashboard}>
      <PageHeading
        eyebrow="Demo Clinic · Operational overview"
        title="Clinical Command Center"
        description="A connected view of patient context, review work, evidence provenance and service readiness."
        action={
          <motion.button
            type="button"
            className={styles.refreshButton}
            onClick={() => void refreshChecks()}
            disabled={refreshing}
            whileHover={reduceMotion ? undefined : { y: -2 }}
            whileTap={reduceMotion ? undefined : { scale: 0.97 }}
          >
            <RefreshCw size={15} className={refreshing ? styles.refreshing : ""} />
            {refreshing ? "Checking services" : "Refresh health"}
          </motion.button>
        }
      />

      <motion.section
        className={styles.welcome}
        initial={reduceMotion ? false : { opacity: 0, y: 14 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: reduceMotion ? 0 : 0.52, ease: [0.2, 0.8, 0.2, 1] }}
        aria-labelledby="welcome-title"
      >
        <div className={styles.welcomeCopy}>
          <div className={styles.welcomeEyebrow}>
            <span className={styles.eyebrowLiveDot} />
            SYNTELIO CLINICAL WORKSPACE
            <span className={styles.eyebrowDivider} />
            DEMONSTRATION ENVIRONMENT
          </div>
          <h2 id="welcome-title" className={styles.welcomeTitle}>Good morning,<span> Demo Clinician.</span></h2>
          <p className={styles.welcomeText}>
            Your workspace brings recorded context, evidence traceability and human review together.
            Explore the synthetic cohort and inspect each workflow from source to decision record.
          </p>
          <div className={styles.welcomeActions}>
            <Link href="/review-queue" className={styles.primaryAction}>Open review queue <ArrowRight size={16} /></Link>
            <Link href="/patients" className={styles.secondaryAction}>Explore patients</Link>
          </div>
          <div className={styles.welcomeFoot}>
            <span className={styles.demoTag}><span /> Synthetic tenant · no live patient data</span>
            <span className={styles.welcomeFootText}>Source-linked · review-led · human-controlled</span>
          </div>
        </div>
        <div className={styles.welcomeVisual} aria-hidden="true">
          <div className={styles.visualHalo} />
          <div className={styles.visualOrbit} />
          <div className={styles.visualCrystal} />
          <div className={styles.visualMiniCard}>
            <span className={styles.visualMiniIcon}><FileCheck2 size={16} /></span>
            <span><b>Evidence traceability</b><small>Recorded source references</small></span>
            <CheckCircle2 size={17} />
          </div>
          <div className={styles.visualFloatCard}>
            <ShieldCheck size={15} /><span><b>Human review</b><small>Always in the loop</small></span>
          </div>
        </div>
      </motion.section>

      <motion.section
        className={styles.metricGrid}
        initial={reduceMotion ? false : "hidden"}
        animate="show"
        variants={{
          hidden: { opacity: 0 },
          show: { opacity: 1, transition: { staggerChildren: reduceMotion ? 0 : 0.075 } }
        }}
        aria-label="Synthetic workspace metrics"
      >
        {metrics.map((metric, index) => {
          const Icon = metric.icon;
          const iconTone =
            metric.tone === "blue" ? styles.metricBlue :
            metric.tone === "violet" ? styles.metricViolet :
            metric.tone === "rose" ? styles.metricRose : styles.metricTeal;
          return (
            <motion.article
              key={metric.label}
              className={styles.metricCard}
              variants={{
                hidden: { opacity: 0, y: reduceMotion ? 0 : 12 },
                show: { opacity: 1, y: 0 }
              }}
              transition={{ duration: reduceMotion ? 0 : 0.38 }}
              whileHover={reduceMotion ? undefined : { y: -5, rotateX: 1.5, rotateY: -1.5 }}
            >
              <Link href={metric.href} className={styles.metricLink}>
                <div className={styles.metricTop}>
                  <span className={[styles.metricIcon, iconTone].join(" ")}><Icon size={20} strokeWidth={2} /></span>
                  <span className={styles.metricArrow}><ArrowUpRight size={16} /></span>
                </div>
                <motion.span
                  className={styles.metricValue}
                  initial={reduceMotion ? false : { opacity: 0, y: 7 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: reduceMotion ? 0 : 0.4, delay: reduceMotion ? 0 : 0.12 + index * 0.04 }}
                >{String(metric.value).padStart(2, "0")}</motion.span>
                <span className={styles.metricLabel}>{metric.label}</span>
                <span className={styles.metricDetail}>{metric.detail}</span>
              </Link>
            </motion.article>
          );
        })}
      </motion.section>

      <div className={styles.middleGrid}>
        <motion.section
          className={styles.panel}
          initial={reduceMotion ? false : { opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: reduceMotion ? 0 : 0.42, delay: reduceMotion ? 0 : 0.14 }}
          aria-labelledby="active-queue-title"
        >
          <div className={styles.panelHeader}>
            <div>
              <span className={styles.panelEyebrow}>CLINICAL WORKSPACE</span>
              <h2 id="active-queue-title" className={styles.panelTitle}><Activity size={18} /> Active work queue</h2>
              <p className={styles.panelDescription}>Encounter records that currently need attention.</p>
            </div>
            <Link href="/encounters" className={styles.panelAction}>All encounters <ArrowRight size={14} /></Link>
          </div>
          <div className={styles.queueSummary}>
            <span><b>{String(activeQueue.length).padStart(2, "0")}</b> open synthetic workflows</span>
            <span className={styles.queueSummaryDot}><i /> Demo records only</span>
          </div>
          <div className={styles.queueTableWrap}>
            <table className={styles.queueTable}>
              <thead><tr><th>Encounter</th><th>Patient</th><th>Next action</th><th>Status</th><th><span className={styles.visuallyHidden}>Open</span></th></tr></thead>
              <tbody>
                {activeQueue.map((encounter) => {
                  const patient = demoPatients.find((item) => item.id === encounter.patientId);
                  const statusClass =
                    encounter.state === "Draft ready for review" ? styles.statusBlue :
                    encounter.state === "Missing information" ? styles.statusAmber : styles.statusViolet;
                  return (
                    <tr key={encounter.id}>
                      <td><Link href={"/encounters/" + encounter.id} className={styles.encounterId}>{encounter.id}</Link></td>
                      <td>
                        <div className={styles.patientCell}>
                          <span className={styles.patientAvatar}>{(patient?.name ?? "S").split(" ").map((part) => part[0]).join("").slice(0, 2)}</span>
                          <span><b>{patient?.name ?? encounter.patientId}</b><small>{patient?.site ?? "Synthetic tenant"}</small></span>
                        </div>
                      </td>
                      <td className={styles.nextActionCell}>{encounter.nextAction}</td>
                      <td><span className={[styles.workflowStatus, statusClass].join(" ")}>{encounter.state}</span></td>
                      <td><Link href={"/encounters/" + encounter.id} className={styles.rowOpen} aria-label={"Open encounter " + encounter.id}><ChevronRight size={16} /></Link></td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <div className={styles.panelFooter}>
            <span><span className={styles.fixtureDot} /> Synthetic fixture records · no live queue</span>
            <Link href="/review-queue">Review pending items <ArrowRight size={13} /></Link>
          </div>
        </motion.section>

        <motion.section
          className={[styles.panel, styles.workloadPanel].join(" ")}
          initial={reduceMotion ? false : { opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: reduceMotion ? 0 : 0.42, delay: reduceMotion ? 0 : 0.22 }}
          aria-labelledby="workload-title"
        >
          <div className={styles.panelHeader}>
            <div>
              <span className={styles.panelEyebrow}>WORKFLOW SNAPSHOT</span>
              <h2 id="workload-title" className={styles.panelTitle}><Workflow size={18} /> Review workload</h2>
              <p className={styles.panelDescription}>Distribution of the synthetic encounter fixtures.</p>
            </div>
            <span className={styles.demoPill}>DEMO</span>
          </div>
          <div className={styles.workloadMain}>
            <div className={styles.donutWrap}>
              <div className={styles.donut} style={{ background: ringBackground }}>
                <div className={styles.donutCore}><b>{workflow.total}</b><span>encounters</span></div>
              </div>
              <div className={styles.donutCaption}>Fixture cohort</div>
            </div>
            <div className={styles.workloadLegend}>
              <div><i className={styles.legendBlue} /><span>Draft ready</span><b>{workflow.draftReady}</b></div>
              <div><i className={styles.legendAmber} /><span>Missing information</span><b>{workflow.missing}</b></div>
              <div><i className={styles.legendViolet} /><span>Evidence check due</span><b>{workflow.evidenceDue}</b></div>
              <div><i className={styles.legendMuted} /><span>Review complete</span><b>{workflow.complete}</b></div>
            </div>
          </div>
          <div className={styles.workloadNote}><ShieldCheck size={15} /> Status counts reflect fixture workflow records, not real clinic workload.</div>
          <Link href="/review-queue" className={styles.workloadLink}>Open review workspace <ArrowRight size={14} /></Link>
        </motion.section>
      </div>

      <div className={styles.bottomGrid}>
        <motion.section
          className={styles.panel}
          initial={reduceMotion ? false : { opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: reduceMotion ? 0 : 0.42, delay: reduceMotion ? 0 : 0.28 }}
          aria-labelledby="quick-access-title"
        >
          <div className={styles.panelHeader}>
            <div>
              <span className={styles.panelEyebrow}>NAVIGATE YOUR WORK</span>
              <h2 id="quick-access-title" className={styles.panelTitle}><LayoutDashboard size={18} /> Quick access</h2>
              <p className={styles.panelDescription}>Go directly to the platform's main workspaces.</p>
            </div>
          </div>
          <div className={styles.quickGrid}>
            {quickLinks.map((item) => {
              const Icon = item.icon;
              const iconTone =
                item.tone === "blue" ? styles.quickBlue :
                item.tone === "violet" ? styles.quickViolet :
                item.tone === "rose" ? styles.quickRose : styles.quickTeal;
              return (
                <Link href={item.href} key={item.label} className={styles.quickLink}>
                  <span className={[styles.quickIcon, iconTone].join(" ")}><Icon size={19} /></span>
                  <span className={styles.quickCopy}><b>{item.label}</b><small>{item.detail}</small></span>
                  <ArrowUpRight size={15} className={styles.quickArrow} />
                </Link>
              );
            })}
          </div>
        </motion.section>

        <motion.section
          className={styles.panel}
          initial={reduceMotion ? false : { opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: reduceMotion ? 0 : 0.42, delay: reduceMotion ? 0 : 0.34 }}
          aria-labelledby="activity-log-title"
        >
          <div className={styles.panelHeader}>
            <div>
              <span className={styles.panelEyebrow}>SYNTHETIC EVENT LOG</span>
              <h2 id="activity-log-title" className={styles.panelTitle}><Clock3 size={18} /> Recent activity</h2>
              <p className={styles.panelDescription}>Sample events included with the demonstration fixture.</p>
            </div>
            <Link href="/audit-security" className={styles.iconOnlyLink} aria-label="Open audit and security"><ArrowUpRight size={17} /></Link>
          </div>
          <div className={styles.activityList}>
            {demoAuditRows.slice(0, 4).map((event, index) => (
              <div className={styles.activityItem} key={event.time + event.resource}>
                <span className={[styles.activityMarker, index === 0 ? styles.markerBlue : index === 1 ? styles.markerViolet : styles.markerTeal].join(" ")}><Activity size={14} /></span>
                <span className={styles.activityCopy}><b>{event.action}</b><small>{event.actor} · {event.resource}</small></span>
                <time>{event.time}</time>
              </div>
            ))}
          </div>
          <div className={styles.panelFooter}>
            <span><span className={styles.fixtureDot} /> Fixture timestamps · not a live stream</span>
            <Link href="/audit-security">Audit workspace <ArrowRight size={13} /></Link>
          </div>
        </motion.section>

        <motion.section
          className={styles.panel}
          initial={reduceMotion ? false : { opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: reduceMotion ? 0 : 0.42, delay: reduceMotion ? 0 : 0.4 }}
          aria-labelledby="service-health-title"
        >
          <div className={styles.panelHeader}>
            <div>
              <span className={styles.panelEyebrow}>RUNTIME STATUS</span>
              <h2 id="service-health-title" className={styles.panelTitle}><HeartPulse size={18} /> Platform health</h2>
              <p className={styles.panelDescription}>Live probes where configured; otherwise demo states.</p>
            </div>
            <span className={styles.healthOrb}><span /></span>
          </div>
          {probeError ? <div className={styles.probeError} role="status">{probeError}</div> : null}
          <div className={styles.serviceList}>
            {services.map((service) => {
              const Icon = service.icon;
              return (
                <div className={styles.serviceRow} key={service.label}>
                  <span className={styles.serviceIcon}><Icon size={16} /></span>
                  <span className={styles.serviceCopy}><b>{service.label}</b><small>{service.detail}</small></span>
                  <span className={[styles.serviceState, styles["service_" + service.tone]].join(" ")}><ServiceDot tone={service.tone} />{service.status}</span>
                </div>
              );
            })}
          </div>
          <div className={styles.healthFooter}>
            <span>Last checked · {formatCheckTime(health?.checked_at)}</span>
            <button type="button" onClick={() => void refreshChecks()} disabled={refreshing}><RefreshCw size={13} className={refreshing ? styles.refreshing : ""} /> Recheck</button>
          </div>
        </motion.section>
      </div>
    </div>
  );
}
