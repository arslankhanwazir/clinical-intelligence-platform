import { test, expect } from "@playwright/test";

// E2: simulated actions must show an in-page notice, never a browser alert().
test.describe("M9 inline notices (no browser dialogs)", () => {
  test("audit verify shows an in-page demonstration notice instead of a dialog", async ({ page }) => {
    let dialogs = 0;
    page.on("dialog", async (dialog) => {
      dialogs += 1;
      await dialog.dismiss();
    });
    await page.goto("/audit-security");
    await page.getByRole("button", { name: /Verify hash chain/i }).click();
    await expect(page.getByRole("status").filter({ hasText: "Demonstration notice" })).toBeVisible();
    expect(dialogs).toBe(0);
  });
});
