"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import {
  Activity,
  ArrowRight,
  ArrowUpRight,
  CheckCircle2,
  ChevronRight,
  Clock3,
  Database,
  FileCheck2,
  FileSearch,
  HeartPulse,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Users,
  Workflow
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import {
  fetchHealthStatus,
  getAiGatewayStatus,
  type AiGatewayStatus,
  type DataSourceKind,
  type HealthCheckResult
} from "@/lib/api-client";
import { demoAuditRows, demoEncounters, demoEvidence, demoPatients } from "@/lib/demo-data";
import { useSessionAuth } from "@/lib/session-context";
import styles from "./command-center-v2.module.css";

const WEEKLY_TREND = [
  { day: "Mon", encounters: 40, reviews: 24 },
  { day: "Tue", encounters: 60, reviews: 46 },
  { day: "Wed", encounters: 76, reviews: 33 },
  { day: "Thu", encounters: 52, reviews: 58 },
  { day: "Fri", encounters: 72, reviews: 50 },
  { day: "Sat", encounters: 86, reviews: 66 },
  { day: "Sun", encounters: 92, reviews: 70 }
] as const;

function toSmoothPath(points: Array<[number, number]>): string {
  if (points.length < 2) return "";
  let path = "M " + points[0][0] + " " + points[0][1];
  for (let index = 0; index < points.length - 1; index += 1) {
    const previous = points[index - 1] ?? points[index];
    const current = points[index];
    const next = points[index + 1];
    const after = points[index + 2] ?? next;
    const firstControl: [number, number] = [
      current[0] + (next[0] - previous[0]) / 6,
      current[1] + (next[1] - previous[1]) / 6
    ];
    const secondControl: [number, number] = [
      next[0] - (after[0] - current[0]) / 6,
      next[1] - (after[1] - current[1]) / 6
    ];
    path +=
      " C " +
      firstControl[0].toFixed(1) + " " +
      firstControl[1].toFixed(1) + ", " +
      secondControl[0].toFixed(1) + " " +
      secondControl[1].toFixed(1) + ", " +
      next[0].toFixed(1) + " " +
      next[1].toFixed(1);
  }
  return path;
}

