"use client";

import { useRef, useState, type ReactNode } from "react";
import { motion, useReducedMotion } from "motion/react";
import { Network, Pause, Play, RotateCcw, ShieldCheck } from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { AnimatedNumber } from "@/components/animated-number";

interface RejectedRecord {
  id: string;
  source: string;
  resourceType: string;
  timestamp: string;
  errorReason: string;
  rejectionCode: string;
}

type Tab = "endpoints" | "rejected" | "credentials";

const LANES = ["Patient", "Observation", "Condition", "MedicationRequest", "AllergyIntolerance"] as const;
const ENDPOINTS = [
  { res: "Patient", path: "/api/v1/patient-context/imports/fhir-r4", map: "Name, DOB, Sex, Identifier, MRN", limit: "120/min", sync: "2026-11-30 04:12", status: "Configured (Simulated)" },
  { res: "Observation", path: "/api/v1/patient-context/imports/csv/Observation", map: "BP, Pulse, Weight, Height (LOINC units)", limit: "300/min", sync: "2026-11-30 05:00", status: "Configured (Simulated)" },
  { res: "Condition", path: "/api/v1/patient-context/imports/json", map: "ICD-10, SNOMED-CT Problem List", limit: "120/min", sync: "2026-11-29 18:30", status: "Configured (Simulated)" },
  { res: "MedicationRequest", path: "/api/v1/patient-context/imports/json", map: "RxNorm active therapy, dose, frequency", limit: "120/min", sync: "2026-11-29 14:20", status: "Configured (Simulated)" },
  { res: "AllergyIntolerance", path: "/api/v1/patient-context/imports/json", map: "Substance, manifestation, verified status", limit: "120/min", sync: "2026-11-28 10:15", status: "Configured (Simulated)" }
];
const ACCOUNTS = [
  { id: "svc_lab_import", client: "East Clinic LIS Adapter", scopes: "observations:import, patient:match", quota: "Reference only", q: 0, expiry: "Not provisioned", status: "Not provisioned · demo specification" },
  { id: "svc_fhir_gateway", client: "North Clinic EHR Gateway", scopes: "patient:read, encounter:read", quota: "Reference only", q: 0, expiry: "Not provisioned", status: "Not provisioned · demo specification" },
  { id: "svc_audit_exporter", client: "Institutional Audit Exporter", scopes: "audit:read (masked PHI)", quota: "Reference only", q: 0, expiry: "Not provisioned", status: "Not provisioned · demo specification" }
];

