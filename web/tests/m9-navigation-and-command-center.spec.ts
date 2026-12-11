import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

test.describe("M9 Command Center & Global Shell", () => {
  test("renders the redesigned Glass V2 clinical operations dashboard", async ({ page }) => {
    await page.goto("/");

    // Existing brand and global navigation remain unchanged.
    await expect(page.getByRole("img", { name: "SYNTELIO", exact: true })).toBeVisible();
    await expect(page.getByText("Clinical Intelligence Platform", { exact: true })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Clinical Command Center" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Good morning, Demo Clinician." })).toBeVisible();

    // Metric cards use the actual synthetic fixtures and link to the relevant workspaces.
    await expect(page.getByText("Synthetic patient cohort", { exact: true })).toBeVisible();
    await expect(page.getByText("Awaiting review", { exact: true })).toBeVisible();
    await expect(page.getByText("Data quality flags", { exact: true })).toBeVisible();
    await expect(page.getByText("Evidence catalogue", { exact: true })).toBeVisible();

    // Distinct operational modules replace the previous hero/queue/chart/recents/health stack.
    await expect(page.getByRole("heading", { name: "Active work queue" })).toBeVisible();
    await expect(page.getByText("SYNTH-E-104")).toBeVisible();
    await expect(page.getByText("SYNTH-E-107")).toBeVisible();
    await expect(page.getByRole("heading", { name: "Review workload" })).toBeVisible();
    await expect(page.getByText("Distribution of the synthetic encounter fixtures.")).toBeVisible();
    await expect(page.getByRole("heading", { name: "Quick access" })).toBeVisible();
    await expect(page.getByRole("link", { name: /Patient directory/ })).toBeVisible();
    await expect(page.getByRole("link", { name: /Encounter workspace/ })).toBeVisible();
    await expect(page.getByRole("link", { name: /Review queue/ })).toBeVisible();
    await expect(page.getByRole("link", { name: /Evidence library/ })).toBeVisible();

    // Event history is explicitly labelled as fixture data.
    await expect(page.getByRole("heading", { name: "Recent activity" })).toBeVisible();
    await expect(page.getByText("Sample events included with the demonstration fixture.")).toBeVisible();
    await expect(page.getByText("Fixture timestamps · not a live stream")).toBeVisible();

    // Runtime statuses use actual probes and never falsely claim audit verification.
    await expect(page.getByRole("heading", { name: "Platform health" })).toBeVisible();
    await expect(page.getByText("API service", { exact: true })).toBeVisible();
    await expect(page.getByText("Database readiness", { exact: true })).toBeVisible();
    await expect(page.getByText("AI gateway", { exact: true })).toBeVisible();

    const searchInput = page.getByPlaceholder("Search patients, encounters, evidence...");
    await expect(searchInput).toBeVisible();
    await searchInput.fill("Mira");
    await expect(page.getByText("Quick navigation · synthetic records")).toBeVisible();
  });

  test("navigates across all M9 workspace routes via sidebar", async ({ page }) => {
    await page.goto("/");

    const routes = [
      { url: "/patients", heading: "Patients" },
      { url: "/encounters", heading: "Encounters" },
      { url: "/review-queue", heading: "Review Queue" },
      { url: "/evidence-library", heading: "Evidence Library" },
      { url: "/rule-packs", heading: "Rule Packs" },
      { url: "/integrations", heading: "Integrations Center" },
      { url: "/evaluation", heading: "Evaluation Console" },
      { url: "/audit-security", heading: "Audit & Security Explorer" },
      { url: "/administration", heading: "Administration" }
    ];

    for (const route of routes) {
      await page.goto(route.url);
      await expect(page.getByRole("heading", { name: route.heading })).toBeVisible();
    }
  });

  test("accessibility check on redesigned Command Center", async ({ page }) => {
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
