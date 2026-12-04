"use client";

import { useState } from "react";
import {
  AlertTriangle, ArrowUpRight, CheckCircle2, Clock, Database,
  FileCheck2, FileSpreadsheet, KeyRound, Network, RefreshCw,
  RotateCcw, ShieldCheck, XCircle
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";

interface RejectedRecord {
  id: string;
  source: string;
  resourceType: string;
  timestamp: string;
  errorReason: string;
  rejectionCode: string;
}

export function IntegrationsCenter() {
  const [activeTab, setActiveTab] = useState<"endpoints" | "rejected" | "credentials">("endpoints");
  const [retryingId, setRetryingId] = useState<string | null>(null);

  const [rejectedRecords, setRejectedRecords] = useState<RejectedRecord[]>([
    {
      id: "ERR-IMP-092",
      source: "LabFeed-EastClinic",
      resourceType: "Observation",
      timestamp: "2026-11-29 08:15",
      errorReason: "Conflicting fasting glucose records received within same minute",
      rejectionCode: "DATA_CONFLICT_UNRESOLVED"
    },
    {
      id: "ERR-IMP-087",
      source: "Kiosk-Vital-04",
      resourceType: "Observation",
      timestamp: "2026-11-28 14:22",
      errorReason: "Unrecognized blood pressure unit 'kPa' instead of standard 'mmHg'",
      rejectionCode: "UNIT_VALIDATION_FAILURE"
    },
    {
      id: "ERR-IMP-071",
      source: "FHIR-External-P1",
      resourceType: "Patient",
      timestamp: "2026-11-27 16:04",
      errorReason: "Tenant ID mismatch on cross-facility patient resource ingestion",
      rejectionCode: "CROSS_TENANT_PROHIBITED"
    }
  ]);

  const handleRetry = (id: string) => {
    setRetryingId(id);
    setTimeout(() => {
      setRetryingId(null);
      alert(`Retry simulation completed for ${id}. Error status preserved in demonstration mode.`);
    }, 800);
  };

  return (
    <>
      <PageHeading
        eyebrow="Interoperability · FHIR R4 & adapters"
        title="Integrations Center"
        description="FHIR R4 read adapters, import mapping validation, service accounts, and rejected record reconciliation. Secrets are strictly omitted."
        action={
          <div className="flex items-center gap-2">
            <StatusPill tone="info">Read-only FHIR R4</StatusPill>
            <StatusPill tone="neutral">No EHR write-back</StatusPill>
          </div>
        }
      />

      {/* Integration Connection Status Disclaimer */}
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-boundary bg-white p-3.5 text-xs shadow-xs">
        <div className="flex items-center gap-2.5 text-slate-700">
          <Network size={16} className="text-accent shrink-0" />
          <span>
            <strong>Integration Connection Status:</strong> FHIR R4 read adapters and CDS Hooks endpoints are configured interface specifications; no external production EHR feed is genuinely connected. Ingestion tables and quarantine queues below reflect simulated test feeds.
          </span>
        </div>
        <StatusPill tone="neutral">Configured specifications (Not connected)</StatusPill>
      </div>

      {/* Navigation tabs */}
      <div className="mb-4 flex flex-wrap items-center gap-2 border-b border-slate-200 pb-2 text-xs">
        <button
          type="button"
          onClick={() => setActiveTab("endpoints")}
          className={`px-3 py-1.5 rounded-lg font-bold transition ${
            activeTab === "endpoints" ? "bg-ink text-white" : "bg-white text-muted hover:text-ink border border-slate-200"
          }`}
        >
          Endpoints & Mapping
        </button>
        <button
          type="button"
          onClick={() => setActiveTab("rejected")}
          className={`px-3 py-1.5 rounded-lg font-bold transition flex items-center gap-1.5 ${
            activeTab === "rejected" ? "bg-ink text-white" : "bg-white text-muted hover:text-ink border border-slate-200"
          }`}
        >
          <span>Rejected Records Queue</span>
          <span className="rounded-full bg-red-100 text-red-700 px-1.5 py-0.2 text-[10px] font-bold">
            {rejectedRecords.length}
          </span>
        </button>
        <button
          type="button"
          onClick={() => setActiveTab("credentials")}
          className={`px-3 py-1.5 rounded-lg font-bold transition ${
            activeTab === "credentials" ? "bg-ink text-white" : "bg-white text-muted hover:text-ink border border-slate-200"
          }`}
        >
          Service Accounts & Scopes
        </button>
      </div>

      {activeTab === "endpoints" ? (
        <div className="space-y-4">
          {/* FHIR R4 Endpoints Inventory */}
          <section className="panel">
            <div className="panel-header">
              <div>
                <h2 className="panel-title">FHIR R4 Ingestion Endpoints</h2>
                <p className="panel-subtitle">Standards-based import routes with strict schema validation</p>
              </div>
              <StatusPill tone="neutral">5 configured specifications</StatusPill>
            </div>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Resource</th>
                    <th>API Route</th>
                    <th>Supported Mappings</th>
                    <th>Rate Limit</th>
                    <th>Last Ingestion Sync</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {[
                    { res: "Patient", path: "/api/v1/patient-context/imports/fhir-r4", map: "Name, DOB, Sex, Identifier, MRN", limit: "120/min", sync: "2026-11-30 04:12", status: "Configured (Simulated)" },
                    { res: "Observation", path: "/api/v1/patient-context/imports/csv/Observation", map: "BP, Pulse, Weight, Height (LOINC units)", limit: "300/min", sync: "2026-11-30 05:00", status: "Configured (Simulated)" },
                    { res: "Condition", path: "/api/v1/patient-context/imports/json", map: "ICD-10, SNOMED-CT Problem List", limit: "120/min", sync: "2026-11-29 18:30", status: "Configured (Simulated)" },
                    { res: "MedicationRequest", path: "/api/v1/patient-context/imports/json", map: "RxNorm active therapy, dose, frequency", limit: "120/min", sync: "2026-11-29 14:20", status: "Configured (Simulated)" },
                    { res: "AllergyIntolerance", path: "/api/v1/patient-context/imports/json", map: "Substance, manifestation, verified status", limit: "120/min", sync: "2026-11-28 10:15", status: "Configured (Simulated)" }
                  ].map((row) => (
                    <tr key={row.res}>
                      <td><span className="font-extrabold text-ink">{row.res}</span></td>
                      <td><code className="font-mono text-[10px] text-accent font-bold">{row.path}</code></td>
                      <td className="text-xs text-muted">{row.map}</td>
                      <td><span className="font-mono text-xs">{row.limit}</span></td>
                      <td className="text-[10px] text-muted">{row.sync}</td>
                      <td><StatusPill tone="neutral">{row.status}</StatusPill></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          {/* CDS Hooks 2.0.1 Specification */}
          <section className="panel p-5">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="text-sm font-extrabold text-ink">HL7 CDS Hooks 2.0.1 Integration Surface</h3>
                <p className="mt-1 text-xs text-muted leading-relaxed">
                  Configured hooks for workflow-triggered clinical decision support without EHR lock-in.
                </p>
              </div>
              <StatusPill tone="neutral">Planned Specification (Not connected)</StatusPill>
            </div>
            <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-3 text-xs">
              <div className="rounded-lg border border-slate-100 bg-slate-50 p-3">
                <div className="font-bold text-ink">patient-view</div>
                <div className="text-[11px] text-muted mt-1">Triggers when clinician opens chart; checks hypertension follow-up due dates.</div>
              </div>
              <div className="rounded-lg border border-slate-100 bg-slate-50 p-3">
                <div className="font-bold text-ink">order-select</div>
                <div className="text-[11px] text-muted mt-1">Evaluates antihypertensive therapy adjustments against guideline contraindications.</div>
              </div>
              <div className="rounded-lg border border-slate-100 bg-slate-50 p-3">
                <div className="font-bold text-ink">encounter-start</div>
                <div className="text-[11px] text-muted mt-1">Validates presence of essential vital observations (BP, pulse) before drafting.</div>
              </div>
            </div>
          </section>
        </div>
      ) : null}

      {activeTab === "rejected" ? (
        <section className="panel">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">Rejected Ingestion Records & Error Reconciliation</h2>
              <p className="panel-subtitle">Invalid schemas, unit errors, or cross-tenant data attempts</p>
            </div>
            <StatusPill tone="danger">{rejectedRecords.length} records in quarantine</StatusPill>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Rejection ID</th>
                  <th>Source Feed</th>
                  <th>Resource</th>
                  <th>Timestamp</th>
                  <th>Error & Diagnostic Reason</th>
                  <th>Rejection Code</th>
                  <th><span className="sr-only">Actions</span></th>
                </tr>
              </thead>
              <tbody>
                {rejectedRecords.map((rec) => (
                  <tr key={rec.id}>
                    <td><span className="font-mono text-xs font-bold text-red-600">{rec.id}</span></td>
                    <td className="text-xs font-semibold text-ink">{rec.source}</td>
                    <td><span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-mono">{rec.resourceType}</span></td>
                    <td className="text-[10px] text-muted">{rec.timestamp}</td>
                    <td className="text-xs text-ink max-w-[280px]">{rec.errorReason}</td>
                    <td><code className="text-[10px] font-mono text-caution">{rec.rejectionCode}</code></td>
                    <td>
                      <button
                        type="button"
                        className="button button-secondary !py-1 !px-2.5 text-xs"
                        disabled={retryingId === rec.id}
                        onClick={() => handleRetry(rec.id)}
                      >
                        <RotateCcw size={12} className={retryingId === rec.id ? "animate-spin" : ""} />
                        Re-validate
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="p-4 border-t border-slate-100 text-[11px] text-muted">
            All rejected records are held in quarantine to prevent corrupting canonical longitudinal patient timelines.
          </div>
        </section>
      ) : null}

      {activeTab === "credentials" ? (
        <section className="panel">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">Authorized Integration Accounts & Scopes</h2>
              <p className="panel-subtitle">Strict credential minimization · Passwords and tokens omitted</p>
            </div>
            <StatusPill tone="info">No secrets displayed</StatusPill>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Account Identity</th>
                  <th>System Client</th>
                  <th>Granted Scopes</th>
                  <th>Rate Quota</th>
                  <th>Expiry</th>
                  <th>Security State</th>
                </tr>
              </thead>
              <tbody>
                {[
                  { id: "svc_lab_import", client: "East Clinic LIS Adapter", scopes: "observations:import, patient:match", quota: "1000 req/hr", expiry: "2027-01-01", status: "Active (MFA service token)" },
                  { id: "svc_fhir_gateway", client: "North Clinic EHR Gateway", scopes: "patient:read, encounter:read", quota: "2500 req/hr", expiry: "2027-06-30", status: "Active (TLS client cert)" },
                  { id: "svc_audit_exporter", client: "Institutional Audit Exporter", scopes: "audit:read (masked PHI)", quota: "500 req/hr", expiry: "2027-03-31", status: "Active (Scoped token)" }
                ].map((row) => (
                  <tr key={row.id}>
                    <td><code className="font-mono text-xs font-bold text-ink">{row.id}</code></td>
                    <td className="text-xs font-semibold text-ink">{row.client}</td>
                    <td><code className="text-[10px] text-accent font-mono">{row.scopes}</code></td>
                    <td className="text-xs">{row.quota}</td>
                    <td className="text-[10px] text-muted">{row.expiry}</td>
                    <td><StatusPill tone="success">{row.status}</StatusPill></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="p-4 border-t border-slate-100 text-[11px] text-muted flex items-center gap-2">
            <ShieldCheck size={14} className="text-teal shrink-0" />
            <span>Zero-Trust Credential Standard: Passwords and private keys are never stored in or returned to frontend browsers.</span>
          </div>
        </section>
      ) : null}
    </>
  );
}
