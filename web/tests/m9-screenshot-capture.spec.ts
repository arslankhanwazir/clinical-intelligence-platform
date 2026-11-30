import { test } from "@playwright/test";
import path from "path";

const viewports = [
  { name: "desktop-1440", width: 1440, height: 900 },
  { name: "laptop-1024", width: 1024, height: 768 },
  { name: "tablet-768", width: 768, height: 1024 },
  { name: "mobile-390", width: 390, height: 844 }
];

test.describe("M9 Visual Blueprint Screenshot Verification", () => {
  for (const vp of viewports) {
    test(`capture screenshots at ${vp.name} (${vp.width}x${vp.height})`, async ({ page }) => {
      await page.setViewportSize({ width: vp.width, height: vp.height });

      // 1. Command Center
      await page.goto("/");
      await page.waitForLoadState("networkidle");
      await page.screenshot({
        path: path.join(process.cwd(), "screenshots", `command-center-${vp.name}.png`),
        fullPage: false
      });

      // 2. Patient Profile
      await page.goto("/patients/SYNTH-P-1042");
      await page.waitForLoadState("networkidle");
      await page.screenshot({
        path: path.join(process.cwd(), "screenshots", `patient-profile-${vp.name}.png`),
        fullPage: false
      });

      // 3. Three-Column Encounter Workspace
      await page.goto("/encounters/SYNTH-E-104");
      await page.waitForLoadState("networkidle");
      await page.screenshot({
        path: path.join(process.cwd(), "screenshots", `encounter-workspace-${vp.name}.png`),
        fullPage: false
      });
    });
  }
});
