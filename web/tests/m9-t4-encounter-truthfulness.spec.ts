import { expect, Page, test } from "@playwright/test";

const MOCK_API_BASE = "http://127.0.0.1:8000";

async function signInToApi(page: Page) {
  await page.getByRole("button", { name: /Sign in to API/i }).click();
  await page.locator("#session-tenant").fill("tenant-t4");
  await page.locator("#session-token").fill("token-t4");
  await page.getByRole("button", { name: /Use for this session/i }).click();
  await expect(page.getByRole("button", { name: /Sign out · tenant tenant-t4/i })).toBeVisible();
}

function buildLiveDraftPayload() {
  const citation = {
    source_id: "LIVE-SRC-014",
    title: "Live Verified Cardiology Reference",
    version: "1.2",
    jurisdiction: "ZZ",
    document_sha256: "a1b2c3d4e5f678901234567890abcdef",
    page_number: 4,
    section_title: "Follow-up Review",
    section_locator: "Section 4.1 · Follow-up",
    chunk_index: 1,
    chunk_sha256: "fedcba0987654321fedcba0987654321",
    snippet: "Confirm elevated readings across follow-up encounters.",
    matched_terms: ["blood pressure", "follow-up"]
  };

  return {
    decision_run_id: "run-live-t4-001",
    status: "draft",
    case_id: "SYNTH-CASE-001",
    jurisdiction: "ZZ",
    summary: "Live server synthesis summary for fixed case SYNTH-CASE-001.",
    claims: [
      {
        text: "Blood pressure reading remains above threshold per verified guideline excerpt.",
        fact_support: [
          {
            fact_id: "FACT-BP-01",
            label: "Systolic BP",
            value: "148",
            unit: "mmHg",
            observed_on: "2026-04-01T09:00:00Z",
            source_reference: "synthetic_vitals:BP-01",
            quality_state: "valid"
          }
        ],
        evidence_support: [
          {
            citation_id: "CIT-LIVE-01",
            exact_quote: "Confirm elevated readings across follow-up encounters.",
            citation
          }
        ]
      }
    ],
    missing_fields: [],
    clinician_questions: [],
    evidence: [
      {
        citation_id: "CIT-LIVE-01",
        citation
      }
    ],
    rule_results_status: "not_provided",
    verification: {
      status: "passed",
      checks: ["schema_valid", "fact_ids_verified"],
      reason_codes: ["LIVE_REASON_CHECK"]
    },
    provider: "ollama",
    model: "llama3.2:3b-live",
    prompt_version: "s5-v1.1",
    reason_codes: ["LIVE_REASON_CHECK"],
    disclaimer: "Clinician review required before any clinical use."
  };
}

