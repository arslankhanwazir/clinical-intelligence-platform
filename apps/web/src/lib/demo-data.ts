export type DemoCaseStatus =
  | "Awaiting local model"
  | "Evidence not found"
  | "Data conflict";

export const demoCases: Array<{
  id: string;
  title: string;
  status: DemoCaseStatus;
  updated: string;
  nextStep: string;
  route: string;
}> = [
  {
    id: "M8-SYN-001",
    title: "Synthetic follow-up scenario",
    status: "Awaiting local model",
    updated: "30 Nov 2026 · 09:38",
    nextStep: "Local Ollama smoke test and authenticated preview",
    route: "/encounter",
  },
  {
    id: "M7-SYN-002",
    title: "Synthetic evidence coverage",
    status: "Evidence not found",
    updated: "30 Nov 2026 · 09:22",
    nextStep: "Keep the result as not_found; do not invent a citation",
    route: "/evidence",
  },
  {
    id: "M6-SYN-003",
    title: "Synthetic data quality example",
    status: "Data conflict",
    updated: "30 Nov 2026 · 09:10",
    nextStep: "Resolve the input conflict before rule evaluation",
    route: "/timeline",
  },
];

export const timelineEvents = [
  {
    time: "09:38",
    title: "M8 preview waiting",
    detail: "Local model connection has not been verified on this workstation.",
    type: "pending" as const,
  },
  {
    time: "09:36",
    title: "Evidence lookup completed",
    detail: "Project-authored synthetic source; exact page and chunk hashes retained.",
    type: "evidence" as const,
  },
  {
    time: "09:34",
    title: "M6 deterministic gates evaluated",
    detail: "Applicability metadata only. No clinical threshold or recommendation executed.",
    type: "rule" as const,
  },
  {
    time: "09:30",
    title: "Synthetic context created",
    detail: "Fixed demonstration case M8-SYN-001; no real patient information.",
    type: "context" as const,
  },
];

export const evidenceRows = [
  {
    sourceId: "demo.synthetic-evidence-fixture",
    title: "Synthetic evidence provenance fixture",
    publisher: "NORTHSTAR project-authored fixture",
    version: "0.1.0-demo",
    jurisdiction: "ZZ",
    language: "en",
    page: 1,
    section: "Source lineage",
    locator: "p1#source-lineage",
    status: "Approved demo fixture",
    quote:
      "Every indexed section retains its original document checksum, source identifier, source version, page number, section locator and chunk checksum.",
  },
  {
    sourceId: "demo.synthetic-evidence-fixture",
    title: "Synthetic evidence provenance fixture",
    publisher: "NORTHSTAR project-authored fixture",
    version: "0.1.0-demo",
    jurisdiction: "ZZ",
    language: "en",
    page: 2,
    section: "Review and freshness",
    locator: "p2#review-freshness",
    status: "Approved demo fixture",
    quote:
      "A source whose review date has passed is withheld from retrieval until its metadata is reviewed and a new approved version is recorded.",
  },
];

export const ruleRows = [
  {
    id: "synthetic.category-route",
    label: "Category applicability",
    state: "Applicable",
    detail: "Neutral metadata predicate only.",
  },
  {
    id: "synthetic.unit-route",
    label: "Unit compatibility",
    state: "Applicable",
    detail: "Exact unit match; no conversion or clinical threshold.",
  },
];

export const securityRoles = [
  {
    role: "Tenant administrator",
    access: "Tenant configuration and membership controls",
    scope: "Tenant",
  },
  {
    role: "Clinician",
    access: "Read context, review evidence and inspect drafts",
    scope: "Assigned care context",
  },
  {
    role: "Clinical safety reviewer",
    access: "Independent clinical review workflow",
    scope: "Tenant",
  },
  {
    role: "Source rights reviewer",
    access: "Record source rights evidence and clearance decision",
    scope: "Tenant",
  },
];

export const auditEvents = [
  {
    time: "09:38:00",
    action: "synthesis.preview.pending",
    actor: "synthetic-demo-user",
    outcome: "not_run",
  },
  {
    time: "09:36:00",
    action: "evidence.search",
    actor: "synthetic-demo-user",
    outcome: "available",
  },
  {
    time: "09:34:00",
    action: "clinical_rules.evaluate",
    actor: "synthetic-demo-user",
    outcome: "completed",
  },
  {
    time: "09:30:00",
    action: "synthetic_context.created",
    actor: "synthetic-demo-user",
    outcome: "completed",
  },
];
