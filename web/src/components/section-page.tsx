import Link from "next/link";
import {
  Activity, ArrowRight, CalendarClock, CheckCircle2, CircleAlert, Database,
  FileCheck2, KeyRound, LockKeyhole, Network, ShieldAlert, ShieldCheck,
  Workflow
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { demoAuditRows } from "@/lib/demo-data";

type SectionKey = "rule-packs" | "integrations" | "evaluation" | "audit-security" | "administration";

const sectionContent: Record<SectionKey, {
  eyebrow: string; title: string; description: string;
  items: Array<{ title: string; description: string; state: string; tone: "neutral" | "warning" | "info" | "success" }>;
}> = {
  "rule-packs": {
    eyebrow: "M6 · deterministic rules", title: "Rule Packs",
    description: "Versioned rule-pack status and approval workflow. No clinician-approved hypertension rule pack or clinical thresholds are supplied in this demo.",
    items: [
      { title: "Rule-pack schema", description: "Versioned metadata, inputs, applicability and exclusion contracts.", state: "Engineering built", tone: "success" },
      { title: "Independent reviewer flow", description: "Draft, submit, approve/reject, activate and retire lifecycle.", state: "External approval required", tone: "warning" },
      { title: "Clinical rule content", description: "No clinician-signed adult hypertension follow-up specification is loaded.", state: "Not supplied", tone: "warning" },
      { title: "Clinical acceptance", description: "Independent case-level expected outputs are still required.", state: "Blocked", tone: "warning" }
    ]
  },
  integrations: {
    eyebrow: "M11 · interoperability", title: "Integrations",
    description: "A visible inventory of planned connections. No live EHR, FHIR server, identity provider or external data connection is configured here.",
    items: [
      { title: "FHIR R4 adapter", description: "Planned read-only interoperability boundary and mapping validation.", state: "Planned · M11", tone: "neutral" },
      { title: "Identity provider", description: "OIDC login is backend-controlled; frontend demo uses a fixture identity.", state: "Not connected", tone: "warning" },
      { title: "Clinical system", description: "No hospital or clinic HMIS/EHR is connected.", state: "Not connected", tone: "warning" },
      { title: "Evidence source feeds", description: "External publisher feeds and source licensing are not set up.", state: "Not connected", tone: "warning" }
    ]
  },
  evaluation: {
    eyebrow: "M10 · quality and safety", title: "Evaluation",
    description: "Evaluation surfaces are shown as scaffolding. No model performance or clinical safety score is calculated from these static fixtures.",
    items: [
      { title: "Synthetic benchmark", description: "Expected outputs, evidence support and abstention cases.", state: "Planned · M10", tone: "neutral" },
      { title: "Prompt-injection corpus", description: "Seven synthetic attack categories are in the M8 repository.", state: "Fixtures committed", tone: "info" },
      { title: "Model runtime benchmark", description: "Local model latency and resource use require a workstation run.", state: "Not measured", tone: "warning" },
      { title: "Clinical validation", description: "Independent clinician-adjudicated test set is not supplied.", state: "External gate", tone: "warning" }
    ]
  },
  "audit-security": {
    eyebrow: "Governance · access and provenance", title: "Audit & Security",
    description: "An audit view scaffold. The data below is a short synthetic UI fixture, not a live audit trail and not proof of runtime integrity.",
    items: [
      { title: "Tenant isolation", description: "Backend PostgreSQL RLS and tenant-scoped API tests.", state: "Backend tested", tone: "success" },
      { title: "Append-only audit ledger", description: "Hash-linked backend events and verifier.", state: "Backend tested", tone: "success" },
      { title: "Live audit connection", description: "No authenticated audit API call is made from this demo UI.", state: "Not connected", tone: "warning" },
      { title: "Access review", description: "Role, MFA and permission changes require backend authorization.", state: "Not connected", tone: "warning" }
    ]
  },
  administration: {
    eyebrow: "Governance · tenant operations", title: "Administration",
    description: "Demo configuration and access placeholders. Identity, tenant membership, MFA and privileged roles are enforced by the API, not by UI controls.",
    items: [
      { title: "Tenant settings", description: "Demo Clinic · synthetic jurisdiction ZZ.", state: "Fixture", tone: "info" },
      { title: "User and role management", description: "No invitation, role assignment or permission mutation is connected.", state: "Disabled", tone: "warning" },
      { title: "MFA policy", description: "Privileged API access requires backend policy and verified claims.", state: "Backend enforced", tone: "success" },
      { title: "Session management", description: "No local token storage or browser-side secret persistence.", state: "Safe demo mode", tone: "info" }
    ]
  }
};

const iconFor = [Workflow, Network, Activity, ShieldCheck, KeyRound];

export function SectionPage({ section }: { section: SectionKey }) {
  const content = sectionContent[section];
  return (
    <>
      <PageHeading eyebrow={content.eyebrow} title={content.title} description={content.description} action={<StatusPill tone="warning">No live service</StatusPill>} />
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {content.items.map((item, index) => {
          const Icon = iconFor[index] ?? CircleAlert;
          return <section className="panel p-5" key={item.title}>
            <div className="flex items-start justify-between gap-3">
              <div className="grid h-10 w-10 place-items-center rounded-xl bg-[#eff4ff] text-accent"><Icon size={18} /></div>
              <StatusPill tone={item.tone}>{item.state}</StatusPill>
            </div>
            <h2 className="mt-4 text-sm font-extrabold text-ink">{item.title}</h2>
            <p className="mt-1 text-[11px] leading-relaxed text-muted">{item.description}</p>
          </section>;
        })}
      </div>
      {section === "audit-security" ? (
        <section className="panel mt-5">
          <div className="panel-header"><div><h2 className="panel-title">Sample audit events</h2><p className="panel-subtitle">Static records for layout demonstration</p></div><LockKeyhole size={16} className="text-muted" /></div>
          <div className="table-wrap">
            <table className="data-table">
              <thead><tr><th>Time</th><th>Actor</th><th>Action</th><th>Resource</th><th>Result</th></tr></thead>
              <tbody>{demoAuditRows.map((row) => <tr key={row.time}><td className="font-mono text-[10px]">{row.time}</td><td>{row.actor}</td><td>{row.action}</td><td className="font-mono text-[10px]">{row.resource}</td><td><StatusPill tone="info">{row.result}</StatusPill></td></tr>)}</tbody>
            </table>
          </div>
          <div className="px-5 py-4 text-[10px] text-muted">No cryptographic verification is performed by this screen.</div>
        </section>
      ) : null}
      {section === "administration" ? (
        <section className="panel mt-5 p-5">
          <div className="flex items-start gap-3"><ShieldAlert size={18} className="mt-0.5 text-caution" /><div><h2 className="text-xs font-extrabold text-ink">Security boundary</h2><p className="mt-1 text-[11px] leading-relaxed text-muted">This UI does not grant roles, alter MFA, or create tenant memberships. All access decisions remain on the authenticated backend.</p></div></div>
        </section>
      ) : null}
    </>
  );
}
