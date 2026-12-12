import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

test.describe("M9 Clinical Governance & Infrastructure Workspaces", () => {
  test("Review Queue displays dynamic counts, filters, and bulk-approval disabled notice", async ({ page }) => {
    await page.goto("/review-queue");

    await expect(page.getByRole("heading", { name: "Review Queue" })).toBeVisible();
    const accessibilityScanResults = await new AxeBuilder({ page }).analyze();
    expect(accessibilityScanResults.violations).toEqual([]);
    await expect(page.locator(".data-label").filter({ hasText: "Ready for Review" })).toBeVisible();
    await expect(page.getByText("Missing / Incomplete Context")).toBeVisible();
    await expect(page.getByText("Evidence Verification Due")).toBeVisible();
    await expect(page.getByText(/Bulk approvals and automated chart sign-offs are strictly disabled/i)).toBeVisible();

    // Verify filter by state
    const stateFilter = page.getByLabel("Filter queue by workflow state");
    await stateFilter.selectOption("Draft ready for review");
    await expect(page.getByText("SYNTH-E-104")).toBeVisible();
  });

  test("Evidence Library supports search, jurisdiction filter, inspection and version diff", async ({ page }) => {
    await page.goto("/evidence-library");

    await expect(page.getByRole("heading", { name: "Evidence Library" })).toBeVisible();
    const accessibilityScanResults = await new AxeBuilder({ page }).analyze();
    expect(accessibilityScanResults.violations).toEqual([]);
    await expect(page.getByText("Total Demonstration Fixtures")).toBeVisible();
    await expect(page.getByText("SYNTH-SRC-014").first()).toBeVisible();
    await expect(page.getByText("SYNTH-SRC-018")).toBeVisible();

    // Test version diff modal
    await page.getByRole("button", { name: /Compare versions/i }).click();
    await expect(page.getByText("SYNTH-SRC-014: Version 1.0 vs Version 1.1 Comparison")).toBeVisible();
    await expect(page.getByText(/Added synthetic jurisdiction tag \(ZZ\)/i)).toBeVisible();
    await page.getByRole("button", { name: /Close comparison/i }).click();
    await expect(page.getByText("SYNTH-SRC-014: Version 1.0 vs Version 1.1 Comparison")).not.toBeVisible();

    // Test source inspection modal
    await page.getByRole("button", { name: /Inspect/i }).first().click();
    await expect(page.getByText(/Source ID:/i)).toBeVisible();
    await page.getByRole("button", { name: /Close details/i }).click();
  });

  test("Rule Packs workspace shows candidate rule kernel specification and blocked execution notice", async ({ page }) => {
    await page.goto("/rule-packs");

    await expect(page.getByRole("heading", { name: "Rule Packs" })).toBeVisible();
    const accessibilityScanResults = await new AxeBuilder({ page }).analyze();
    expect(accessibilityScanResults.violations).toEqual([]);
    await expect(page.getByText(/RP-HTN-001/i).first()).toBeVisible();
    await expect(page.getByText(/Clinical Rule Execution Blocked/i).first()).toBeVisible();
    await expect(page.getByText("Rule Pack Manifest & Parameter Schema")).toBeVisible();
    await expect(page.getByText(/Multi-Clinician Approval Lifecycle/i)).toBeVisible();
    await expect(page.getByText(/Software Tests Only \(18 fixtures\)/i)).toBeVisible();

    // Open logic spec modal
    await page.getByRole("button", { name: /View logic specification/i }).click();
    await expect(page.getByText("Rule Pack Code Specification")).toBeVisible();
    await expect(page.getByText(/Candidate Rule Kernel Interface/i).first()).toBeVisible();
    await page.getByRole("button", { name: /Close specification/i }).click();
  });

  test("Integrations Center displays FHIR R4 endpoints, CDS Hooks, and rejected record queue", async ({ page }) => {
    await page.goto("/integrations");

    await expect(page.getByRole("heading", { name: "Integrations Center" })).toBeVisible();
    const accessibilityScanResults = await new AxeBuilder({ page }).analyze();
    expect(accessibilityScanResults.violations).toEqual([]);
    await expect(page.getByText("FHIR R4 Ingestion Endpoints")).toBeVisible();
    await expect(page.getByText("/api/v1/patient-context/imports/fhir-r4")).toBeVisible();
    await expect(page.getByText("HL7 CDS Hooks 2.0.1 Integration Surface")).toBeVisible();
    await expect(page.getByText("Planned Specification (Not connected)")).toBeVisible();

    // Check rejected records tab
    await page.getByRole("button", { name: /Rejected Records Queue/i }).click();
    await expect(page.getByText("Rejected Ingestion Records & Error Reconciliation")).toBeVisible();
    await expect(page.getByText("ERR-IMP-092")).toBeVisible();
    await expect(page.getByText("DATA_CONFLICT_UNRESOLVED")).toBeVisible();

    // Check service accounts tab (no secrets displayed)
    await page.getByRole("button", { name: /Service Accounts & Scopes/i }).click();
    await expect(page.getByText("Authorized Integration Accounts & Scopes")).toBeVisible();
    await expect(page.getByText(/Credential-handling requirement for a future deployment: secrets must remain server-side/i)).toBeVisible();
  });

  test("Evaluation Console displays registered candidate cases and pending M10 evaluation notice", async ({ page }) => {
    await page.goto("/evaluation");

    await expect(page.getByRole("heading", { name: "Evaluation Console" })).toBeVisible();
    const accessibilityScanResults = await new AxeBuilder({ page }).analyze();
    expect(accessibilityScanResults.violations).toEqual([]);
    await expect(page.getByText("Formal clinical evaluation has not been performed.")).toBeVisible();
    await expect(page.getByText(/M10 is a software security\/evaluation workflow, not clinical validation/i)).toBeVisible();
    await expect(page.getByText("Clinical Accuracy Benchmark")).toBeVisible();
    await expect(page.locator(".ec-metric").filter({ hasText: "Clinical Accuracy Benchmark" })).toContainText("Qualified clinical evaluation has not been performed");
    await expect(page.getByText("SYNTH-CASE-001")).toBeVisible();
    await expect(page.getByText("Prompt-injection attack")).toBeVisible();
  });

  test("Audit & Security Explorer verifies hash-chain and PHI masking toggle", async ({ page }) => {
    await page.goto("/audit-security");

    await expect(page.getByRole("heading", { name: "Audit & Security Explorer" })).toBeVisible();
    const accessibilityScanResults = await new AxeBuilder({ page }).analyze();
    expect(accessibilityScanResults.violations).toEqual([]);
    await expect(page.getByText("Synthetic Audit Fixtures")).toBeVisible();
    await expect(page.getByText("Hash Chain Integrity Check")).toBeVisible();
    await expect(page.getByText("Simulated (Demo)")).toBeVisible();

    // Toggle PHI masking
    const maskButton = page.getByRole("button", { name: /Masked PHI view/i });
    await expect(maskButton).toBeVisible();
    await maskButton.click();
    await expect(page.getByRole("button", { name: /Reveal full identifiers/i })).toBeVisible();
  });

  test("Administration Workspace displays tenant hierarchy, RBAC matrix, and break-glass governance panel", async ({ page }) => {
    await page.goto("/administration");

    await expect(page.getByRole("heading", { name: "Administration" })).toBeVisible();
    const accessibilityScanResults = await new AxeBuilder({ page }).analyze();
    expect(accessibilityScanResults.violations).toEqual([]);
    await expect(page.getByText("Demo Clinic Organization")).toBeVisible();
    await expect(page.getByText("North Clinic")).toBeVisible();

    // Check RBAC tab
    await page.getByRole("button", { name: /Role Matrix & Permissions/i }).click();
    await expect(page.getByText("Role-Based & Attribute-Based Access Control")).toBeVisible();
    await expect(page.getByText("Clinical Safety Reviewer")).toBeVisible();

    // Check Break-Glass tab (read-only governance explanation)
    await page.getByRole("button", { name: /Break-Glass Protocol/i }).click();
    await expect(page.getByText("Emergency Break-Glass Governance Architecture")).toBeVisible();
    await expect(page.getByText("Non-operational reference architecture specification")).toBeVisible();
  });
});
