import { demoPatients } from "@/lib/demo-data";

export interface AuthContext {
  accessToken: string;
  tenantId: string;
}

export interface ApiErrorPayload {
  detail?: string;
  code?: string;
}

export class ApiClientError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly code?: string
  ) {
    super(message);
    this.name = "ApiClientError";
  }
}

export type DataSourceKind = "live" | "synthetic";

export interface SourcedResult<T> {
  data: T;
  source: DataSourceKind;
}

function isAllowedRuntimeApiUrl(candidate: string): boolean {
  try {
    const url = new URL(candidate);
    if (!["http:", "https:"].includes(url.protocol) || url.username || url.password) {
      return false;
    }
    if (typeof window !== "undefined" && url.origin === window.location.origin) {
      return true;
    }
    return ["localhost", "127.0.0.1", "[::1]"].includes(url.hostname.toLowerCase());
  } catch {
    return false;
  }
}

function resolveConfiguredApiUrl(): string | undefined {
  const envConfigured = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
  if (envConfigured) {
    return envConfigured;
  }
  if (typeof window !== "undefined") {
    const runtimeConfigured = (window as Window & { __NORTHSTAR_API_BASE_URL__?: unknown }).__NORTHSTAR_API_BASE_URL__;
    if (typeof runtimeConfigured === "string") {
      const trimmed = runtimeConfigured.trim();
      if (trimmed && isAllowedRuntimeApiUrl(trimmed)) {
        return trimmed;
      }
    }
  }
  return undefined;
}

export function apiBaseUrl(): string {
  const configured = resolveConfiguredApiUrl();
  if (!configured) throw new ApiClientError("API base URL is not configured", 0, "api_not_configured");
  const url = new URL(configured);
  if (!["http:", "https:"].includes(url.protocol) || url.username || url.password) {
    throw new ApiClientError("API base URL is invalid", 0, "invalid_api_url");
  }
  return url.toString().replace(/\/$/, "");
}

export function isApiConfigured(): boolean {
  const configured = resolveConfiguredApiUrl();
  if (!configured) return false;
  try {
    const url = new URL(configured);
    return ["http:", "https:"].includes(url.protocol) && !url.username && !url.password;
  } catch {
    return false;
  }
}

