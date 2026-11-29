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

function apiBaseUrl(): string {
  const configured = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
  if (!configured) throw new ApiClientError("API base URL is not configured", 0, "api_not_configured");
  const url = new URL(configured);
  if (!["http:", "https:"].includes(url.protocol) || url.username || url.password) {
    throw new ApiClientError("API base URL is invalid", 0, "invalid_api_url");
  }
  return url.toString().replace(/\/$/, "");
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
  if (target.origin !== new URL(base).origin || !target.pathname.startsWith("/api/v1/")) {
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

export interface AiGatewayStatus {
  enabled: boolean;
  available: boolean;
  provider: "ollama";
  model_configured: boolean;
  reason_code: string | null;
}

export interface AiDraftRequest {
  case_id: string;
  jurisdiction: "ZZ";
  evidence_query: string;
  facts: Array<{
    fact_id: string;
    label: string;
    value: string;
    unit?: string;
    source_reference: string;
    quality_state: "valid" | "flagged" | "conflicted" | "stale";
  }>;
  missing_fields: Array<{
    field_id: string;
    label: string;
    reason_code: "not_recorded" | "stale" | "conflict" | "quality_flag" | "not_provided";
  }>;
}

export interface AiDraftResponse {
  status: "draft" | "abstained";
  case_id: string;
  jurisdiction: "ZZ";
  summary?: string | null;
  claims: Array<{
    text: string;
    evidence_support: Array<{
      citation_id: string;
      exact_quote: string;
      citation: {
        source_id: string;
        title: string;
        version: string;
        jurisdiction: string;
        page_number: number;
        section_locator: string;
        document_sha256: string;
        chunk_sha256: string;
      };
    }>;
  }>;
  reason_codes: string[];
  rule_results_status: "not_provided";
  prompt_version: string;
  disclaimer: string;
}

export function getAiGatewayStatus(auth: AuthContext): Promise<AiGatewayStatus> {
  return apiRequest<AiGatewayStatus>("/api/v1/ai/status", auth);
}

export function createAiDraft(auth: AuthContext, request: AiDraftRequest): Promise<AiDraftResponse> {
  return apiRequest<AiDraftResponse>("/api/v1/ai/drafts", auth, {
    method: "POST",
    body: JSON.stringify(request)
  });
}
