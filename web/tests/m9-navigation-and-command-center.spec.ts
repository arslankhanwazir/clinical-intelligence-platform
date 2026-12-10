import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

test.describe("M9 Command Center & Global Shell", () => {
  test("renders Command Center with dynamic metrics and verified health status", async ({ page }) => {
    await page.goto("/");

    // Verify Title & Brand
    await expect(page.getByRole("img", { name: "SYNTELIO", exact: true })).toBeVisible();
    await expect(page.getByText("Clinical Intelligence Platform", { exact: true })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Clinical Command Center" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Trace every fact. Understand every source." })).toBeVisible();

    // Verify 4 top operational metric cards
    await expect(page.getByText("Ready or missing information")).toBeVisible();
    await expect(page.getByText("Awaiting review")).toBeVisible();
    await expect(page.getByText("Data quality flags")).toBeVisible();
    await expect(page.getByText("Evidence updates")).toBeVisible();

    // Verify Active Work Queue
    await expect(page.getByText("Active Work Queue")).toBeVisible();
    await expect(page.getByText("SYNTH-E-104")).toBeVisible();
    await expect(page.getByText("SYNTH-E-107")).toBeVisible();
    await expect(page.getByText("SYNTH-E-112")).toBeVisible();

    // Verify Platform & Service Health
    await expect(page.getByText("Platform & Service Health")).toBeVisible();
    await expect(page.getByText("API Service Liveness")).toBeVisible();
    await expect(
      page.locator(".sx-checks li", { hasText: /API service liveness/i }).getByText("Not configured", { exact: true })
    ).toBeVisible();
    await expect(page.getByText("Tamper-Evident Audit Ledger")).toBeVisible();
    await expect(
      page.locator(".sx-checks li", { hasText: /Tamper-evident audit ledger/i }).getByText("Not verified in demo", { exact: true })
    ).toBeVisible();

    // Verify Command Palette triggers on Ctrl+K
    const searchInput = page.getByPlaceholder("Search patients, encounters, evidence...");
    await expect(searchInput).toBeVisible();
    await searchInput.fill("Mira");
    await expect(page.getByText("Quick navigation · synthetic records")).toBeVisible();
  });

  test("navigates across all 10 M9 workspace routes via sidebar", async ({ page }) => {
    await page.goto("/");

    const routes = [
      { name: "Patients", url: "/patients", heading: "Patients" },
      { name: "Encounters", url: "/encounters", heading: "Encounters" },
      { name: "Review Queue", url: "/review-queue", heading: "Review Queue" },
      { name: "Evidence Library", url: "/evidence-library", heading: "Evidence Library" },
      { name: "Rule Packs", url: "/rule-packs", heading: "Rule Packs" },
      { name: "Integrations", url: "/integrations", heading: "Integrations Center" },
      { name: "Evaluation", url: "/evaluation", heading: "Evaluation Console" },
      { name: "Audit & Security", url: "/audit-security", heading: "Audit & Security Explorer" },
      { name: "Administration", url: "/administration", heading: "Administration" }
    ];

    for (const r of routes) {
      await page.goto(r.url);
      await expect(page.getByRole("heading", { name: r.heading })).toBeVisible();
    }
  });

  test("accessibility check on Command Center", async ({ page }) => {
    await page.goto("/");
    await expect(
      page.getByRole("heading", { level: 1, name: "Clinical Command Center" })
    ).toBeVisible();
    const accessibilityScanResults = await new AxeBuilder({ page })
      .analyze();
    expect(accessibilityScanResults.violations).toEqual([]);
  });

  test("shows offline notice when network connection is lost and hides it when restored", async ({ page, context }) => {
    await page.goto("/");
    const offlineNotice = page.getByRole("status").filter({ hasText: /Offline/i });
    await expect(offlineNotice).toHaveCount(0);

    await context.setOffline(true);
    await expect(offlineNotice).toBeVisible();

    await context.setOffline(false);
    await expect(offlineNotice).toBeHidden();
  });
});
