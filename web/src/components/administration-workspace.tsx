"use client";

import { useState } from "react";
import {
  AlertTriangle, Building2, CheckCircle2, ChevronRight, Clock,
  KeyRound, LockKeyhole, ShieldAlert, ShieldCheck, UserCheck, Users, X
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";

export function AdministrationWorkspace() {
  const [activeTab, setActiveTab] = useState<"tenant" | "roles" | "mfa" | "breakglass">("tenant");
  const [showBreakGlassModal, setShowBreakGlassModal] = useState(false);
  const [breakGlassReason, setBreakGlassReason] = useState("");

  return (
    <>
      <PageHeading
        eyebrow="Governance · tenant configuration & security"
        title="Administration"
        description="Tenant hierarchy, role-based access control grants, MFA enforcement policy, active sessions, and emergency break-glass override protocol."
        action={
          <button
            className="button button-danger"
            onClick={() => setShowBreakGlassModal(true)}
          >
            <ShieldAlert size={14} /> Emergency break-glass override
          </button>
        }
      />

      {/* Tabs */}
      <div className="mb-4 flex flex-wrap items-center gap-2 border-b border-slate-200 pb-2 text-xs">
        <button
          type="button"
          onClick={() => setActiveTab("tenant")}
          className={`px-3 py-1.5 rounded-lg font-bold transition ${
            activeTab === "tenant" ? "bg-ink text-white" : "bg-white text-muted hover:text-ink border border-slate-200"
          }`}
        >
          Tenant & Facility Hierarchy
        </button>
        <button
          type="button"
          onClick={() => setActiveTab("roles")}
          className={`px-3 py-1.5 rounded-lg font-bold transition ${
            activeTab === "roles" ? "bg-ink text-white" : "bg-white text-muted hover:text-ink border border-slate-200"
          }`}
        >
          Role Matrix & Permissions
        </button>
        <button
          type="button"
          onClick={() => setActiveTab("mfa")}
          className={`px-3 py-1.5 rounded-lg font-bold transition ${
            activeTab === "mfa" ? "bg-ink text-white" : "bg-white text-muted hover:text-ink border border-slate-200"
          }`}
        >
          MFA & Active Sessions
        </button>
        <button
          type="button"
          onClick={() => setActiveTab("breakglass")}
          className={`px-3 py-1.5 rounded-lg font-bold transition ${
            activeTab === "breakglass" ? "bg-ink text-white" : "bg-white text-muted hover:text-ink border border-slate-200"
          }`}
        >
          Break-Glass Protocol
        </button>
      </div>

      {activeTab === "tenant" ? (
        <div className="space-y-4">
          <section className="panel p-5">
            <div className="flex items-start justify-between border-b border-slate-100 pb-4">
              <div className="flex items-center gap-3">
                <div className="grid h-12 w-12 place-items-center rounded-2xl bg-[#eff4ff] text-accent font-extrabold text-base">
                  DC
                </div>
                <div>
                  <h2 className="text-base font-extrabold text-ink">Demo Clinic Organization</h2>
                  <div className="text-xs text-muted font-mono">Tenant ID: tenant_demo_01 · Residency: Local (Pakistan Private Pilot)</div>
                </div>
              </div>
              <StatusPill tone="success">Active Tenant</StatusPill>
            </div>

            <div className="mt-4">
              <h3 className="text-xs font-extrabold text-ink mb-2">Registered Healthcare Facilities & Sites:</h3>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                {[
                  { name: "North Clinic", type: "Primary Care Outpatient", code: "SITE-NC-01", patients: 2 },
                  { name: "East Clinic", type: "Community Health Center", code: "SITE-EC-02", patients: 1 },
                  { name: "Central Clinic", type: "Diagnostic Hub", code: "SITE-CC-03", patients: 1 }
                ].map((s) => (
                  <div key={s.code} className="rounded-xl border border-slate-100 bg-slate-50 p-3.5">
                    <div className="font-extrabold text-sm text-ink">{s.name}</div>
                    <div className="text-[11px] text-muted">{s.type}</div>
                    <div className="mt-2 flex items-center justify-between text-[10px] text-muted pt-2 border-t border-slate-200">
                      <span className="font-mono">{s.code}</span>
                      <span>{s.patients} synthetic patients</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </section>

          <div className="rounded-xl border border-boundary bg-white/80 p-4 text-xs text-muted leading-relaxed">
            <strong>Data Boundary:</strong> Tenant isolation is strictly resolved server-side and reinforced via PostgreSQL Row-Level Security (RLS). Cross-tenant queries are blocked by default.
          </div>
        </div>
      ) : null}

      {activeTab === "roles" ? (
        <section className="panel">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">Role-Based & Attribute-Based Access Control (RBAC/ABAC)</h2>
              <p className="panel-subtitle">Restrictive privilege model adhering to clinical safety rules</p>
            </div>
            <StatusPill tone="info">Least privilege principle</StatusPill>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Role Name</th>
                  <th>Clinical Scope</th>
                  <th>Permitted Capabilities</th>
                  <th>Restrictions</th>
                </tr>
              </thead>
              <tbody>
                {[
                  {
                    role: "Clinician",
                    scope: "Assigned patients under care relationship",
                    perm: "View patient context, review decision drafts, edit drafts, sign attestations",
                    restr: "No cross-tenant access; cannot approve guideline sources or mutate rule packs"
                  },
                  {
                    role: "Clinical Safety Reviewer",
                    scope: "Guideline & rule pack governance",
                    perm: "Approve/reject rule packs, review evidence sources, evaluate safety hazard logs",
                    restr: "Not automatically granted chart access to unrelated patient records"
                  },
                  {
                    role: "Tenant Administrator",
                    scope: "Facility user & site management",
                    perm: "Manage user invitations, configure MFA policies, audit site access",
                    restr: "Cannot view clinical decision drafts or attest patient records"
                  },
                  {
                    role: "Security Auditor",
                    scope: "Read-only security & audit inspection",
                    perm: "Inspect append-only audit ledger, verify hash chains, review session logs",
                    restr: "Patient health identifiers are masked; cannot alter any data"
                  },
                  {
                    role: "Platform Operator",
                    scope: "Infrastructure uptime & hosting",
                    perm: "Monitor service latency, view OTel traces, database readiness checks",
                    restr: "Strictly zero access to clinical charts or patient data"
                  }
                ].map((r) => (
                  <tr key={r.role}>
                    <td><strong className="text-xs text-ink">{r.role}</strong></td>
                    <td className="text-xs text-ink">{r.scope}</td>
                    <td className="text-xs text-slate-700 max-w-xs">{r.perm}</td>
                    <td className="text-xs text-muted max-w-xs">{r.restr}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ) : null}

      {activeTab === "mfa" ? (
        <div className="space-y-4">
          <section className="panel p-5">
            <div className="flex items-start justify-between">
              <div>
                <h2 className="text-base font-extrabold text-ink">Multi-Factor Authentication (MFA) Policy</h2>
                <p className="mt-1 text-xs text-muted">
                  Enforced via OIDC identity provider (Keycloak). Step-up authentication required for attestation and privileged approvals.
                </p>
              </div>
              <StatusPill tone="success">MFA Enforced</StatusPill>
            </div>
            <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 text-xs">
              <div className="rounded-xl border border-slate-100 bg-slate-50 p-3.5 space-y-1">
                <div className="font-extrabold text-ink">Privileged Roles (Admin, Reviewer)</div>
                <div className="text-muted text-[11px]">Hardware security key (FIDO2/WebAuthn) or TOTP mandatory. Session expiry: 4 hours.</div>
              </div>
              <div className="rounded-xl border border-slate-100 bg-slate-50 p-3.5 space-y-1">
                <div className="font-extrabold text-ink">Clinical Roles (Clinician, Attestor)</div>
                <div className="text-muted text-[11px]">TOTP authenticator mandatory. Step-up confirmation required on chart finalization.</div>
              </div>
            </div>
          </section>

          {/* Active Sessions */}
          <section className="panel">
            <div className="panel-header">
              <h3 className="panel-title">Active Demonstration Sessions</h3>
              <span className="text-xs text-muted">1 active session</span>
            </div>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>User Subject</th>
                    <th>Role</th>
                    <th>Client IP & User Agent</th>
                    <th>Authenticated At</th>
                    <th>Session Status</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td><span className="font-bold text-ink">demo.clinician@demo.clinic</span></td>
                    <td><span className="font-mono text-xs">clinician</span></td>
                    <td><span className="text-xs text-muted">127.0.0.1 · Chrome / Next.js Client</span></td>
                    <td><span className="text-xs">2026-11-30 05:08</span></td>
                    <td><StatusPill tone="success">Authenticated</StatusPill></td>
                  </tr>
                </tbody>
              </table>
            </div>
          </section>
        </div>
      ) : null}

      {activeTab === "breakglass" ? (
        <section className="panel p-5">
          <div className="flex items-start justify-between border-b border-slate-100 pb-3">
            <div>
              <h2 className="text-base font-extrabold text-ink">Break-Glass Emergency Protocol</h2>
              <p className="mt-1 text-xs text-muted">
                Governed override mechanism for life-threatening acute emergencies.
              </p>
            </div>
            <StatusPill tone="danger">High-Risk Procedure</StatusPill>
          </div>
          <div className="my-4 space-y-3 text-xs leading-relaxed text-slate-700">
            <p>
              In extreme clinical emergencies where a patient cannot give consent or when an unassigned clinician must immediately review chart context, the break-glass procedure temporarily elevates read permissions.
            </p>
            <div className="rounded-xl border border-amber-200 bg-amber-50/60 p-4 space-y-2 text-amber-900">
              <div className="font-extrabold flex items-center gap-1.5">
                <AlertTriangle size={15} /> Mandatory Security Invariants:
              </div>
              <ul className="list-disc pl-5 space-y-1 text-[11px] text-amber-800">
                <li>Requires strong step-up MFA and explicit clinical justification reason code.</li>
                <li>Strict time limit: maximum 2 hours duration before automatic credential revocation.</li>
                <li>Immediate high-priority alert dispatched to Security Officer and Clinic Director.</li>
                <li>Mandatory retrospective audit review required within 24 hours of invocation.</li>
                <li>No broad &ldquo;admin can see all patients&rdquo; convenience permission is permitted.</li>
              </ul>
            </div>
          </div>
        </section>
      ) : null}

      {/* Break-Glass Modal */}
      {showBreakGlassModal ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4 backdrop-blur-xs">
          <div className="w-full max-w-lg rounded-2xl border border-boundary bg-white p-6 shadow-2xl">
            <div className="flex items-start justify-between border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <ShieldAlert size={20} className="text-red-600" />
                <h3 className="text-base font-extrabold text-ink">Initiate Emergency Break-Glass Override</h3>
              </div>
              <button
                type="button"
                className="rounded-lg p-1.5 text-muted hover:bg-slate-100"
                onClick={() => setShowBreakGlassModal(false)}
              >
                <X size={18} />
              </button>
            </div>
            <div className="my-4 space-y-3 text-xs leading-relaxed">
              <div className="rounded-lg bg-red-50 p-3 text-red-800 text-[11px]">
                <strong>Warning:</strong> Initiating break-glass generates an immutable, tamper-evident security audit record and notifies the security compliance committee.
              </div>
              <div>
                <label htmlFor="bg-reason" className="block font-bold text-ink mb-1">
                  Clinical emergency reason (required for audit)
                </label>
                <textarea
                  id="bg-reason"
                  className="input min-h-20 text-xs"
                  placeholder="State the acute clinical emergency, patient identifier, and immediate care necessity..."
                  value={breakGlassReason}
                  onChange={(e) => setBreakGlassReason(e.target.value)}
                />
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
              <button
                type="button"
                className="button button-secondary"
                onClick={() => setShowBreakGlassModal(false)}
              >
                Cancel
              </button>
              <button
                type="button"
                className="button button-danger"
                disabled={!breakGlassReason.trim()}
                onClick={() => {
                  alert("Break-glass request recorded in local demonstration audit trail.");
                  setShowBreakGlassModal(false);
                }}
              >
                Confirm Break-Glass (Demo)
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </>
  );
}