test.describe("T4 Encounter Workspace Live Verification & Fixed-Case Truthfulness", () => {
  test("signed-out encounter workspace keeps simulated fixture status and fixed-case disclosure", async ({ page }) => {
    await page.goto("/encounters/SYNTH-E-104");
    await expect(page.getByText(/Simulated Fixture \(Not live\)/i)).toBeVisible();
    await expect(page.getByText(/Not run \(Demonstration mode\)/i)).toBeVisible();
    await expect(page.getByText(/Configured \(Unavailable locally\)/i)).toBeVisible();
    await expect(page.getByRole("status").filter({ hasText: "Fixed case scope:" })).toContainText("SYNTH-CASE-001");
    await expect(page.getByRole("status").filter({ hasText: "Fixed case scope:" })).toContainText("SYNTH-E-104");
  });

  test("signed-in live draft renders actual verifier state, model telemetry, and fixed-case notice", async ({ page }) => {
    let draftAuth: string | null = null;
    let draftTenant: string | null = null;

    await page.addInitScript((baseUrl: string) => {
      (window as Window & { __NORTHSTAR_API_BASE_URL__?: string }).__NORTHSTAR_API_BASE_URL__ = baseUrl;
    }, MOCK_API_BASE);

    await page.route(`${MOCK_API_BASE}/**`, async (route) => {
      const request = route.request();
      const path = new URL(request.url()).pathname;

      if (path === "/health/live" || path === "/health/ready") {
        await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ status: "ok" }) });
        return;
      }
      if (path === "/api/v1/ai/status") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            enabled: true,
            available: true,
            provider: "ollama",
            model_configured: true,
            configured_model: "llama3.2:3b-live",
            reason_code: null
          })
        });
        return;
      }
      if (path === "/api/v1/ai/drafts") {
        const headers = request.headers();
        draftAuth = headers["authorization"] ?? null;
        draftTenant = headers["x-tenant-id"] ?? null;
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify(buildLiveDraftPayload())
        });
        return;
      }
      await route.fulfill({ status: 404, contentType: "application/json", body: JSON.stringify({ detail: "Not found" }) });
    });

    await page.goto("/");
    await signInToApi(page);

    await page.getByRole("link", { name: "Open SYNTH-E-107" }).click();
    await expect(page.getByRole("heading", { name: "Clinical Synthesis Draft" })).toBeVisible();

    await expect(page.getByText("Live server synthesis summary for fixed case SYNTH-CASE-001.")).toBeVisible();
    await expect(page.getByText("Passed (Live verifier)")).toBeVisible();
    await expect(page.getByText("LIVE_REASON_CHECK")).toBeVisible();
    await expect(page.getByText("ollama: llama3.2:3b-live")).toBeVisible();
    await expect(page.getByText("Live Evidence Citation")).toBeVisible();
    await expect(page.getByRole("status").filter({ hasText: "Fixed case scope:" })).toContainText("SYNTH-CASE-001");
    await expect(page.getByRole("status").filter({ hasText: "Fixed case scope:" })).toContainText("SYNTH-E-107");

    await expect(page.getByText(/Simulated Fixture \(Not live\)/i)).toHaveCount(0);
    await expect(page.getByText(/Not run \(Demonstration mode\)/i)).toHaveCount(0);
    await expect(page.getByText(/Configured \(Unavailable locally\)/i)).toHaveCount(0);

    expect(draftAuth).toBe("Bearer token-t4");
    expect(draftTenant).toBe("tenant-t4");
  });

  test("signed-in draft failure renders inline alert with Retry and recovers without showing fake fixture", async ({ page }) => {
    let shouldFail = true;

    await page.addInitScript((baseUrl: string) => {
      (window as Window & { __NORTHSTAR_API_BASE_URL__?: string }).__NORTHSTAR_API_BASE_URL__ = baseUrl;
    }, MOCK_API_BASE);

    await page.route(`${MOCK_API_BASE}/**`, async (route) => {
      const path = new URL(route.request().url()).pathname;

      if (path === "/health/live" || path === "/health/ready") {
        await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ status: "ok" }) });
        return;
      }
      if (path === "/api/v1/ai/status") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            enabled: true,
            available: true,
            provider: "ollama",
            model_configured: true,
            configured_model: "llama3.2:3b-live",
            reason_code: null
          })
        });
        return;
      }
      if (path === "/api/v1/ai/drafts") {
        if (shouldFail) {
          await route.fulfill({
            status: 500,
            contentType: "application/json",
            body: JSON.stringify({ detail: "Draft gateway timeout" })
          });
          return;
        }
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify(buildLiveDraftPayload())
        });
        return;
      }
      await route.fulfill({ status: 404, contentType: "application/json", body: JSON.stringify({ detail: "Not found" }) });
    });

    await page.goto("/");
    await signInToApi(page);

    await page.getByRole("link", { name: "Open SYNTH-E-104" }).click();
    await expect(page.getByRole("heading", { name: "Clinical Synthesis Draft" })).toBeVisible();
    await expect(page.getByRole("alert").filter({ hasText: "Draft gateway timeout" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Retry" })).toBeVisible();
    await expect(page.getByText(/Simulated Fixture \(Not live\)/i)).toHaveCount(0);

    shouldFail = false;
    await page.getByRole("button", { name: "Retry" }).click();
    await expect(page.getByRole("alert").filter({ hasText: "Draft gateway timeout" })).toHaveCount(0);
    await expect(page.getByText("Passed (Live verifier)")).toBeVisible();
  });
});