export function IntegrationsCenter() {
  const [notice, setNotice] = useState<string | null>(null);
  const reduceMotion = useReducedMotion();
  const [activeTab, setActiveTab] = useState<Tab>("endpoints");
  const [retryingId, setRetryingId] = useState<string | null>(null);
  const [flowPaused, setFlowPaused] = useState(false);
  const flowRef = useRef<SVGSVGElement>(null);

  const [rejectedRecords, setRejectedRecords] = useState<RejectedRecord[]>([
    { id: "ERR-IMP-092", source: "LabFeed-EastClinic", resourceType: "Observation", timestamp: "2026-11-29 08:15", errorReason: "Conflicting fasting glucose records received within same minute", rejectionCode: "DATA_CONFLICT_UNRESOLVED" },
    { id: "ERR-IMP-087", source: "Kiosk-Vital-04", resourceType: "Observation", timestamp: "2026-11-28 14:22", errorReason: "Unrecognized blood pressure unit 'kPa' instead of standard 'mmHg'", rejectionCode: "UNIT_VALIDATION_FAILURE" },
    { id: "ERR-IMP-071", source: "FHIR-External-P1", resourceType: "Patient", timestamp: "2026-11-27 16:04", errorReason: "Tenant ID mismatch on cross-facility patient resource ingestion", rejectionCode: "CROSS_TENANT_PROHIBITED" }
  ]);

  const handleRetry = (id: string) => {
    setRetryingId(id);
    setTimeout(() => {
      setRetryingId(null);
      setNotice(`Retry simulation completed for ${id}. Error status preserved in demonstration mode.`);
    }, 800);
  };

  const togglePause = () => {
    const svg = flowRef.current;
    if (svg) {
      if (flowPaused) svg.unpauseAnimations();
      else svg.pauseAnimations();
    }
    setFlowPaused((v) => !v);
  };

  const tabs: { id: Tab; label: ReactNode }[] = [
    { id: "endpoints", label: "Endpoints & Mapping" },
    { id: "rejected", label: (<><span>Rejected Records Queue</span> <span className="int-count">{rejectedRecords.length}</span></>) },
    { id: "credentials", label: "Service Accounts & Scopes" }
  ];

  return (
    <div className="int-root">
      {notice ? (
        <div role="status" className="glass-panel mt-3 p-3 text-xs leading-relaxed">
          <strong>Demonstration notice:</strong> {notice}
        </div>
      ) : null}
      <PageHeading
        eyebrow="Interoperability · FHIR R4 & adapters"
        title="Integrations Center"
        description="FHIR R4 read adapters, import mapping validation, service accounts, and rejected record reconciliation. Secrets are strictly omitted."
        action={
          <div className="flex flex-wrap items-center gap-2">
            <StatusPill tone="neutral">Synthetic fixture</StatusPill>
            <StatusPill tone="info">Read-only FHIR R4</StatusPill>
            <StatusPill tone="neutral">No EHR write-back</StatusPill>
          </div>
        }
      />

      <div className="int-status glass-panel">
        <div className="int-status-text"><Network size={16} className="int-accent-ico shrink-0" /><span><strong>Integration Connection Status:</strong> FHIR R4 read adapters and CDS Hooks endpoints are configured interface specifications; no external production EHR feed is genuinely connected. Ingestion tables and quarantine queues below reflect simulated test feeds.</span></div>
        <StatusPill tone="neutral">Configured specifications (Not connected)</StatusPill>
      </div>

      {/* Live pipeline: illustrative simulated feed */}
      <section className="int-pipe glass-panel" aria-label="Simulated ingestion flow">
        <div className="int-pipe-head">
          <span className="int-pipe-title"><span className="int-live-dot" aria-hidden="true" /> Simulated ingestion flow</span>
          <button type="button" className="int-pause" aria-pressed={flowPaused} onClick={togglePause}>
            {flowPaused ? <Play size={12} /> : <Pause size={12} />} {flowPaused ? "Play flow" : "Pause flow"}
          </button>
        </div>
        <svg ref={flowRef} className="int-pipe-svg" viewBox="0 0 960 270" role="img" aria-label="Five FHIR resource feeds flow into a validation gate, then to the canonical timeline or quarantine">
          <defs>
            <linearGradient id="int-lane" x1="0" x2="1"><stop offset="0" stopColor="#7CD6FF" /><stop offset="1" stopColor="#8B5CF6" /></linearGradient>
            <linearGradient id="int-out" x1="0" x2="1"><stop offset="0" stopColor="#3B6BFF" /><stop offset="1" stopColor="#16C784" /></linearGradient>
            <filter id="int-glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3" result="b" /><feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
          </defs>
          {LANES.map((lane, i) => {
            const y = 26 + i * 54;
            const d = `M 150 ${y} C 300 ${y}, 330 135, 420 135`;
            return (
              <g key={lane}>
                <text x="18" y={y + 4} className="int-lane-label">{lane}</text>
                <path d={d} className="int-wire" stroke="url(#int-lane)" />
                <circle r="4" className="int-packet" filter="url(#int-glow)">
                  <animateMotion dur={`${2.2 + (i % 3) * 0.5}s`} begin={`${i * 0.35}s`} repeatCount="indefinite" path={d} />
                </circle>
              </g>
            );
          })}
          <rect x="420" y="100" width="120" height="70" rx="18" className="int-gate" />
          <text x="480" y="132" textAnchor="middle" className="int-gate-title">Validation</text>
          <text x="480" y="152" textAnchor="middle" className="int-gate-sub">schema · units · tenant</text>
          <path d="M 540 135 C 640 135, 660 70, 780 70" className="int-wire-out" stroke="url(#int-out)" />
          <path d="M 540 135 C 640 135, 660 200, 780 200" className="int-wire-bad" />
          <circle r="4" className="int-packet-ok" filter="url(#int-glow)">
            <animateMotion dur="2.6s" repeatCount="indefinite" path="M 540 135 C 640 135, 660 70, 780 70" />
          </circle>
          <circle r="4" className="int-packet-bad" filter="url(#int-glow)">
            <animateMotion dur="3.4s" begin="1.1s" repeatCount="indefinite" path="M 540 135 C 640 135, 660 200, 780 200" />
          </circle>
          <rect x="780" y="40" width="160" height="60" rx="16" className="int-out-card" />
          <text x="860" y="66" textAnchor="middle" className="int-out-title">Canonical timeline</text>
          <text x="860" y="86" textAnchor="middle" className="int-out-sub">validated records only</text>
          <rect x="780" y="170" width="160" height="60" rx="16" className="int-out-card int-out-bad" />
          <text x="860" y="196" textAnchor="middle" className="int-out-title">Quarantine</text>
          <text x="860" y="216" textAnchor="middle" className="int-out-sub">rejected, held for review</text>
        </svg>
        <div className="int-pipe-foot">
          <span>Quarantined records:</span>
          <AnimatedNumber value={rejectedRecords.length} pad={2} className="int-pipe-count" />
          <span className="int-pipe-note">Flow animates for presentation. Counts shown are the fixture quarantine list.</span>
        </div>
      </section>

      {/* Tabs with a sliding underline */}
      <div className="int-tabs">
        {tabs.map((t) => {
          const on = activeTab === t.id;
          return (
            <button
              key={t.id}
              type="button"
              aria-pressed={on}
              onClick={() => setActiveTab(t.id)}
              className={`int-tab${on ? " is-on" : ""}`}
            >
              {t.label}
              {on ? <motion.span layoutId="int-underline" className="int-tab-line" transition={reduceMotion ? { duration: 0 } : { type: "spring", stiffness: 460, damping: 40 }} /> : null}
            </button>
          );
        })}
      </div>

      {activeTab === "endpoints" ? (
        <div className="int-stack">
          <section className="int-card glass-panel">
            <div className="int-head">
              <div>
                <h2 className="int-title">FHIR R4 Ingestion Endpoints</h2>
                <p className="int-sub">Standards-based import routes with strict schema validation</p>
              </div>
              <StatusPill tone="neutral">5 configured specifications</StatusPill>
            </div>
            <div className="int-table-wrap" tabIndex={0} role="region" aria-label="Scrollable FHIR R4 ingestion endpoints table">
              <table className="int-table">
                <thead><tr><th>Resource</th><th>API Route</th><th>Supported Mappings</th><th>Rate Limit</th><th>Last Ingestion Sync</th><th>Status</th></tr></thead>
                <tbody>
                  {ENDPOINTS.map((row, i) => (
                    <tr key={row.res} style={{ animationDelay: `${0.1 + i * 0.07}s` }}>
                      <td><span className="int-res">{row.res}</span></td>
                      <td><code className="int-path">{row.path}</code></td>
                      <td className="int-muted">{row.map}</td>
                      <td><span className="int-mono">{row.limit}</span></td>
                      <td className="int-muted int-small">{row.sync}</td>
                      <td><StatusPill tone="neutral">{row.status}</StatusPill></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="int-card glass-panel">
            <div className="int-head">
              <div>
                <h3 className="int-title int-title-sm">HL7 CDS Hooks 2.0.1 Integration Surface</h3>
                <p className="int-sub">Configured hooks for workflow-triggered clinical decision support without EHR lock-in.</p>
              </div>
              <StatusPill tone="neutral">Planned Specification (Not connected)</StatusPill>
            </div>
            <div className="int-hooks">
              {[
                { name: "patient-view", note: "Triggers when clinician opens chart; checks hypertension follow-up due dates." },
                { name: "order-select", note: "Evaluates antihypertensive therapy adjustments against guideline contraindications." },
                { name: "encounter-start", note: "Validates presence of essential vital observations (BP, pulse) before drafting." }
              ].map((h, i) => (
                <div key={h.name} className="int-hook" style={{ animationDelay: `${0.15 + i * 0.09}s` }}>
                  <div className="int-hook-name">{h.name}</div>
                  <div className="int-hook-note">{h.note}</div>
                </div>
              ))}
            </div>
          </section>
        </div>
      ) : null}

      {activeTab === "rejected" ? (
        <section className="int-card glass-panel">
          <div className="int-head">
            <div>
              <h2 className="int-title">Rejected Ingestion Records &amp; Error Reconciliation</h2>
              <p className="int-sub">Invalid schemas, unit errors, or cross-tenant data attempts</p>
            </div>
            <StatusPill tone="danger">{rejectedRecords.length} records in quarantine</StatusPill>
          </div>
          <div className="int-table-wrap" tabIndex={0} role="region" aria-label="Scrollable rejected ingestion records table">
            <table className="int-table">
              <thead><tr><th>Rejection ID</th><th>Source Feed</th><th>Resource</th><th>Timestamp</th><th>Error &amp; Diagnostic Reason</th><th>Rejection Code</th><th><span className="sr-only">Actions</span></th></tr></thead>
              <tbody>
                {rejectedRecords.map((rec, i) => (
                  <tr key={rec.id} style={{ animationDelay: `${0.08 + i * 0.08}s` }}>
                    <td><span className="int-rej-id">{rec.id}</span></td>
                    <td className="int-strong">{rec.source}</td>
                    <td><span className="int-chip">{rec.resourceType}</span></td>
                    <td className="int-muted int-small">{rec.timestamp}</td>
                    <td className="int-reason">{rec.errorReason}</td>
                    <td><code className="int-code">{rec.rejectionCode}</code></td>
                    <td>
                      <button type="button" className="int-revalidate" disabled={retryingId === rec.id} onClick={() => handleRetry(rec.id)}>
                        <RotateCcw size={12} className={retryingId === rec.id ? "animate-spin" : ""} /> Re-validate
                        {retryingId === rec.id ? <span className="int-progress" aria-hidden="true" /> : null}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="int-foot">All rejected records are held in quarantine to prevent corrupting canonical longitudinal patient timelines.</div>
        </section>
      ) : null}

      {activeTab === "credentials" ? (
        <section className="int-card glass-panel">
          <div className="int-head">
            <div>
              <h2 className="int-title">Authorized Integration Accounts &amp; Scopes</h2>
              <p className="int-sub">Illustrative account/scope matrix only · no live integration accounts or credentials are provisioned</p>
            </div>
            <StatusPill tone="neutral">No credentials provisioned</StatusPill>
          </div>
          <div className="int-table-wrap" tabIndex={0} role="region" aria-label="Scrollable authorized integration accounts table">
            <table className="int-table">
              <thead><tr><th>Account Identity</th><th>System Client</th><th>Granted Scopes</th><th>Rate Quota</th><th>Expiry</th><th>Security State</th></tr></thead>
              <tbody>
                {ACCOUNTS.map((row, i) => (
                  <tr key={row.id} style={{ animationDelay: `${0.08 + i * 0.08}s` }}>
                    <td><code className="int-acct">{row.id}</code></td>
                    <td className="int-strong">{row.client}</td>
                    <td><code className="int-path">{row.scopes}</code></td>
                    <td>
                      <div className="int-quota-label">{row.quota}</div>
                      <div className="int-meter"><motion.span className="int-meter-fill" initial={reduceMotion ? false : { scaleX: 0 }} animate={{ scaleX: row.q }} transition={reduceMotion ? { duration: 0 } : { duration: 1.1, ease: [0.2, 0.8, 0.2, 1], delay: 0.2 + i * 0.1 }} /></div>
                    </td>
                    <td className="int-muted int-small">{row.expiry}</td>
                    <td><StatusPill tone="neutral">{row.status}</StatusPill></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="int-foot"><ShieldCheck size={14} className="int-teal-ico shrink-0" /><span>Credential-handling requirement for a future deployment: secrets must remain server-side. This synthetic screen contains no live credentials.</span></div>
        </section>
      ) : null}
    </div>
  );
}
