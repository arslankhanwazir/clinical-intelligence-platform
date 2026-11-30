import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

test.describe("M9 Patient Directory, Profile & Timeline", () => {
  test("patient directory search and matching guard", async ({ page }) => {
    await page.goto("/patients");

    await expect(page.getByRole("heading", { name: "Patients" })).toBeVisible();
    await expect(page.getByText(/Patient Matching Guard Active/i)).toBeVisible();

    // Verify all synthetic patients listed initially
    await expect(page.getByText("Mira Chen")).toBeVisible();
    await expect(page.getByText("Noah Williams")).toBeVisible();
    await expect(page.getByText("Ava Patel")).toBeVisible();
    await expect(page.getByText("Tariq Mahmood")).toBeVisible();

    // Test search filter
    const search = page.getByLabel("Search patients by name or ID");
    await search.fill("Tariq");
    await expect(page.getByText("Tariq Mahmood")).toBeVisible();
    await expect(page.getByText("Mira Chen")).not.toBeVisible();

    // Clear search
    await page.getByLabel("Clear search").click();
    await expect(page.getByText("Mira Chen")).toBeVisible();

    // Test Merge & Reconcile Guard modal
    await page.getByRole("button", { name: /Merge & Reconcile Guard/i }).click();
    await expect(page.getByText("Patient Matching & Reconciliation Guard")).toBeVisible();
    await page.getByRole("button", { name: /Close guard details/i }).click();
    await expect(page.getByText("Patient Matching & Reconciliation Guard")).not.toBeVisible();
  });

  test("patient profile displays vitals, provenance and longitudinal timeline", async ({ page }) => {
    await page.goto("/patients/SYNTH-P-1042");

    await expect(page.getByRole("heading", { name: "Mira Chen", level: 1 })).toBeVisible();
    await expect(page.getByText("SYNTH-P-1042", { exact: true })).toBeVisible();
    await expect(page.getByText("58 years", { exact: true })).toBeVisible();

    // Verify clinical observations
    await expect(page.getByRole("cell", { name: "Blood pressure" })).toBeVisible();
    await expect(page.getByText("152/94")).toBeVisible();
    await expect(page.getByText("SYNTH-SRC-OBS-01")).toBeVisible();

    // Verify longitudinal timeline
    await expect(page.getByText("Longitudinal Clinical Timeline")).toBeVisible();
    await expect(page.getByText("Follow-up encounter opened")).toBeVisible();
    await expect(page.getByText("SYNTH-E-104").first()).toBeVisible();
    await expect(page.getByText("Observation imported")).toBeVisible();
    await expect(page.getByText("SYNTH-OBS-221")).toBeVisible();

    // Verify truth-in-presentation note
    await expect(page.getByText(/Observations are not currently evaluated against active clinical guidelines/i)).toBeVisible();
  });

  test("handles unknown patient ID with 404", async ({ page }) => {
    await page.goto("/patients/SYNTH-UNKNOWN-9999");
    await expect(page.getByText("404 · not found")).toBeVisible();
    await expect(page.getByText("This demo record does not exist")).toBeVisible();
  });

  test("accessibility check on Patient Directory", async ({ page }) => {
    await page.goto("/patients");
    await expect(page.getByRole("heading", { level: 1, name: "Patients" })).toBeVisible();
    const accessibilityScanResults = await new AxeBuilder({ page })
      .disableRules(["color-contrast"])
      .analyze();
    expect(accessibilityScanResults.violations).toEqual([]);
  });
});
