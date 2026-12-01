import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

test.describe("M9 Encounter Workspace & M8 AI Contract Integration", () => {
  test("resolves correct patient for SYNTH-E-104 and renders 3-column layout", async ({ page }) => {
    await page.goto("/encounters/SYNTH-E-104");

    // Verify page header
    await expect(page.getByRole("heading", { name: /Follow-up Review · SYNTH-E-104/i })).toBeVisible();

    // Verify correct patient resolution: Mira Chen (SYNTH-P-1042)
    const patientContext = page.getByRole("region", { name: "Patient record column" });
    await expect(patientContext).toBeVisible();
    await expect(patientContext.getByText("Mira Chen", { exact: true })).toBeVisible();
    await expect(patientContext.getByText("SYNTH-P-1042")).toBeVisible();
    await expect(patientContext.getByText("58 years · Female · North Clinic · Demo")).toBeVisible();

    // Verify clinical observations with units and data quality
    await expect(patientContext.getByText("Blood pressure")).toBeVisible();
    await expect(patientContext.getByText("152/94")).toBeVisible();
    await expect(patientContext.getByText("mmHg")).toBeVisible();
    await expect(patientContext.getByText("Amlodipine 5 mg daily · sample record")).toBeVisible();

    // Verify Column 2: Clinical Workflow & Canonical M8 Draft
    const workflowCol = page.getByRole("region", { name: "Clinical workflow column" });
    await expect(workflowCol).toBeVisible();
    await expect(workflowCol.getByText("Discrete Clinical Workflow")).toBeVisible();
    await expect(page.getByRole("heading", { name: "Evidence lineage" })).toBeVisible();
    await expect(page.getByText(/Lineage reflects the current synthetic draft data/i)).toBeVisible();

    // Verify Canonical M8 synthesis draft elements
    await expect(workflowCol.getByText(/Case: SYNTH-CASE-001/i)).toBeVisible();
    await expect(workflowCol.getByText(/Jurisdiction: ZZ/i)).toBeVisible();
    await expect(workflowCol.getByText(/Grounded Demonstration Claims/i)).toBeVisible();

    // Verify claims fact support and evidence support
    await expect(workflowCol.getByText(/Demonstration claim: Recorded blood pressure of 152\/94 mmHg/i).first()).toBeVisible();
    await expect(workflowCol.getByText(/Fact support:/i).first()).toBeVisible();
    await expect(workflowCol.getByText(/Evidence citation:/i).first()).toBeVisible();

    // Verify missing fields identified
    await expect(workflowCol.getByText(/Baseline Serum Creatinine \/ eGFR/i)).toBeVisible();

    // Verify clinician questions
    await expect(workflowCol.getByText(/Has the patient experienced peripheral edema/i)).toBeVisible();

    // Verify mandatory clinical disclaimer
    await expect(workflowCol.getByText(/Simulated demonstration response only\. Not a diagnosis/i)).toBeVisible();

    // Verify Column 3: Evidence Ledger
    const evidenceCol = page.getByRole("region", { name: "Evidence ledger column" });
    await expect(evidenceCol).toBeVisible();
    await expect(evidenceCol.getByText("Evidence Ledger")).toBeVisible();
    await expect(evidenceCol.getByText("SYNTH-SRC-014").first()).toBeVisible();
    await expect(evidenceCol.getByText(/Page 2/i).first()).toBeVisible();

    // Verify Output Verification status
    await expect(evidenceCol.getByText("Output Verification")).toBeVisible();
    await expect(evidenceCol.getByText(/Simulated Fixture \(Not live\)/i)).toBeVisible();
    await expect(evidenceCol.getByText(/Not run \(Demonstration mode\)/i)).toBeVisible();

    // Verify review gate interaction
    await workflowCol.getByRole("button", { name: /Accept & Attest/i }).click();
    await expect(workflowCol.getByText("Accepted in demo")).toBeVisible();

    // Inspect evidence modal
    await evidenceCol.getByRole("button", { name: /Inspect excerpt/i }).first().click();
    await expect(page.getByText("M7 Evidence Document Inspection")).toBeVisible();
    await expect(page.getByText(/Document SHA-256:/i)).toBeVisible();
    await page.getByRole("button", { name: /Close preview/i }).click();
    await expect(page.getByText("M7 Evidence Document Inspection")).not.toBeVisible();
  });

  test("resolves different patient for SYNTH-E-107 (Noah Williams)", async ({ page }) => {
    await page.goto("/encounters/SYNTH-E-107");

    // Verify Noah Williams (SYNTH-P-1077) is resolved, NOT Mira Chen
    await expect(page.getByRole("heading", { name: /Follow-up Review · SYNTH-E-107/i })).toBeVisible();
    const patientContext = page.getByRole("region", { name: "Patient record column" });
    await expect(patientContext.getByText("Noah Williams", { exact: true })).toBeVisible();
    await expect(patientContext.getByText("SYNTH-P-1077")).toBeVisible();
    await expect(patientContext.getByText("46 years · Male · North Clinic · Demo")).toBeVisible();
    await expect(patientContext.getByText("Salbutamol inhaler 100 mcg as needed · sample record")).toBeVisible();
  });

  test("accessibility check on encounter workspace", async ({ page }) => {
    await page.goto("/encounters/SYNTH-E-104");
    await expect(
      page.getByRole("heading", { level: 1, name: "Follow-up Review · SYNTH-E-104" })
    ).toBeVisible();
    const accessibilityScanResults = await new AxeBuilder({ page })
      .analyze();
    expect(accessibilityScanResults.violations).toEqual([]);
  });
});
