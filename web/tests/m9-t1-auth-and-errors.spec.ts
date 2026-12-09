import { expect, Page, test } from "@playwright/test";

const MOCK_API_BASE = "http://127.0.0.1:8000";

async function signInToApi(page: Page) {
  await page.getByRole("button", { name: /Sign in to API/i }).click();
  await page.locator("#session-tenant").fill("tenant-t1");
  await page.locator("#session-token").fill("synth-token-t1");
  await page.getByRole("button", { name: /Use for this session/i }).click();
  await expect(page.getByRole("button", { name: /Sign out · tenant tenant-t1/i })).toBeVisible();
}

async function navigateInApp(page: Page, linkName: string) {
  const width = page.viewportSize()?.width ?? 1440;
  if (width <= 820) {
    // Keyboard activation: focus + Enter does not depend on pointer hit-testing,
    // so an overlapping element in the top bar cannot block it.
    const openNav = page.getByRole("button", { name: "Open navigation" });
    await openNav.waitFor({ state: "visible" });
    await openNav.focus();
    await page.keyboard.press("Enter");
    await page.locator("aside.sidebar.sidebar-open").waitFor({ state: "visible" });
  }
  await page.locator("aside.sidebar").getByRole("link", { name: linkName, exact: true }).click();
}

test.describe("T1 Auth Wiring, Live Source Separation, and Fail-Loud Error States", () => {
  test("signed-out routes display visible Synthetic fixture labels", async ({ page }) => {
    for (const route of ["/", "/evidence-library", "/rule-packs", "/audit-security"]) {
      await page.goto(route);
      await expect(page.getByText("Synthetic fixture").first()).toBeVisible();
    }
  });

  test("signed-in flow passes auth headers and renders live mocked data across all four screens", async ({ page }) => {
    const authHeaders = new Map<string, { auth: string | null; tenant: string | null }>();

    await page.addInitScript((baseUrl: string) => {
      (window as Window & { __NORTHSTAR_API_BASE_URL__?: string }).__NORTHSTAR_API_BASE_URL__ = baseUrl;
    }, MOCK_API_BASE);

    await page.route(`${MOCK_API_BASE}/**`, async (route) => {
      const request = route.request();
      const url = new URL(request.url());
      const path = url.pathname;
      const headers = request.headers();

      if (path.startsWith("/api/v1/")) {
        authHeaders.set(path, {
          auth: headers["authorization"] ?? null,
          tenant: headers["x-tenant-id"] ?? null
        });
      }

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
            configured_model: "live-test-model",
            reason_code: null
          })
        });
        return;
      }
      if (path === "/api/v1/evidence/sources") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            items: [
              {
                id: "9901",
                source_id: "LIVE-SRC-901",
                title: "Live API Cardiology Reference",
                publisher: "SYNTELIO Live Registry",
                jurisdiction: "ZZ",
                publication_date: "2026-04-01",
                effective_from: "2026-04-01",
                review_due_at: "2027-04-01",
                licence_status: "approved",
                rights_state: "open_reference",
                version: "2.0",
                workflow_state: "approved",
                document_sha256: "live0123456789abcdef",
                sections_count: 12,
                summary: "Returned from live mocked API endpoint."
              }
            ]
          })
        });
        return;
      }
      if (path === "/api/v1/clinical-rules/rule-packs") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            items: [
              {
                id: "rp-live-999",
                rule_pack_id: "RP-LIVE-999",
                version: "2.1.0",
                title: "Live Mock Cardiology Scope",
                jurisdiction: "ZZ",
                workflow_state: "submitted",
                created_at: "2026-04-01T10:00:00Z",
                guideline_source_id: "LIVE-SRC-901"
              }
            ]
          })
        });
        return;
      }
      if (path === "/api/v1/audit/events") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            items: [
              {
                id: "501",
                occurred_at: "2026-04-02T12:00:00Z",
                actor_sub: "clinician.live@example.org",
                action: "live.audit.verified",
                resource_type: "audit_ledger",
                resource_id: "LIVE-EVT-501",
                outcome: "success",
                correlation_id: "corr-live-501",
                previous_hash: "0".repeat(64),
                event_hash: "b".repeat(64)
              }
            ]
          })
        });
        return;
      }
      await route.fulfill({ status: 404, contentType: "application/json", body: JSON.stringify({ detail: "Not found" }) });
    });

    await page.goto("/");
    await signInToApi(page);

    await expect(page.getByText("Live API")).toBeVisible();
    await expect(page.getByText(/Ready \(live-test-model\)/i)).toBeVisible();

    await navigateInApp(page, "Evidence Library");
    await expect(page.getByRole("heading", { name: "Evidence Library" })).toBeVisible();
    await expect(page.getByText("Live API", { exact: true })).toBeVisible();
    await expect(page.getByText("LIVE-SRC-901")).toBeVisible();
    await expect(page.getByText("SYNTH-SRC-014")).toHaveCount(0);

    await navigateInApp(page, "Rule Packs");
    await expect(page.getByRole("heading", { name: "Rule Packs" })).toBeVisible();
    await expect(page.getByText("Live API", { exact: true })).toBeVisible();
    await expect(page.getByText("RP-LIVE-999").first()).toBeVisible();
    await expect(page.getByText("RP-HTN-001")).toHaveCount(0);

    await navigateInApp(page, "Audit & Security");
    await expect(page.getByRole("heading", { name: "Audit & Security Explorer" })).toBeVisible();
    await expect(page.getByText("Live API", { exact: true })).toBeVisible();
    await expect(page.getByRole("table", { name: "Audit log table" }).getByText("live.audit.verified")).toBeVisible();

    for (const expectedPath of [
      "/api/v1/ai/status",
      "/api/v1/evidence/sources",
      "/api/v1/clinical-rules/rule-packs",
      "/api/v1/audit/events"
    ]) {
      expect(authHeaders.get(expectedPath)).toEqual({
        auth: "Bearer synth-token-t1",
        tenant: "tenant-t1"
      });
    }
  });

  test("signed-in API errors show inline alert with Retry and suppress synthetic fixtures", async ({ page }) => {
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

      if (shouldFail && path.startsWith("/api/v1/")) {
        await route.fulfill({
          status: 500,
          contentType: "application/json",
          body: JSON.stringify({ detail: "Simulated upstream outage" })
        });
        return;
      }

      if (path === "/api/v1/audit/events") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            items: [
              {
                id: "502",
                occurred_at: "2026-04-02T12:05:00Z",
                actor_sub: "clinician.live@example.org",
                action: "live.audit.recovered",
                resource_type: "audit_ledger",
                resource_id: "LIVE-EVT-502",
                outcome: "success",
                correlation_id: "corr-live-502",
                previous_hash: "0".repeat(64),
                event_hash: "c".repeat(64)
              }
            ]
          })
        });
        return;
      }

      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ items: [] }) });
    });

    await page.goto("/");
    await signInToApi(page);

    await expect(page.getByRole("alert").filter({ hasText: "Simulated upstream outage" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Retry" })).toBeVisible();
    await expect(page.getByText(/Bounded demo/i)).toHaveCount(0);

    await navigateInApp(page, "Evidence Library");
    await expect(page.getByRole("heading", { name: "Evidence Library" })).toBeVisible();
    await expect(page.getByRole("alert").filter({ hasText: "Simulated upstream outage" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Retry" })).toBeVisible();
    await expect(page.getByText("SYNTH-SRC-014")).toHaveCount(0);

    await navigateInApp(page, "Rule Packs");
    await expect(page.getByRole("heading", { name: "Rule Packs" })).toBeVisible();
    await expect(page.getByRole("alert").filter({ hasText: "Simulated upstream outage" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Retry" })).toBeVisible();
    await expect(page.getByText("RP-HTN-001")).toHaveCount(0);

    await navigateInApp(page, "Audit & Security");
    await expect(page.getByRole("heading", { name: "Audit & Security Explorer" })).toBeVisible();
    await expect(page.getByRole("alert").filter({ hasText: "Simulated upstream outage" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Retry" })).toBeVisible();
    await expect(page.getByText("encounter.viewed")).toHaveCount(0);

    shouldFail = false;
    await page.getByRole("button", { name: "Retry" }).click();
    await expect(page.getByRole("alert").filter({ hasText: "Simulated upstream outage" })).toHaveCount(0);
    await expect(page.getByRole("table", { name: "Audit log table" }).getByText("live.audit.recovered")).toBeVisible();
  });
});
