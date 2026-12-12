"use client";

import { useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import {
  AlertTriangle, Building2, CheckCircle2, Clock, Fingerprint, Info, KeyRound, LockKeyhole, ShieldAlert, ShieldCheck, UserCheck, Users
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { AnimatedNumber } from "@/components/animated-number";
import { TiltCard } from "@/components/tilt-card";

type Tab = "tenant" | "roles" | "mfa" | "breakglass";

const SITES = [
  { name: "North Clinic", type: "Primary Care Outpatient", code: "SITE-NC-01", patients: 2 },
  { name: "East Clinic", type: "Community Health Center", code: "SITE-EC-02", patients: 1 },
  { name: "Central Clinic", type: "Diagnostic Hub", code: "SITE-CC-03", patients: 1 }
];

const ROLES = [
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
];

const TABS: { id: Tab; label: string }[] = [
  { id: "tenant", label: "Tenant & Facility Hierarchy" },
  { id: "roles", label: "Role Matrix & Permissions" },
  { id: "mfa", label: "MFA & Active Sessions" },
  { id: "breakglass", label: "Break-Glass Protocol" }
];

export function AdministrationWorkspace() {
  const reduceMotion = useReducedMotion();
  const [activeTab, setActiveTab] = useState<Tab>("tenant");

  return (
    <div className="ad-root">
      <PageHeading
        eyebrow="Governance · tenant configuration & security"
        title="Administration"
        description="Tenant hierarchy, role-based access control grants, MFA enforcement policy, active sessions, and emergency break-glass override protocol."
        action={
          <div className="flex flex-wrap items-center gap-2">
            <StatusPill tone="neutral">Synthetic fixture</StatusPill>
            <StatusPill tone="neutral">Non-operational governance specification</StatusPill>
          </div>
        }
      />

      {/* Tabs with a sliding underline */}
      <div className="ad-tabs" role="group" aria-label="Administration sections">
        {TABS.map((t) => {
          const on = activeTab === t.id;
          return (
            <button key={t.id} type="button" aria-pressed={on} onClick={() => setActiveTab(t.id)} className={`ad-tab${on ? " is-on" : ""}`}>
              {t.label}
              {on ? (
                <motion.span
                  layoutId="ad-underline"
                  className="ad-tab-line"
                  aria-hidden="true"
                  transition={reduceMotion ? { duration: 0 } : { type: "spring", stiffness: 460, damping: 40 }}
                />
              ) : null}
            </button>
          );
        })}
      </div>

      {activeTab === "tenant" ? (
        <div className="ad-stack">
          <section className="ad-hero glass-panel">
            <div className="ad-hero-head">
              <div className="ad-hero-id">
                <span className="ad-org-mark">DC</span>
                <div>
                  <h2 className="ad-hero-title">Demo Clinic Organization</h2>
                  <div className="ad-mono">Tenant ID: tenant_demo_01 · Synthetic fixture; no deployed tenant or residency claim</div>
                </div>
              </div>
              <StatusPill tone="neutral">Synthetic tenant fixture</StatusPill>
            </div>
            <h3 className="ad-sub-title">Registered Healthcare Facilities &amp; Sites:</h3>
            <div className="ad-sites">
              {SITES.map((s, i) => (
                <TiltCard key={s.code} className="ad-site glass-panel" index={i} max={6}>
                  <div className="ad-site-body">
                    <div className="ad-site-name"><Building2 size={14} /> {s.name}</div>
                    <div className="ad-muted">{s.type}</div>
                    <div className="ad-site-foot">
                      <span className="ad-mono">{s.code}</span>
                      <span><AnimatedNumber value={s.patients} pad={0} /> synthetic {s.patients === 1 ? "patient" : "patients"}</span>
                    </div>
                  </div>
                </TiltCard>
              ))}
            </div>
          </section>
          <div className="ad-note glass-panel">
            <strong>Data Boundary:</strong> Tenant isolation is strictly resolved server-side and reinforced via PostgreSQL Row-Level Security (RLS). Cross-tenant queries are blocked by default.
          </div>
        </div>
      ) : null}

      {activeTab === "roles" ? (
        <section className="ad-card glass-panel">
          <div className="ad-head">
            <div>
              <h2 className="ad-title">Role-Based &amp; Attribute-Based Access Control (RBAC/ABAC)</h2>
              <p className="ad-sub">Restrictive privilege model adhering to clinical safety rules</p>
            </div>
            <StatusPill tone="info">Least privilege principle</StatusPill>
          </div>
          <ul className="ad-roles">
            {ROLES.map((r, i) => (
              <li key={r.role} className="ad-role-wrap">
                <TiltCard className="ad-role glass-panel" index={i} max={5}>
                  <div className="ad-role-body">
                    <div className="ad-role-name"><ShieldCheck size={15} /> {r.role}</div>
                    <div className="ad-role-scope">{r.scope}</div>
                    <div className="ad-role-row"><CheckCircle2 size={13} /> <span>{r.perm}</span></div>
                    <div className="ad-role-row ad-role-restr"><ShieldAlert size={13} /> <span>{r.restr}</span></div>
                  </div>
                </TiltCard>
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      {activeTab === "mfa" ? (
        <div className="ad-stack">
          <section className="ad-card glass-panel">
            <div className="ad-head">
              <div>
                <h2 className="ad-title">Multi-Factor Authentication (MFA) Policy</h2>
                <p className="ad-sub">Reference policy only. A live Keycloak realm, MFA enrollment, step-up flow and production identity mapping have not been verified.</p>
              </div>
              <StatusPill tone="neutral">Not configured / not verified</StatusPill>
            </div>
            <div className="ad-policy">
              <div className="ad-policy-card">
                <div className="ad-policy-title"><KeyRound size={15} /> Privileged Roles (Admin, Reviewer)</div>
                <div className="ad-muted">Hardware security key (FIDO2/WebAuthn) or TOTP mandatory. Session expiry: 4 hours.</div>
              </div>
              <div className="ad-policy-card">
                <div className="ad-policy-title"><Fingerprint size={15} /> Clinical Roles (Clinician, Attestor)</div>
                <div className="ad-muted">TOTP authenticator mandatory. Step-up confirmation required on chart finalization.</div>
              </div>
            </div>
          </section>
          <section className="ad-card glass-panel">
            <div className="ad-head">
              <h3 className="ad-title">Active Demonstration Sessions</h3>
              <span className="ad-muted">Illustrative fixture only · not a live session</span>
            </div>
            <div className="ad-table-wrap">
              <table className="ad-table">
                <thead>
                  <tr><th>User Subject</th><th>Role</th><th>Client IP &amp; User Agent</th><th>Authenticated At</th><th>Session Status</th></tr>
                </thead>
                <tbody>
                  <tr>
                    <td><span className="ad-strong"><UserCheck size={13} /> demo.clinician@demo.clinic</span></td>
                    <td><span className="ad-mono">clinician</span></td>
                    <td><span className="ad-muted">127.0.0.1 · Chrome / Next.js Client</span></td>
                    <td><span className="ad-small">2026-11-30 05:08</span></td>
                    <td><StatusPill tone="neutral">Example state · not live</StatusPill></td>
                  </tr>
                </tbody>
              </table>
            </div>
          </section>
        </div>
      ) : null}

      {activeTab === "breakglass" ? (
        <section className="ad-card glass-panel">
          <div className="ad-head">
            <div>
              <h2 className="ad-title">Emergency Break-Glass Governance Architecture</h2>
              <p className="ad-sub">Non-operational reference architecture specification for emergency clinical overrides.</p>
            </div>
            <StatusPill tone="neutral">Non-operational reference</StatusPill>
          </div>
          <div className="ad-bg">
            <div className="ad-bg-lock" aria-hidden="true"><LockKeyhole size={22} /></div>
            <div className="ad-bg-cards">
              <div className="ad-bg-info">
                <div className="ad-policy-title"><Info size={15} /> Architecture &amp; Safety Boundaries (Specification Only):</div>
                <p className="ad-muted">Break-glass access elevation is non-operational in this frontend milestone and is not supported by the underlying backend. No temporary access elevation, automated credential expiry, notification dispatch, or retrospective review is executed.</p>
              </div>
              <div className="ad-bg-warn">
                <div className="ad-policy-title"><AlertTriangle size={15} /> Non-Collection of Patient Emergency Data:</div>
                <p>In compliance with data protection policies, this interface does not collect emergency clinical details, patient identifiers, or justification text. Interactive override simulation is disabled.</p>
              </div>
              <div className="ad-bg-clock"><Clock size={12} /> Override simulation is disabled in this demonstrator.</div>
            </div>
          </div>
        </section>
      ) : null}
    </div>
  );
}