function ActivityChart({ reduceMotion }: { reduceMotion: boolean }) {
  const width = 480;
  const height = 224;
  const left = 36;
  const right = 14;
  const top = 14;
  const bottom = 30;
  const x = (index: number) => left + ((width - left - right) * index) / (WEEKLY_TREND.length - 1);
  const y = (value: number) => top + ((height - top - bottom) * (100 - value)) / 100;
  const encounterPoints = WEEKLY_TREND.map((item, index): [number, number] => [x(index), y(item.encounters)]);
  const reviewPoints = WEEKLY_TREND.map((item, index): [number, number] => [x(index), y(item.reviews)]);
  const encounterPath = toSmoothPath(encounterPoints);
  const reviewPath = toSmoothPath(reviewPoints);
  const areaPath =
    encounterPath +
    " L " + x(WEEKLY_TREND.length - 1) + " " + (height - bottom) +
    " L " + x(0) + " " + (height - bottom) + " Z";

  return (
    <div className={styles.chartWrap}>
      <svg
        className={styles.chart}
        viewBox={"0 0 " + width + " " + height}
        role="img"
        aria-label="Synthetic illustrative activity trend for encounters and reviews over seven days"
      >
        <defs>
          <linearGradient id="ccv2-area" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#4778F5" stopOpacity=".22" />
            <stop offset="100%" stopColor="#4778F5" stopOpacity="0" />
          </linearGradient>
          <linearGradient id="ccv2-encounters" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor="#3478F6" />
            <stop offset="100%" stopColor="#21B6C7" />
          </linearGradient>
        </defs>
        {[0, 25, 50, 75, 100].map((value) => (
          <g key={value}>
            <line
              x1={left}
              x2={width - right}
              y1={y(value)}
              y2={y(value)}
              className={styles.chartGrid}
            />
            <text x={left - 10} y={y(value) + 4} textAnchor="end" className={styles.chartAxis}>
              {value}
            </text>
          </g>
        ))}
        <path d={areaPath} fill="url(#ccv2-area)" className={styles.chartArea} />
        <path
          d={encounterPath}
          className={reduceMotion ? styles.chartLineStatic : styles.chartLine}
          stroke="url(#ccv2-encounters)"
        />
        <path
          d={reviewPath}
          className={reduceMotion ? styles.chartLineStatic : styles.chartLineSecondary}
        />
        {encounterPoints.map(([cx, cy], index) => (
          <circle key={"enc-" + index} cx={cx} cy={cy} r="4" className={styles.chartPointPrimary} />
        ))}
        {reviewPoints.map(([cx, cy], index) => (
          <circle key={"rev-" + index} cx={cx} cy={cy} r="3.5" className={styles.chartPointSecondary} />
        ))}
        {WEEKLY_TREND.map((item, index) => (
          <text key={item.day} x={x(index)} y={height - 6} textAnchor="middle" className={styles.chartDay}>
            {item.day}
          </text>
        ))}
      </svg>
    </div>
  );
}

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
    const results = await Promise.allSettled([
      fetchHealthStatus(),
      getAiGatewayStatus(auth ?? undefined)
    ]);

    const healthResult = results[0];
    const aiResult = results[1];

    if (healthResult.status === "fulfilled") {
      setHealth(healthResult.value);
    } else {
      setHealth({
        live: false,
        ready: false,
        database: "unavailable",
        checked_at: new Date().toISOString(),
        is_live_service: true,
        status: "offline"
      });
      setProbeError("The API health check could not be completed.");
    }

    if (aiResult.status === "fulfilled") {
      setAiStatus(aiResult.value.data);
      setAiSource(aiResult.value.source);
    } else {
      setAiStatus(null);
      setAiSource("live");
      setProbeError("The AI gateway status could not be loaded.");
    }

    setRefreshing(false);
  }, [auth]);

  useEffect(() => {
    void refreshChecks();
  }, [refreshChecks]);

  const awaitingReview = demoEncounters.filter(
    (encounter) =>
      encounter.state === "Draft ready for review" ||
      encounter.state === "Missing information"
  ).length;

  const dataQualityFlags = demoPatients.reduce(
    (total, patient) =>
      total +
      patient.observations.filter(
        (observation) =>
          observation.state === "Needs review" ||
          observation.state === "Conflicted" ||
          observation.state === "Stale"
      ).length,
    0
  );

  const metrics = [
    {
      label: "Patient cohort",
      value: demoPatients.length,
      note: "Synthetic patient records",
      icon: Users,
      href: "/patients",
      tone: "blue"
    },
    {
      label: "Awaiting review",
      value: awaitingReview,
      note: "Drafts or missing information",
      icon: Clock3,
      href: "/review-queue",
      tone: "violet"
    },
    {
      label: "Data quality flags",
      value: dataQualityFlags,
      note: "Synthetic gaps requiring review",
      icon: ShieldAlert,
      href: "/patients",
      tone: "rose"
    },
    {
      label: "Evidence sources",
      value: demoEvidence.length,
      note: "Demonstration catalogue",
      icon: FileSearch,
      href: "/evidence-library",
      tone: "teal"
    }
  ] as const;

  const apiTone: ServiceTone = !health
    ? "unknown"
    : health.live
      ? "healthy"
      : health.is_live_service
        ? "offline"
        : "demo";

  const databaseTone: ServiceTone = !health
    ? "unknown"
    : health.ready
      ? "healthy"
      : health.is_live_service
        ? "warning"
        : "demo";

  const aiTone: ServiceTone = !aiStatus
    ? "unknown"
    : aiStatus.available
      ? "healthy"
      : aiSource === "synthetic"
        ? "demo"
        : "warning";

  const serviceRows = [
    {
      label: "API service",
      detail: health?.is_live_service ? "Live health endpoint" : "No API base URL configured",
      status: !health ? "Checking" : health.is_live_service ? (health.live ? "Operational" : "Offline") : "Not configured",
      tone: apiTone,
      icon: HeartPulse
    },
    {
      label: "Database readiness",
      detail: health?.is_live_service ? "Readiness probe" : "Synthetic fixture mode",
      status: !health ? "Checking" : health.is_live_service ? (health.ready ? "Reachable" : "Unavailable") : "Synthetic only",
      tone: databaseTone,
      icon: Database
    },
    {
      label: "AI gateway",
      detail: aiStatus?.configured_model
        ? "Configured model · " + aiStatus.configured_model
        : aiStatus?.is_synthetic_fixture
          ? "Synthetic adapter · no live model result"
          : "Model availability not confirmed",
      status: !aiStatus
        ? "Checking"
        : aiStatus.available
          ? "Available"
          : aiSource === "synthetic"
            ? "Demo adapter"
            : "Unavailable",
      tone: aiTone,
      icon: Workflow
    },
    {
      label: "Audit integrity",
      detail: "Hash-chain verification is not run by this dashboard",
      status: "Not verified here",
      tone: "unknown" as ServiceTone,
      icon: ShieldCheck
    }
  ];

  const passingChecks = [health?.live, health?.ready, aiStatus?.available].filter(Boolean).length;
  const lastChecked = health?.checked_at
    ? new Date(health.checked_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
    : "Awaiting first probe";

  return (
    <div className={styles.dashboard}>
      <PageHeading
        eyebrow="Operational overview · clinical workspace"
        title="Clinical Command Center"
        description="A clear view of synthetic patient context, evidence traceability, review work and platform readiness."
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
        className={styles.hero}
        initial={reduceMotion ? false : { opacity: 0, y: 14 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: reduceMotion ? 0 : 0.55, ease: [0.2, 0.8, 0.2, 1] }}
        aria-labelledby="command-center-hero-title"
      >
        <div className={styles.heroTexture} aria-hidden="true" />
        <div className={styles.heroCopy}>
          <div className={styles.heroKicker}>
            <span className={styles.kickerDot} />
            Good morning · Synthetic clinician workspace
          </div>
          <h2 id="command-center-hero-title" className={styles.heroTitle}>
            Trace every fact.
            <br />
            <span>Understand every source.</span>
          </h2>
          <p className={styles.heroDescription}>
            A clinician-led workspace connecting recorded patient context, source-linked draft claims and human review.
          </p>
          <div className={styles.heroActions}>
            <Link href="/encounters" className={styles.primaryAction}>
              Open follow-up workspace <ArrowRight size={16} />
            </Link>
            <Link href="/review-queue" className={styles.secondaryAction}>
              Open review queue
            </Link>
          </div>
          <div className={styles.heroFoot}>
            <span className={styles.syntheticBadge}>
              <span className={styles.syntheticBadgeDot} />
              Synthetic demonstration · no live patient data
            </span>
            <span className={styles.heroFootText}>Source-linked · review-led · auditable by design</span>
          </div>
        </div>

        <div className={styles.heroVisual} aria-hidden="true">
          <div className={styles.orbitOuter} />
          <div className={styles.orbitInner} />
          <div className={styles.heroArtwork} />
          <div className={styles.visualNote}>
            <span className={styles.visualNoteIcon}><FileCheck2 size={16} /></span>
            <span>
              <b>Evidence traceability</b>
              <small>Facts stay linked to their recorded source</small>
            </span>
            <CheckCircle2 size={17} className={styles.visualCheck} />
          </div>
          <div className={styles.visualFloating}>
            <span className={styles.visualFloatingIcon}><ShieldCheck size={15} /></span>
            <span><b>Human review</b><small>Always in the loop</small></span>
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
          return (
            <motion.article
              key={metric.label}
              className={styles.metricCard}
              variants={{
                hidden: { opacity: 0, y: reduceMotion ? 0 : 12 },
                show: { opacity: 1, y: 0 }
              }}
              transition={{ duration: reduceMotion ? 0 : 0.38 }}
              whileHover={reduceMotion ? undefined : { y: -4, rotateX: 1.15, rotateY: -1.15, scale: 1.008 }}
            >
              <Link href={metric.href} className={styles.metricLink} aria-label={"Open " + metric.label}>
                <div className={styles.metricTop}>
                  <span className={[
                    styles.metricIcon,
                    metric.tone === "blue" ? styles.metricIconBlue :
                    metric.tone === "violet" ? styles.metricIconViolet :
                    metric.tone === "rose" ? styles.metricIconRose :
                    styles.metricIconTeal
                  ].join(" ")}>
                    <Icon size={19} strokeWidth={2} />
                  </span>
                  <span className={styles.metricIndex}>0{index + 1}</span>
                </div>
                <div className={styles.metricValue}>{String(metric.value).padStart(2, "0")}</div>
                <div className={styles.metricLabel}>{metric.label}</div>
                <div className={styles.metricBottom}>
                  <span>{metric.note}</span>
                  <ArrowUpRight size={15} />
                </div>
              </Link>
            </motion.article>
          );
        })}
      </motion.section>

      <div className={styles.primaryGrid}>
        <motion.section
          className={styles.panel}
          initial={reduceMotion ? false : { opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: reduceMotion ? 0 : 0.45, delay: reduceMotion ? 0 : 0.18 }}
          aria-labelledby="active-queue-title"
        >
          <div className={styles.panelHeader}>
            <div>
              <div className={styles.panelEyebrow}>WORKSPACE</div>
              <h2 id="active-queue-title" className={styles.panelTitle}>
                <Activity size={18} /> Active work queue
              </h2>
              <p className={styles.panelDescription}>Synthetic encounters requiring follow-up or review.</p>
            </div>
            <Link href="/encounters" className={styles.textLink}>
              View all <ArrowRight size={14} />
            </Link>
          </div>
          <div className={styles.queueTableWrap}>
            <table className={styles.queueTable}>
              <thead>
                <tr>
                  <th>Encounter</th>
                  <th>Patient</th>
                  <th>Workflow status</th>
                  <th>Owner</th>
                  <th>Updated</th>
                  <th><span className={styles.visuallyHidden}>Open</span></th>
                </tr>
              </thead>
              <tbody>
                {demoEncounters.map((encounter) => {
                  const patient = demoPatients.find((item) => item.id === encounter.patientId);
                  const statusClass =
                    encounter.state === "Draft ready for review"
                      ? styles.statusBlue
                      : encounter.state === "Missing information"
                        ? styles.statusAmber
                        : styles.statusViolet;
                  return (
                    <tr key={encounter.id}>
                      <td><Link href={"/encounters/" + encounter.id} className={styles.encounterId}>{encounter.id}</Link></td>
                      <td>
                        <div className={styles.patientCell}>
                          <span className={styles.patientAvatar}>
                            {(patient?.name ?? "S").split(" ").map((part) => part[0]).join("").slice(0, 2)}
                          </span>
                          <span>
                            <b>{patient?.name ?? encounter.patientId}</b>
                            <small>{encounter.type}</small>
                          </span>
                        </div>
                      </td>
                      <td><span className={[styles.workflowStatus, statusClass].join(" ")}>{encounter.state}</span></td>
                      <td className={styles.ownerCell}>{encounter.owner}</td>
                      <td className={styles.updatedCell}>{encounter.ageLabel}</td>
                      <td>
                        <Link
                          href={"/encounters/" + encounter.id}
                          className={styles.rowOpen}
                          aria-label={"Open encounter " + encounter.id}
                        >
                          <ChevronRight size={16} />
                        </Link>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <div className={styles.panelFooter}>
            <span><span className={styles.fixtureDot} /> Synthetic fixture records · not a live queue</span>
            <Link href="/review-queue">Go to review queue <ArrowRight size={13} /></Link>
          </div>
        </motion.section>

        <motion.section
          className={styles.panel}
          initial={reduceMotion ? false : { opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: reduceMotion ? 0 : 0.45, delay: reduceMotion ? 0 : 0.26 }}
          aria-labelledby="activity-trend-title"
        >
          <div className={styles.panelHeader}>
            <div>
              <div className={styles.panelEyebrow}>ILLUSTRATIVE DATA</div>
              <h2 id="activity-trend-title" className={styles.panelTitle}>
                <Workflow size={18} /> Activity trend
              </h2>
              <p className={styles.panelDescription}>Example activity pattern · seven-day fixture.</p>
            </div>
            <span className={styles.periodBadge}>7 days</span>
          </div>
          <div className={styles.chartLegend}>
            <span><i className={styles.legendEncounter} /> Encounters</span>
            <span><i className={styles.legendReview} /> Reviews</span>
          </div>
          <ActivityChart reduceMotion={reduceMotion} />
          <div className={styles.chartNote}>
            <span className={styles.fixtureDot} />
            Illustrative values only · not measured clinical activity
          </div>
        </motion.section>
      </div>

      <div className={styles.secondaryGrid}>
        <motion.section
          className={styles.panel}
          initial={reduceMotion ? false : { opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: reduceMotion ? 0 : 0.45, delay: reduceMotion ? 0 : 0.32 }}
          aria-labelledby="recent-activity-title"
        >
          <div className={styles.panelHeader}>
            <div>
              <div className={styles.panelEyebrow}>DEMO EVENT LOG</div>
              <h2 id="recent-activity-title" className={styles.panelTitle}>
                <Clock3 size={18} /> Recent activity
              </h2>
              <p className={styles.panelDescription}>Recorded sample events from the synthetic environment.</p>
            </div>
            <Link href="/audit-security" className={styles.textLink}>
              Audit workspace <ArrowRight size={14} />
            </Link>
          </div>
          <div className={styles.activityList}>
            {demoAuditRows.slice(0, 4).map((event, index) => (
              <div className={styles.activityItem} key={event.time + event.resource}>
                <span className={[styles.activityIcon, index % 2 === 0 ? styles.activityIconBlue : styles.activityIconTeal].join(" ")}>
                  <Activity size={15} />
                </span>
                <div className={styles.activityBody}>
                  <b>{event.action}</b>
                  <small>{event.actor} · {event.resource}</small>
                </div>
                <time className={styles.activityTime}>{event.time}</time>
              </div>
            ))}
          </div>
          <div className={styles.panelFooter}>
            <span><span className={styles.fixtureDot} /> Fixture timestamps · not a live event stream</span>
            <Link href="/audit-security">Review controls <ArrowRight size={13} /></Link>
          </div>
        </motion.section>

        <motion.section
          className={styles.panel}
          initial={reduceMotion ? false : { opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: reduceMotion ? 0 : 0.45, delay: reduceMotion ? 0 : 0.4 }}
          aria-labelledby="service-health-title"
        >
          <div className={styles.panelHeader}>
            <div>
              <div className={styles.panelEyebrow}>RUNTIME PROBES</div>
              <h2 id="service-health-title" className={styles.panelTitle}>
                <HeartPulse size={18} /> Platform &amp; service health
              </h2>
              <p className={styles.panelDescription}>Actual endpoint checks where configured; otherwise demo states.</p>
            </div>
            <span className={styles.healthScore}>{passingChecks}/3</span>
          </div>
          {probeError ? <div className={styles.probeError} role="status">{probeError}</div> : null}
          <div className={styles.serviceList}>
            {serviceRows.map((service) => {
              const Icon = service.icon;
              return (
                <div className={styles.serviceRow} key={service.label}>
                  <span className={styles.serviceIcon}><Icon size={16} /></span>
                  <span className={styles.serviceBody}>
                    <b>{service.label}</b>
                    <small>{service.detail}</small>
                  </span>
                  <span className={[styles.serviceState, styles["serviceState_" + service.tone]].join(" ")}>
                    <ServiceDot tone={service.tone} />
                    {service.status}
                  </span>
                </div>
              );
            })}
          </div>
          <div className={styles.healthFooter}>
            <span>Last checked: {lastChecked}</span>
            <button type="button" onClick={() => void refreshChecks()} disabled={refreshing}>
              <RefreshCw size={13} className={refreshing ? styles.refreshing : ""} />
              Recheck
            </button>
          </div>
        </motion.section>
      </div>
    </div>
  );
}
