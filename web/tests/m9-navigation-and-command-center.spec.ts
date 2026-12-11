import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

test.describe("M9 Command Center & Global Shell", () => {
  test("renders Glass V2 Command Center with real service probes and synthetic fixture metrics", async ({ page }) => {
    await page.goto("/");

    // Preserve the existing SYNTELIO brand and global shell.
    await expect(page.getByRole("img", { name: "SYNTELIO", exact: true })).toBeVisible();
    await expect(page.getByText("Clinical Intelligence Platform", { exact: true })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Clinical Command Center" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Trace every fact. Understand every source." })).toBeVisible();

    // Metrics are computed from the repository's labelled synthetic fixture records.
    await expect(page.getByText("Patient cohort", { exact: true })).toBeVisible();
    await expect(page.getByText("Awaiting review", { exact: true })).toBeVisible();
    await expect(page.getByText("Data quality flags", { exact: true })).toBeVisible();
    await expect(page.getByText("Evidence sources", { exact: true })).toBeVisible();
    await expect(page.getByText("Synthetic patient records", { exact: true })).toBeVisible();

    // Operational queue, chart and sample event log are clearly labelled.
    await expect(page.getByRole("heading", { name: "Active work queue" })).toBeVisible();
    await expect(page.getByText("SYNTH-E-104")).toBeVisible();
    await expect(page.getByText("SYNTH-E-107")).toBeVisible();
    await expect(page.getByText("SYNTH-E-112")).toBeVisible();
    await expect(page.getByRole("heading", { name: "Activity trend" })).toBeVisible();
    await expect(page.getByText("Illustrative values only · not measured clinical activity")).toBeVisible();
    await expect(page.getByRole("heading", { name: "Recent activity" })).toBeVisible();
    await expect(page.getByText("Fixture timestamps · not a live event stream")).toBeVisible();

    // Service states come from actual health / AI gateway probes; audit is not falsely shown as verified.
    await expect(page.getByRole("heading", { name: "Platform & service health" })).toBeVisible();
    await expect(page.getByText("API service", { exact: true })).toBeVisible();
    await expect(page.getByText("Database readiness", { exact: true })).toBeVisible();
    await expect(page.getByText("AI gateway", { exact: true })).toBeVisible();
    await expect(page.getByText("Audit integrity", { exact: true })).toBeVisible();
    await expect(page.getByText("Not verified here", { exact: true })).toBeVisible();

    // Command palette remains reachable from the global shell.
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

    for (const route of routes) {
      await page.goto(route.url);
      await expect(page.getByRole("heading", { name: route.heading })).toBeVisible();
    }
  });

  test("accessibility check on Glass V2 Command Center", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("heading", { level: 1, name: "Clinical Command Center" })).toBeVisible();
    const accessibilityScanResults = await new AxeBuilder({ page }).analyze();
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