export async function apiRequest<T>(
  path: string,
  auth: AuthContext,
  init: RequestInit = {}
): Promise<T> {
  if (!auth.accessToken || !auth.tenantId) {
    throw new ApiClientError("An authenticated tenant session is required", 401, "auth_required");
  }
  const base = apiBaseUrl();
  const target = new URL(path, base);
  if (target.origin !== new URL(base).origin || (!target.pathname.startsWith("/api/v1/") && !target.pathname.startsWith("/health/"))) {
    throw new ApiClientError("Request path is outside the API boundary", 400, "invalid_api_path");
  }
  const headers = new Headers(init.headers);
  headers.set("Authorization", "Bearer " + auth.accessToken);
  headers.set("X-Tenant-ID", auth.tenantId);
  headers.set("Accept", "application/json");
  if (init.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  const response = await fetch(target, { ...init, headers, cache: "no-store", redirect: "error" });
  const payload = await response.json().catch(() => ({} as ApiErrorPayload));
  if (!response.ok) {
    const error = payload as ApiErrorPayload;
    throw new ApiClientError(
      error.detail ?? "The API request was not successful",
      response.status,
      error.code
    );
  }
  return payload as T;
}

// ---------------------------------------------------------------------------
// Canonical M8 Schemas (docs/project/m9-api-compatibility-note.md)
// ---------------------------------------------------------------------------

export interface AiDraftRequest {
  case_id: "SYNTH-CASE-001";
}

export interface VerifiedFact {
  fact_id: string;
  label: string;
  value: string;
  unit: string | null;
  observed_on: string | null;
  source_reference: string;
  quality_state: "valid" | "flagged" | "conflicted" | "stale";
}

export interface EvidenceCitation {
  source_id: string;
  title: string;
  version: string;
  jurisdiction: string;
  document_sha256: string;
  page_number: number;
  section_title: string;
  section_locator: string;
  chunk_index: number;
  chunk_sha256: string;
  snippet: string;
  matched_terms: string[];
  publisher?: string | null;
  licence?: string | null;
  effective_from?: string | null;
  effective_to?: string | null;
  review_due_date?: string | null;
}

export interface VerifiedEvidenceSupport {
  citation_id: string;
  exact_quote: string;
  citation: EvidenceCitation;
}

export interface VerifiedClaim {
  text: string;
  fact_support: VerifiedFact[];
  evidence_support: VerifiedEvidenceSupport[];
}

export interface SyntheticMissingField {
  field_id: string;
  label: string;
  reason_code: "not_recorded" | "stale" | "conflict" | "quality_flag" | "not_provided";
}

export interface DraftQuestion {
  question: string;
  fact_ids: string[];
  missing_field_ids: string[];
}

export interface RetrievedEvidence {
  citation_id: string;
  citation: EvidenceCitation;
}

export interface DraftVerification {
  status: "passed" | "rejected" | "not_run";
  checks: string[];
  reason_codes: string[];
}

export interface SyntheticDraftResponse {
  decision_run_id?: string | null;
  status: "draft" | "abstained";
  case_id: string;
  jurisdiction: "ZZ";
  summary?: string | null;
  claims: VerifiedClaim[];
  missing_fields: SyntheticMissingField[];
  clinician_questions: DraftQuestion[];
  evidence: RetrievedEvidence[];
  rule_results_status: "not_provided";
  verification: DraftVerification;
  provider: "ollama";
  model: string | null;
  prompt_version: string;
  reason_codes: string[];
  disclaimer: string;
  is_synthetic_fixture?: boolean;
}

export type AiDraftResponse = SyntheticDraftResponse;

export interface AiGatewayStatus {
  enabled: boolean;
  available: boolean;
  provider: "ollama";
  model_configured: boolean;
  configured_model?: string;
  reason_code: string | null;
  is_synthetic_fixture?: boolean;
}

// ---------------------------------------------------------------------------
// M7 Evidence Registry & Search Schemas
// ---------------------------------------------------------------------------

export type EvidenceReviewState = "draft" | "in_review" | "approved" | "expired" | "withdrawn" | "superseded";
export type EvidenceRightsState = "unreviewed" | "permission_required" | "not_permitted" | "cleared";

export interface EvidenceSourceItem {
  id: string;
  source_id: string;
  version: string;
  publisher: string;
  title: string;
  jurisdiction: string;
  language: string;
  publication_date: string;
  effective_from: string | null;
  effective_to: string | null;
  review_due_date: string;
  licence: string;
  rights_state: EvidenceRightsState;
  review_state: EvidenceReviewState;
  workflow_state: string;
  workflow_rights_state: string;
  freshness_state: "current" | "expired" | "not_yet_effective" | "review_overdue";
  document_sha256: string | null;
  manifest_sha256: string;
  is_synthetic_fixture?: boolean;
}

export interface EvidenceSearchResult {
  status: "available" | "not_found";
  reason_codes: string[];
  jurisdiction: string;
  as_of: string;
  citations: EvidenceCitation[];
}

// ---------------------------------------------------------------------------
// M6 Clinical Rules Schemas
// ---------------------------------------------------------------------------

export interface RulePackItem {
  id: string;
  rule_pack_id: string;
  version: string;
  title: string;
  jurisdiction: string;
  workflow_state: "draft" | "submitted" | "approved" | "activated" | "rolled_back" | "retired";
  created_at: string;
  guideline_source_id?: string;
  is_synthetic_fixture?: boolean;
}

// ---------------------------------------------------------------------------
// Audit & Security Schemas
// ---------------------------------------------------------------------------

export interface AuditEventItem {
  id: number | string;
  occurred_at: string;
  actor_sub: string;
  action: string;
  resource_type: string;
  resource_id: string | null;
  outcome: string;
  correlation_id: string;
  previous_hash: string;
  event_hash: string;
  is_synthetic_fixture?: boolean;
}

// ---------------------------------------------------------------------------
// Health Schemas
// ---------------------------------------------------------------------------

export interface HealthCheckResult {
  live: boolean;
  ready: boolean;
  database: string;
  checked_at: string;
  is_live_service: boolean;
  status?: "not configured" | "operational" | "offline";
}

// ---------------------------------------------------------------------------
// Fallback Synthetic Fixture Generators (Deterministic & Schema-Compliant)
// ---------------------------------------------------------------------------

export function getCanonicalM8SyntheticDraft(): SyntheticDraftResponse {
  const citation1: EvidenceCitation = {
    source_id: "SYNTH-SRC-014",
    title: "Demonstration Follow-up Reference (Synthetic Fixture)",
    version: "1.0",
    jurisdiction: "ZZ",
    document_sha256: "a4c28f993d08e1c678a946b281f9a0367b14c3e8027d14e304918e69882292d1",
    page_number: 2,
    section_title: "Technical Citation Locator",
    section_locator: "Section 2.1 · Demonstration Locator Parameters",
    chunk_index: 1,
    chunk_sha256: "b1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2",
    snippet: "Demonstration reference snippet: synthetic guideline parameter definitions for provenance indexing test under jurisdiction ZZ.",
    matched_terms: ["synthetic parameter", "blood pressure"],
    publisher: "NORTHSTAR Synthetic Demonstration Repository",
    licence: "Evaluation & Testing Only · Not a Clinical Guideline",
    effective_from: "2026-01-01",
    review_due_date: "2027-01-31"
  };

  const citation2: EvidenceCitation = {
    source_id: "SYNTH-SRC-014",
    title: "Demonstration Follow-up Reference (Synthetic Fixture)",
    version: "1.0",
    jurisdiction: "ZZ",
    document_sha256: "a4c28f993d08e1c678a946b281f9a0367b14c3e8027d14e304918e69882292d1",
    page_number: 3,
    section_title: "Demonstration Therapy Review",
    section_locator: "Section 3.2 · Review Gating Placeholder",
    chunk_index: 2,
    chunk_sha256: "c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4",
    snippet: "Demonstration reference snippet: structural protocol text illustrating verbatim quote extraction and chunk SHA-256 verification.",
    matched_terms: ["demonstration", "adherence", "verification"],
    publisher: "NORTHSTAR Synthetic Demonstration Repository",
    licence: "Evaluation & Testing Only · Not a Clinical Guideline",
    effective_from: "2026-01-01",
    review_due_date: "2027-01-31"
  };

  return {
    status: "draft",
    case_id: "SYNTH-CASE-001",
    jurisdiction: "ZZ",
    summary: "Simulated demonstration draft for synthetic test case SYNTH-CASE-001. Patient presents with observed blood pressure 152/94 mmHg (28 Nov 2026) and current active amlodipine 5 mg record. Baseline renal profile is not recorded. (Simulated demonstration response).",
    claims: [
      {
        text: "Demonstration claim: Recorded blood pressure of 152/94 mmHg matches demonstration test parameters for citation locator verification.",
        fact_support: [
          {
            fact_id: "bp_reading",
            label: "Blood pressure",
            value: "152/94",
            unit: "mmHg",
            observed_on: "2026-11-28",
            source_reference: "SYNTH-SRC-OBS-01",
            quality_state: "valid"
          }
        ],
        evidence_support: [
          {
            citation_id: "ev_7a4f91b000000000000000000000000000000000000000000000000000000001",
            exact_quote: "Demonstration reference snippet: synthetic guideline parameter definitions for provenance indexing test under jurisdiction ZZ.",
            citation: citation1
          }
        ]
      },
      {
        text: "Demonstration claim: Current medication record for amlodipine 5 mg matches demonstration test parameters for clinician review verification.",
        fact_support: [
          {
            fact_id: "active_med_amlodipine",
            label: "Active medication",
            value: "Amlodipine 5 mg",
            unit: null,
            observed_on: "2026-08-06",
            source_reference: "SYNTH-SRC-MED-019",
            quality_state: "valid"
          }
        ],
        evidence_support: [
          {
            citation_id: "ev_9c3e41a000000000000000000000000000000000000000000000000000000002",
            exact_quote: "Demonstration reference snippet: structural protocol text illustrating verbatim quote extraction and chunk SHA-256 verification.",
            citation: citation2
          }
        ]
      }
    ],
    missing_fields: [
      {
        field_id: "serum_creatinine",
        label: "Baseline Serum Creatinine / eGFR",
        reason_code: "not_recorded"
      },
      {
        field_id: "urine_acr",
        label: "Urine Albumin-to-Creatinine Ratio (uACR)",
        reason_code: "not_recorded"
      }
    ],
    clinician_questions: [
      {
        question: "Has the patient experienced peripheral edema or other side effects while taking amlodipine 5 mg?",
        fact_ids: ["active_med_amlodipine"],
        missing_field_ids: []
      },
      {
        question: "Should renal function testing (serum creatinine / eGFR) be ordered prior to determining follow-up management?",
        fact_ids: [],
        missing_field_ids: ["serum_creatinine"]
      }
    ],
    evidence: [
      { citation_id: "ev_7a4f91b000000000000000000000000000000000000000000000000000000001", citation: citation1 },
      { citation_id: "ev_9c3e41a000000000000000000000000000000000000000000000000000000002", citation: citation2 }
    ],
    rule_results_status: "not_provided",
    verification: {
      status: "passed",
      checks: [
        "schema_conformance (simulated)",
        "fact_grounding (simulated)",
        "citation_resolution (simulated)"
      ],
      reason_codes: ["simulated_demonstration_fixture", "live_verifier_not_executed"]
    },
    provider: "ollama",
    model: "llama3.2:3b",
    prompt_version: "m8-synthesis-v1.0",
    reason_codes: ["draft_generated", "citations_grounded"],
    disclaimer: "Simulated demonstration response only. Not a diagnosis, treatment recommendation, clinical instruction or approved patient-care output. Generated from synthetic engineering fixture SYNTH-CASE-001.",
    is_synthetic_fixture: true
  };
}

export function getSyntheticAiStatus(): AiGatewayStatus {
  return {
    enabled: true,
    available: false,
    provider: "ollama",
    model_configured: true,
    configured_model: "llama3.2:3b",
    reason_code: "local_model_unavailable_demo_fixture",
    is_synthetic_fixture: true
  };
}

export function getSyntheticEvidenceSourcesList(): EvidenceSourceItem[] {
  return [
    {
      id: "src_ver_014_v10",
      source_id: "SYNTH-SRC-014",
      version: "1.0",
      publisher: "NORTHSTAR Synthetic Demonstration Repository",
      title: "Demonstration Guidance Document (Synthetic Fixture v1.0)",
      jurisdiction: "ZZ",
      language: "en",
      publication_date: "2026-01-01",
      effective_from: "2026-01-15",
      effective_to: "2027-01-15",
      review_due_date: "2027-01-31",
      licence: "Evaluation & Testing Only · No Clinical Approval · Demonstration Source",
      rights_state: "unreviewed",
      review_state: "draft",
      workflow_state: "demonstration_draft",
      workflow_rights_state: "unreviewed",
      freshness_state: "current",
      document_sha256: "a4c28f993d08e1c678a946b281f9a0367b14c3e8027d14e304918e69882292d1",
      manifest_sha256: "98e4f1a20b7c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e",
      is_synthetic_fixture: true
    },
    {
      id: "src_ver_014_v11",
      source_id: "SYNTH-SRC-014",
      version: "1.1",
      publisher: "NORTHSTAR Synthetic Demonstration Repository",
      title: "Demonstration Guidance Document (Synthetic Fixture Revision v1.1)",
      jurisdiction: "ZZ",
      language: "en",
      publication_date: "2026-11-15",
      effective_from: null,
      effective_to: null,
      review_due_date: "2027-03-31",
      licence: "Evaluation & Testing Only · No Clinical Approval · Demonstration Source",
      rights_state: "unreviewed",
      review_state: "draft",
      workflow_state: "demonstration_draft",
      workflow_rights_state: "unreviewed",
      freshness_state: "not_yet_effective",
      document_sha256: "f2c18d443e09a1b567c834d190e8a7156c23d4e7019f23e405829d78991182c0",
      manifest_sha256: "87d3e2a10c6b4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f",
      is_synthetic_fixture: true
    },
    {
      id: "src_ver_018_v11",
      source_id: "SYNTH-SRC-018",
      version: "1.1",
      publisher: "NORTHSTAR Synthetic Demonstration Repository",
      title: "Demonstration Data Quality & Documentation Schema",
      jurisdiction: "ZZ",
      language: "en",
      publication_date: "2026-02-14",
      effective_from: "2026-02-15",
      effective_to: "2027-02-14",
      review_due_date: "2027-02-14",
      licence: "Evaluation & Testing Only · No Clinical Approval · Demonstration Source",
      rights_state: "unreviewed",
      review_state: "draft",
      workflow_state: "demonstration_draft",
      workflow_rights_state: "unreviewed",
      freshness_state: "current",
      document_sha256: "1f7b82c34d09a1e567b845c290e1a6245d12e3f6018d12e304819d6788114c80",
      manifest_sha256: "76c2d1a09b5a3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f",
      is_synthetic_fixture: true
    },
    {
      id: "src_ver_009_v09",
      source_id: "SYNTH-SRC-009",
      version: "0.9",
      publisher: "Historical Synthetic Working Group",
      title: "Archived Demonstration Guidance Document (Superseded)",
      jurisdiction: "ZZ",
      language: "en",
      publication_date: "2025-06-01",
      effective_from: "2025-06-15",
      effective_to: "2026-01-14",
      review_due_date: "2026-06-01",
      licence: "Expired Demo Material · No Clinical Approval",
      rights_state: "not_permitted",
      review_state: "expired",
      workflow_state: "withdrawn",
      workflow_rights_state: "not_permitted",
      freshness_state: "expired",
      document_sha256: "3d5f7a9c1b2e4d6f8a0c2e4b6d8f0a2c4e6b8d0f2a4c6e8b0d2f4a6c8e0b2d4f",
      manifest_sha256: "65b1c0d98a4e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a",
      is_synthetic_fixture: true
    }
  ];
}

export function getSyntheticRulePacksList(): RulePackItem[] {
  return [
    {
      id: "rp_htn_001_v10",
      rule_pack_id: "RP-HTN-001",
      version: "1.0",
      title: "Adult Primary-Care Hypertension Follow-up Candidate Rules",
      jurisdiction: "ZZ",
      workflow_state: "submitted",
      created_at: "2026-11-20T10:00:00Z",
      guideline_source_id: "SYNTH-SRC-014",
      is_synthetic_fixture: true
    },
    {
      id: "rp_htn_001_v09",
      rule_pack_id: "RP-HTN-001",
      version: "0.9",
      title: "Adult Primary-Care Hypertension Pilot Specification",
      jurisdiction: "ZZ",
      workflow_state: "retired",
      created_at: "2026-08-15T09:30:00Z",
      guideline_source_id: "SYNTH-SRC-009",
      is_synthetic_fixture: true
    }
  ];
}

export function getSyntheticAuditEventsList(): AuditEventItem[] {
  return [
    {
      id: 104,
      occurred_at: "2026-11-30T09:42:18Z",
      actor_sub: "demo.clinician@demo.clinic",
      action: "encounter.workspace.opened",
      resource_type: "EncounterWorkspace",
      resource_id: "SYNTH-E-104",
      outcome: "success",
      correlation_id: "req_synth_104_001",
      previous_hash: "4a5b6c7d8e9f0a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b",
      event_hash: "8f7e2a4b1c3d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f",
      is_synthetic_fixture: true
    },
    {
      id: 103,
      occurred_at: "2026-11-30T09:41:52Z",
      actor_sub: "system.verifier@northstar.internal",
      action: "ai.draft.verified",
      resource_type: "SyntheticDraft",
      resource_id: "SYNTH-CASE-001",
      outcome: "passed",
      correlation_id: "req_synth_104_001",
      previous_hash: "3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4e5f6a7b8c9d0e1f2a3b4c",
      event_hash: "4a5b6c7d8e9f0a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b",
      is_synthetic_fixture: true
    },
    {
      id: 102,
      occurred_at: "2026-11-30T09:40:10Z",
      actor_sub: "demo.clinician@demo.clinic",
      action: "patient.timeline.viewed",
      resource_type: "PatientContext",
      resource_id: "SYNTH-P-1042",
      outcome: "success",
      correlation_id: "req_synth_102_009",
      previous_hash: "2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4e5f6a7b8c9d0e1f2a3b",
      event_hash: "3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4e5f6a7b8c9d0e1f2a3b4c",
      is_synthetic_fixture: true
    },
    {
      id: 101,
      occurred_at: "2026-11-30T09:35:04Z",
      actor_sub: "auth.keycloak@auth.internal",
      action: "user.session.authenticated",
      resource_type: "UserSession",
      resource_id: "sess_demo_cli_01",
      outcome: "success",
      correlation_id: "auth_trace_8819",
      previous_hash: "0000000000000000000000000000000000000000000000000000000000000000",
      event_hash: "2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4e5f6a7b8c9d0e1f2a3b",
      is_synthetic_fixture: true
    }
  ];
}

// ---------------------------------------------------------------------------
// Client Methods with Live-or-Synthetic Fallback
// ---------------------------------------------------------------------------

export async function getAiGatewayStatus(auth?: AuthContext): Promise<SourcedResult<AiGatewayStatus>> {
  if (!isApiConfigured() || !auth) {
    return { data: getSyntheticAiStatus(), source: "synthetic" };
  }
  const data = await apiRequest<AiGatewayStatus>("/api/v1/ai/status", auth);
  return { data, source: "live" };
}

export async function createAiDraft(
  auth?: AuthContext,
  request: AiDraftRequest = { case_id: "SYNTH-CASE-001" }
): Promise<SyntheticDraftResponse> {
  if (!isApiConfigured() || !auth) {
    return getCanonicalM8SyntheticDraft();
  }
  return apiRequest<SyntheticDraftResponse>("/api/v1/ai/drafts", auth, {
    method: "POST",
    body: JSON.stringify(request)
  });
}

export interface DraftReviewBody {
  decision: "accepted" | "rejected" | "edited";
  rationale: string;
  edited_text_sha256?: string | null;
}

export interface DraftReviewRecord {
  id: string;
  run_id: string;
  decision: "accepted" | "rejected" | "edited";
  rationale: string;
  reviewed_draft_sha256: string;
  edited_text_sha256: string | null;
  reviewer_sub: string;
  created_at: string;
}

export interface DraftFinalisationRecord {
  id: string;
  run_id: string;
  review_id: string;
  finalised_draft_sha256: string;
  finaliser_sub: string;
  created_at: string;
}

/** Finalises a draft that a clinician accepted or edited. Refused (409) without that review. No EHR write-back. */
export function submitDraftFinalisation(auth: AuthContext, runId: string): Promise<DraftFinalisationRecord> {
  return apiRequest<DraftFinalisationRecord>(`/api/v1/ai/drafts/${encodeURIComponent(runId)}/finalise`, auth, {
    method: "POST"
  });
}

/** Records a clinician's decision on a stored draft run. Requires a live API and a signed-in clinician. */
export function submitDraftReview(auth: AuthContext, runId: string, body: DraftReviewBody): Promise<DraftReviewRecord> {
  return apiRequest<DraftReviewRecord>(`/api/v1/ai/drafts/${encodeURIComponent(runId)}/reviews`, auth, {
    method: "POST",
    body: JSON.stringify(body)
  });
}

export async function fetchEvidenceSources(auth?: AuthContext): Promise<SourcedResult<EvidenceSourceItem[]>> {
  if (!isApiConfigured() || !auth) {
    return { data: getSyntheticEvidenceSourcesList(), source: "synthetic" };
  }
  const res = await apiRequest<{ items: EvidenceSourceItem[] }>("/api/v1/evidence/sources", auth);
  return { data: res.items ?? [], source: "live" };
}

export async function fetchRulePacks(auth?: AuthContext): Promise<SourcedResult<RulePackItem[]>> {
  if (!isApiConfigured() || !auth) {
    return { data: getSyntheticRulePacksList(), source: "synthetic" };
  }
  const res = await apiRequest<{ items: RulePackItem[] }>("/api/v1/clinical-rules/rule-packs", auth);
  return { data: res.items ?? [], source: "live" };
}

// ---------------------------------------------------------------------------
// M5 Patient Context & Longitudinal Timeline Schemas
// ---------------------------------------------------------------------------

export interface PatientContextProvenance {
  source_system: string | null;
  source_record_id: string | null;
  source_resource_type?: string | null;
  source_record_id_external: string | null;
  source_version_id: string | null;
  source_last_updated_at: string | null;
  source_recorded_at: string | null;
  effective_time: string | null;
  received_at: string | null;
  payload_sha256: string | null;
  transform_version: string | null;
  import_batch_id: string | null;
}

export interface PatientDataQualityFlag {
  code: string;
  field_path: string;
  reason: string;
  detected_at: string;
  policy_version: string;
}

export interface LivePatientContext {
  patient_id: string;
  source_system: string;
  synthetic: boolean;
  resource_data: Record<string, unknown>;
  provenance: PatientContextProvenance;
  data_quality: PatientDataQualityFlag[];
}

export interface PatientTimelineItem {
  resource_type: string;
  resource_id: string;
  effective_time: string | null;
  source_record_id: string;
  encounter_id?: string | null;
  relationship_scope?: "encounter" | "patient_level";
  provenance: (PatientContextProvenance & { resource_type?: string | null }) | null;
  resource_data: Record<string, unknown>;
}

export interface LivePatientTimeline {
  patient_id: string;
  items: PatientTimelineItem[];
}

export interface AccessibleSyntheticPatient {
  patient_id: string;
  source_system: string;
  source_patient_id: string;
  updated_at: string;
  synthetic: true;
}

export interface SyntheticDecisionContextPreview {
  patient_id: string;
  encounter_id: string | null;
  synthetic: true;
  snapshot_sha256: string;
  patient: LivePatientContext;
  timeline: PatientTimelineItem[];
  resource_counts: Record<string, number>;
  quality_flag_count: number;
  clinical_input_mapping: {
    status: "not_approved" | "approved";
    version: string | null;
    clinical_draft_generation_enabled: boolean;
    reason_code: string | null;
  };
  scope: "synthetic_nonclinical_context_preview";
}

export interface SyntheticContextReplaySnapshot {
  schema_version: string;
  scope: "synthetic_nonclinical_encounter_context_replay";
  synthetic_only: true;
  patient_id: string;
  encounter_id: string;
  patient: LivePatientContext;
  timeline: PatientTimelineItem[];
  resource_counts: Record<string, number>;
  quality_flag_count: number;
  clinical_input_mapping: {
    status: "not_approved";
    version: null;
    clinical_draft_generation_enabled: false;
    reason_code: "clinician_input_mapping_not_approved";
  };
  clinical_draft_generation_enabled: false;
  interpretation: "none_context_capture_only";
}

export interface SyntheticDecisionReplaySourceReference {
  resource_type: string | null;
  resource_id: string | null;
  relationship_scope: string | null;
  encounter_id: string | null;
  effective_time: string | null;
  source_record_id: string | null;
  source_system: string | null;
  source_record_id_external: string | null;
  source_version_id: string | null;
  source_payload_sha256: string | null;
  source_last_updated_at: string | null;
  source_recorded_at: string | null;
  received_at: string | null;
  transform_version: string | null;
  import_batch_id: string | null;
}

export interface SyntheticDecisionReplayEnvelope {
  schema_version: "northstar.synthetic-patient-decision-replay-envelope.v1";
  scope: "synthetic_nonclinical_decision_replay_envelope";
  synthetic_only: true;
  replay_id: string;
  patient_id: string;
  encounter_id: string;
  captured_at: string;
  context_snapshot_version: string;
  context_snapshot_sha256: string;
  context_integrity_status: "verified" | "failed";
  source_record_count: number;
  source_record_manifest: SyntheticDecisionReplaySourceReference[];
  data_quality_flag_count: number;
  data_quality_flags: PatientDataQualityFlag[];
  clinical_input_mapping: {
    status: "not_approved";
    version: null;
    clinical_draft_generation_enabled: false;
    reason_code: string;
  };
  clinical_draft_generation_enabled: false;
  decision_run_link: {
    status: "not_linked";
    decision_run_id: null;
    reason_code: "patient_specific_decision_execution_not_enabled";
  };
  interpretation: "none_context_provenance_only";
  envelope_sha256: string;
}

export interface SyntheticContextReplaySummary {
  replay_id: string;
  patient_id: string;
  encounter_id: string;
  created_at: string;
  snapshot_version: string;
  snapshot_sha256: string;
  resource_count: number;
  scope: "synthetic_nonclinical_encounter_context_replay";
  integrity_status: "verified" | "failed";
  clinical_draft_generation_enabled: false;
  decision_replay_envelope_version: SyntheticDecisionReplayEnvelope["schema_version"];
  decision_replay_envelope_sha256: string;
  source_record_count: number;
  data_quality_flag_count: number;
  decision_run_link_status: "not_linked";
}

export interface SyntheticContextReplay extends SyntheticContextReplaySummary {
  snapshot: SyntheticContextReplaySnapshot;
  decision_replay_envelope: SyntheticDecisionReplayEnvelope;
}

export interface SyntheticContextComparisonRecordDescriptor {
  resource_type: string;
  source_system: string;
  source_record_id_external: string;
  source_version_id: string | null;
  source_payload_sha256: string | null;
  record_sha256: string;
  effective_time: string | null;
  source_last_updated_at: string | null;
  received_at: string | null;
  transform_version: string | null;
  import_batch_id: string | null;
}

export interface SyntheticContextReplayComparisonChange {
  status: "added" | "changed" | "missing" | "ambiguous";
  identity: {
    resource_type: string;
    source_system: string;
    source_record_id_external: string;
  };
  baseline: SyntheticContextComparisonRecordDescriptor
    | SyntheticContextComparisonRecordDescriptor[]
    | null;
  current: SyntheticContextComparisonRecordDescriptor
    | SyntheticContextComparisonRecordDescriptor[]
    | null;
}

export interface SyntheticContextComparisonCounts {
  baseline_records: number;
  current_records: number;
  added: number;
  changed: number;
  missing: number;
  ambiguous: number;
  unchanged: number;
}

export interface SyntheticContextReplayComparisonSummary {
  comparison_id: string;
  comparison_sha256: string | null;
  audit_event_hash: string;
  audit_event_previous_hash: string;
  compared_at: string | null;
  counts: SyntheticContextComparisonCounts | null;
  integrity_status: "recorded" | "verified" | "failed";
}

export interface SyntheticContextReplayComparison {
  comparison_id: string;
  comparison_sha256: string;
  audit_event_hash: string;
  audit_event_previous_hash: string;
  integrity_status: "recorded" | "verified";
  comparison_version: "northstar.synthetic-context-replay-comparison.v1";
  scope: "synthetic_nonclinical_context_change_comparison";
  synthetic_only: true;
  patient_id: string;
  encounter_id: string;
  baseline: {
    replay_id: string;
    snapshot_sha256: string;
    captured_at: string;
  };
  current: { snapshot_sha256: string };
  compared_at: string;
  counts: {
    baseline_records: number;
    current_records: number;
    added: number;
    changed: number;
    missing: number;
    ambiguous: number;
    unchanged: number;
  };
  changes: SyntheticContextReplayComparisonChange[];
  clinical_input_mapping: {
    status: "not_approved";
    version: null;
    clinical_draft_generation_enabled: false;
    reason_code: "clinician_input_mapping_not_approved";
  };
  clinical_draft_generation_enabled: false;
  interpretation: "none_nonclinical_record_comparison_only";
}

export async function fetchAccessibleSyntheticPatients(
  auth: AuthContext
): Promise<AccessibleSyntheticPatient[]> {
  const response = await apiRequest<{ items: AccessibleSyntheticPatient[]; synthetic_only: boolean }>(
    "/api/v1/patient-context/patients",
    auth
  );
  if (response.synthetic_only !== true) {
    throw new ApiClientError("The patient directory response was not marked synthetic-only", 502);
  }
  return response.items ?? [];
}

export async function fetchSyntheticDecisionContext(
  auth: AuthContext,
  patientId: string
): Promise<SyntheticDecisionContextPreview> {
  return apiRequest<SyntheticDecisionContextPreview>(
    `/api/v1/patient-context/patients/${encodeURIComponent(patientId)}/decision-context`,
    auth
  );
}
export async function createSyntheticContextReplay(
  auth: AuthContext,
  patientId: string,
  encounterId: string
): Promise<SyntheticContextReplay> {
  const path = "/api/v1/patient-context/patients/" + encodeURIComponent(patientId) + "/decision-replays";
  return apiRequest<SyntheticContextReplay>(path, auth, {
    method: "POST",
    body: JSON.stringify({ encounter_id: encounterId })
  });
}

export async function fetchSyntheticContextReplays(
  auth: AuthContext,
  patientId: string
): Promise<SyntheticContextReplaySummary[]> {
  const path = "/api/v1/patient-context/patients/" + encodeURIComponent(patientId) + "/decision-replays";
  const response = await apiRequest<{
    items: SyntheticContextReplaySummary[];
    synthetic_only: boolean;
  }>(path, auth);
  if (response.synthetic_only !== true) {
    throw new ApiClientError("The replay list was not marked synthetic-only", 502);
  }
  return response.items ?? [];
}

export async function fetchSyntheticContextReplay(
  auth: AuthContext,
  patientId: string,
  replayId: string
): Promise<SyntheticContextReplay> {
  const path = "/api/v1/patient-context/patients/" + encodeURIComponent(patientId)
    + "/decision-replays/" + encodeURIComponent(replayId);
  const response = await apiRequest<SyntheticContextReplay>(path, auth);
  const envelope = response.decision_replay_envelope;
  if (
    response.clinical_draft_generation_enabled !== false
    || response.integrity_status !== "verified"
    || envelope?.schema_version !== "northstar.synthetic-patient-decision-replay-envelope.v1"
    || envelope.synthetic_only !== true
    || envelope.clinical_draft_generation_enabled !== false
    || envelope.context_integrity_status !== "verified"
    || envelope.context_snapshot_sha256 !== response.snapshot_sha256
    || envelope.replay_id !== response.replay_id
    || envelope.patient_id !== response.patient_id
    || envelope.encounter_id !== response.encounter_id
    || envelope.decision_run_link.status !== "not_linked"
    || envelope.decision_run_link.decision_run_id !== null
    || !/^[a-f0-9]{64}$/i.test(envelope.envelope_sha256)
  ) {
    throw new ApiClientError(
      "The patient-specific replay envelope failed integrity or crossed the non-clinical safety boundary",
      502
    );
  }
  return response;
}

function assertSyntheticContextComparisonSafety(
  response: SyntheticContextReplayComparison
): SyntheticContextReplayComparison {
  if (
    response.synthetic_only !== true
    || response.scope !== "synthetic_nonclinical_context_change_comparison"
    || response.clinical_draft_generation_enabled !== false
    || response.clinical_input_mapping.status !== "not_approved"
    || !["recorded", "verified"].includes(response.integrity_status)
    || !response.comparison_id
    || !/^[a-f0-9]{64}$/i.test(response.comparison_sha256)
    || !/^[a-f0-9]{64}$/i.test(response.audit_event_hash)
    || !/^[a-f0-9]{64}$/i.test(response.audit_event_previous_hash)
  ) {
    throw new ApiClientError(
      "The saved context comparison failed integrity or crossed the non-clinical safety boundary",
      502
    );
  }
  return response;
}

export async function createSyntheticContextReplayComparison(
  auth: AuthContext,
  patientId: string,
  replayId: string
): Promise<SyntheticContextReplayComparison> {
  const path = "/api/v1/patient-context/patients/" + encodeURIComponent(patientId)
    + "/decision-replays/" + encodeURIComponent(replayId) + "/compare-current";
  const response = await apiRequest<SyntheticContextReplayComparison>(path, auth, {
    method: "POST"
  });
  return assertSyntheticContextComparisonSafety(response);
}

export async function fetchSyntheticContextReplayComparisons(
  auth: AuthContext,
  patientId: string,
  replayId: string
): Promise<SyntheticContextReplayComparisonSummary[]> {
  const path = "/api/v1/patient-context/patients/" + encodeURIComponent(patientId)
    + "/decision-replays/" + encodeURIComponent(replayId) + "/comparisons";
  const response = await apiRequest<{
    items: SyntheticContextReplayComparisonSummary[];
    synthetic_only: boolean;
  }>(path, auth);
  if (response.synthetic_only !== true) {
    throw new ApiClientError("Saved comparison history was not marked synthetic-only", 502);
  }
  const items = response.items ?? [];
  for (const item of items) {
    if (
      !item.comparison_id
      || !/^[a-f0-9]{64}$/i.test(item.audit_event_hash)
      || !/^[a-f0-9]{64}$/i.test(item.audit_event_previous_hash)
      || !["recorded", "verified", "failed"].includes(item.integrity_status)
      || (
        item.integrity_status === "verified"
        && (!item.comparison_sha256 || !/^[a-f0-9]{64}$/i.test(item.comparison_sha256))
      )
    ) {
      throw new ApiClientError("Saved comparison history contains an invalid receipt", 502);
    }
  }
  return items;
}

export async function fetchSyntheticContextReplayComparisonById(
  auth: AuthContext,
  patientId: string,
  replayId: string,
  comparisonId: string
): Promise<SyntheticContextReplayComparison> {
  const path = "/api/v1/patient-context/patients/" + encodeURIComponent(patientId)
    + "/decision-replays/" + encodeURIComponent(replayId)
    + "/comparisons/" + encodeURIComponent(comparisonId);
  const response = await apiRequest<SyntheticContextReplayComparison>(path, auth);
  return assertSyntheticContextComparisonSafety(response);
}


export async function fetchPatient(
  auth: AuthContext | undefined,
  id: string
): Promise<SourcedResult<LivePatientContext | null>> {
  if (!isApiConfigured() || !auth) {
    const demo = demoPatients.find((p) => p.id === id);
    if (!demo) {
      return { data: null, source: "synthetic" };
    }
    return {
      source: "synthetic",
      data: {
        patient_id: demo.id,
        source_system: "synthetic-fixture",
        synthetic: true,
        resource_data: {
          resourceType: "Patient",
          id: demo.id,
          name: [{ text: demo.name }],
          gender: demo.sex.toLowerCase(),
          managingOrganization: { display: demo.site }
        },
        provenance: {
          source_system: "synthetic-fixture",
          source_record_id: demo.id,
          source_resource_type: "Patient",
          source_record_id_external: demo.id,
          source_version_id: "1",
          source_last_updated_at: demo.lastEncounter,
          source_recorded_at: demo.lastEncounter,
          effective_time: demo.lastEncounter,
          received_at: demo.lastEncounter,
          payload_sha256: null,
          transform_version: "demo-fixture",
          import_batch_id: "demo-cohort"
        },
        data_quality: []
      }
    };
  }
  const data = await apiRequest<LivePatientContext>(
    `/api/v1/patient-context/patients/${encodeURIComponent(id)}`,
    auth
  );
  return { data, source: "live" };
}

export async function fetchPatientTimeline(
  auth: AuthContext | undefined,
  id: string
): Promise<SourcedResult<LivePatientTimeline | null>> {
  if (!isApiConfigured() || !auth) {
    const demo = demoPatients.find((p) => p.id === id);
    if (!demo) {
      return { data: null, source: "synthetic" };
    }
    return {
      source: "synthetic",
      data: {
        patient_id: demo.id,
        items: demo.timeline.map((evt, index) => ({
          resource_type: "Observation",
          resource_id: `${demo.id}-tl-${index + 1}`,
          effective_time: evt.date,
          source_record_id: evt.source,
          provenance: {
            source_system: evt.source,
            source_record_id: evt.source,
            source_resource_type: "Observation",
            source_record_id_external: evt.source,
            source_version_id: "1",
            source_last_updated_at: evt.date,
            source_recorded_at: evt.date,
            effective_time: evt.date,
            received_at: evt.date,
            payload_sha256: null,
            transform_version: "demo-fixture",
            import_batch_id: "demo-cohort"
          },
          resource_data: {
            title: evt.title,
            description: evt.description,
            state: evt.state
          }
        }))
      }
    };
  }
  const data = await apiRequest<LivePatientTimeline>(
    `/api/v1/patient-context/patients/${encodeURIComponent(id)}/timeline`,
    auth
  );
  return { data, source: "live" };
}

export async function fetchAuditEvents(auth?: AuthContext): Promise<SourcedResult<AuditEventItem[]>> {
  if (!isApiConfigured() || !auth) {
    return { data: getSyntheticAuditEventsList(), source: "synthetic" };
  }
  const res = await apiRequest<{ items: AuditEventItem[] }>("/api/v1/audit/events", auth);
  return { data: res.items ?? [], source: "live" };
}

export async function fetchHealthStatus(): Promise<HealthCheckResult> {
  const timestamp = new Date().toISOString();
  if (!isApiConfigured()) {
    return {
      live: false,
      ready: false,
      database: "synthetic_fixtures_only",
      checked_at: timestamp,
      is_live_service: false,
      status: "not configured"
    };
  }
  try {
    const base = apiBaseUrl();
    const liveRes = await fetch(`${base}/health/live`, { cache: "no-store" });
    const liveOk = liveRes.ok;
    const readyRes = await fetch(`${base}/health/ready`, { cache: "no-store" });
    const readyOk = readyRes.ok;
    return {
      live: liveOk,
      ready: readyOk,
      database: readyOk ? "reachable" : "unavailable",
      checked_at: timestamp,
      is_live_service: true,
      status: liveOk ? "operational" : "offline"
    };
  } catch {
    return {
      live: false,
      ready: false,
      database: "offline",
      checked_at: timestamp,
      is_live_service: false,
      status: "offline"
    };
  }
}

export interface DraftLineageRun {
  id: string;
  case_id: string;
  outcome: string;
  model: string | null;
  model_digest: string | null;
  prompt_version: string;
  verifier_version: string;
  verification_status: string;
  rule_pack_id: string | null;
  rule_pack_version: string | null;
  rule_pack_sha256: string | null;
  evidence_reference_count: number;
  evidence_references: Record<string, unknown>[];
  rule_input_snapshot_sha256: string | null;
  verification_reasons: string[];
  reason_codes: string[];
  draft_sha256: string;
  draft_body_stored: boolean;
  draft_body: Record<string, unknown> | null;
  patient_context_snapshot_sha256: string;
  created_at: string;
}

export interface DraftLineageIntegrity {
  status: "verified" | "internally_consistent" | "inconsistent";
  checks: Record<string, boolean>;
  limitation: string;
}

export interface DraftLineageRecord {
  run: DraftLineageRun;
  review: DraftReviewRecord | null;
  finalisation: DraftFinalisationRecord | null;
  patient_link: { status: "not_linked"; reason: string };
  integrity: DraftLineageIntegrity;
}

/** Read-only lineage of one decision run: record, clinician review and finalisation. */
export function fetchDraftLineage(auth: AuthContext, runId: string): Promise<DraftLineageRecord> {
  return apiRequest<DraftLineageRecord>(`/api/v1/ai/drafts/${encodeURIComponent(runId)}/lineage`, auth);
}
