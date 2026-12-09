import { expect, Page, test } from "@playwright/test";

const MOCK_API_BASE = "http://127.0.0.1:8000";

async function signInToApi(page: Page) {
  await page.getByRole("button", { name: /Sign in to API/i }).click();
  await page.locator("#session-tenant").fill("tenant-t6");
  await page.locator("#session-token").fill("token-t6-high-acr");
  await page.getByRole("button", { name: /Use for this session/i }).click();
  await expect(page.getByRole("button", { name: /Sign out · tenant tenant-t6/i })).toBeVisible();
}

function buildDraftPayload() {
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
    matched_terms: ["blood pressure"]
  };

  return {
    decision_run_id: "run-edit-attest-001",
    status: "draft",
    case_id: "SYNTH-CASE-001",
    jurisdiction: "ZZ",
    summary: "Original draft summary awaiting clinician review.",
    claims: [
      {
        text: "Blood pressure remained elevated across recent synthetic encounters.",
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
    evidence: [{ citation_id: "CIT-LIVE-01", citation }],
    rule_results_status: "not_provided",
    verification: {
      status: "passed",
      checks: ["schema_valid"],
      reason_codes: []
    },
    provider: "ollama",
    model: "llama3.2:3b-live",
    prompt_version: "s5-v1.1",
    reason_codes: [],
    disclaimer: "Clinician review required before any clinical use."
  };
}

test.describe("T6 Option B Edit vs Attest Separation", () => {
  test("saving an edit records the review only, and explicit Attest & Finalise finalises", async ({ page }) => {
    const recordedBodies: Array<{ decision: string; edited_text_sha256: string | null }> = [];
    let finaliseCalls = 0;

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
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify(buildDraftPayload())
        });
        return;
      }
      if (path === "/api/v1/ai/drafts/run-edit-attest-001/reviews") {
        const body = request.postDataJSON() as { decision: string; rationale: string; edited_text_sha256: string | null };
        recordedBodies.push({ decision: body.decision, edited_text_sha256: body.edited_text_sha256 });
        await route.fulfill({
          status: 201,
          contentType: "application/json",
          body: JSON.stringify({
            id: "rev-t6-edit-001",
            run_id: "run-edit-attest-001",
            decision: body.decision,
            rationale: body.rationale,
            reviewed_draft_sha256: "b".repeat(64),
            edited_text_sha256: body.edited_text_sha256,
            reviewer_sub: "clinician.t6@example.org",
            created_at: "2026-04-02T12:10:00Z"
          })
        });
        return;
      }
      if (path === "/api/v1/ai/drafts/run-edit-attest-001/finalise") {
        finaliseCalls += 1;
        await route.fulfill({
          status: 201,
          contentType: "application/json",
          body: JSON.stringify({
            id: "fin-t6-001",
            run_id: "run-edit-attest-001",
            review_id: "rev-t6-edit-001",
            finalised_draft_sha256: "b".repeat(64),
            finaliser_sub: "clinician.t6@example.org",
            created_at: "2026-04-02T12:11:00Z"
          })
        });
        return;
      }
      await route.fulfill({ status: 404, contentType: "application/json", body: JSON.stringify({ detail: "Not found" }) });
    });

    await page.goto("/");
    await signInToApi(page);

    await page.getByRole("link", { name: "Open SYNTH-E-104" }).click();
    await expect(page.getByRole("heading", { name: "Clinical Synthesis Draft" })).toBeVisible({ timeout: 15000 });

    await page.locator("#clinician-review-note").fill("Edited phrasing for clinician clarity.");
    await page.getByRole("button", { name: "Edit draft" }).click();
    await page.locator("textarea.input.min-h-24").fill("Clinician-edited follow-up synthesis text.");
    await page.getByRole("button", { name: "Save edited draft" }).click();

    await expect(page.getByText("Recorded: edited")).toBeVisible();
    await expect(page.getByText(/Finalised as record/i)).toHaveCount(0);
    await expect(page.getByRole("button", { name: /Attest & Finalise/i })).toBeVisible();
    expect(recordedBodies).toHaveLength(1);
    expect(recordedBodies[0].decision).toBe("edited");
    expect(recordedBodies[0].edited_text_sha256).toMatch(/^[0-9a-f]{64}$/);
    expect(finaliseCalls).toBe(0);

    await page.getByRole("button", { name: /Attest & Finalise/i }).click();
    await expect(page.getByText(/Finalised as record fin-t6-0/i)).toBeVisible();
    await expect(page.getByRole("button", { name: /Attest & Finalise/i })).toHaveCount(0);
    expect(recordedBodies).toHaveLength(1);
    expect(finaliseCalls).toBe(1);
  });

  test("Accept & Attest continues to record accepted review and finalise immediately", async ({ page }) => {
    let reviewCalls = 0;
    let finaliseCalls = 0;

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
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify(buildDraftPayload())
        });
        return;
      }
      if (path === "/api/v1/ai/drafts/run-edit-attest-001/reviews") {
        reviewCalls += 1;
        await route.fulfill({
          status: 201,
          contentType: "application/json",
          body: JSON.stringify({
            id: "rev-t6-acc-001",
            run_id: "run-edit-attest-001",
            decision: "accepted",
            rationale: "Accepted directly.",
            reviewed_draft_sha256: "b".repeat(64),
            edited_text_sha256: null,
            reviewer_sub: "clinician.t6@example.org",
            created_at: "2026-04-02T12:10:00Z"
          })
        });
        return;
      }
      if (path === "/api/v1/ai/drafts/run-edit-attest-001/finalise") {
        finaliseCalls += 1;
        await route.fulfill({
          status: 201,
          contentType: "application/json",
          body: JSON.stringify({
            id: "fin-t6-acc",
            run_id: "run-edit-attest-001",
            review_id: "rev-t6-acc-001",
            finalised_draft_sha256: "b".repeat(64),
            finaliser_sub: "clinician.t6@example.org",
            created_at: "2026-04-02T12:11:00Z"
          })
        });
        return;
      }
      await route.fulfill({ status: 404, contentType: "application/json", body: JSON.stringify({ detail: "Not found" }) });
    });

    await page.goto("/");
    await signInToApi(page);

    await page.getByRole("link", { name: "Open SYNTH-E-104" }).click();
    await expect(page.getByRole("heading", { name: "Clinical Synthesis Draft" })).toBeVisible({ timeout: 15000 });

    await page.locator("#clinician-review-note").fill("Accepted directly.");
    await page.getByRole("button", { name: "Accept & Attest" }).click();

    await expect(page.getByText("Recorded: accepted")).toBeVisible();
    await expect(page.getByText(/Finalised as record fin-t6-a/i)).toBeVisible();
    expect(reviewCalls).toBe(1);
    expect(finaliseCalls).toBe(1);
  });
});
