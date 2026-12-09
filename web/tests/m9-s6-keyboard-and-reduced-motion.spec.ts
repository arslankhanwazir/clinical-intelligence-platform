import { test, expect } from "@playwright/test";

// S6 checks: keyboard operation and reduced motion on every main route.
// A focus indicator counts if the focused element OR one of its two parent boxes
// changes its outline, box-shadow or border colour when it gains focus. The app draws
// the search focus ring on the wrapper (.top-search:focus-within), so the input alone
// is not enough to check.
const ROUTES = [
  "/",
  "/patients",
  "/encounters",
  "/review-queue",
  "/evidence-library",
  "/rule-packs",
  "/integrations",
  "/evaluation",
  "/audit-security",
  "/administration",
];

const NO_TRANSITIONS =
  "*,*::before,*::after{transition:none!important;animation:none!important}";

test.describe("S6 keyboard operation", () => {
  for (const route of ROUTES) {
    test(`keyboard focus moves through visible controls on ${route}`, async ({ page }) => {
      await page.goto(route);
      await expect(page.getByRole("heading", { level: 1 }).first()).toBeVisible();
      // Measure focus styles instantly. This only affects the test page.
      await page.addStyleTag({ content: NO_TRANSITIONS });

      const seen = new Set<string>();
      for (let i = 0; i < 12; i++) {
        await page.keyboard.press("Tab");
        const info = await page.evaluate(() => {
          const el = document.activeElement as HTMLElement | null;
          if (!el || el === document.body) return null;

          const snap = (n: Element) => {
            const s = window.getComputedStyle(n);
            return [s.outlineStyle, s.outlineWidth, s.boxShadow, s.borderColor].join("|");
          };
          const chain: Element[] = [el];
          if (el.parentElement) chain.push(el.parentElement);
          if (el.parentElement?.parentElement) chain.push(el.parentElement.parentElement);

          const focused = chain.map(snap);
          el.blur();
          const blurred = chain.map(snap);
          el.focus();
          const visibleFocus = focused.some((value, index) => value !== blurred[index]);

          const interactive =
            ["A", "BUTTON", "INPUT", "SELECT", "TEXTAREA", "SUMMARY"].includes(el.tagName) ||
            el.hasAttribute("tabindex") ||
            ["button", "link", "tab", "menuitem", "combobox", "switch", "checkbox"].includes(
              el.getAttribute("role") ?? "",
            );
          return {
            key: `${el.tagName}|${el.getAttribute("aria-label") ?? ""}|${(el.textContent ?? "").trim().slice(0, 40)}|${el.getAttribute("href") ?? ""}`,
            interactive,
            visibleFocus,
          };
        });

        expect(info, "Tab must move focus onto an element").not.toBeNull();
        expect(info!.interactive, `focused element is not interactive: ${info!.key}`).toBe(true);
        expect(info!.visibleFocus, `no visible focus indicator on: ${info!.key}`).toBe(true);
        seen.add(info!.key);
      }

      // Focus must actually travel, not get stuck on one element.
      expect(seen.size).toBeGreaterThanOrEqual(5);
    });
  }

  test("Ctrl+K reaches the command search without a mouse", async ({ page }) => {
    await page.goto("/");
    await page.keyboard.press("Control+K");
    const search = page.getByPlaceholder("Search patients, encounters, evidence...");
    await expect(search).toBeVisible();
  });
});

test.describe("S6 reduced motion", () => {
  test.use({ reducedMotion: "reduce" });

  for (const route of ROUTES) {
    test(`content stays usable and nothing loops forever on ${route}`, async ({ page }) => {
      await page.emulateMedia({ reducedMotion: "reduce" });
      await page.goto(route);

      // The page must still render its content.
      await expect(page.getByRole("heading", { level: 1 }).first()).toBeVisible();

      // Let entrance animations settle, then look for animations that never end.
      await page.waitForTimeout(1500);
      const looping = await page.evaluate(() =>
        document
          .getAnimations()
          .filter((a) => {
            const timing = a.effect?.getComputedTiming();
            return a.playState === "running" && timing?.iterations === Infinity;
          })
          .map((a) => {
            const target = (a.effect as KeyframeEffect | null)?.target as HTMLElement | null;
            return target
              ? `${target.tagName.toLowerCase()}.${String(target.className).slice(0, 60)}`
              : "unknown";
          }),
      );

      expect(
        looping,
        `Infinite animations still running with reduced motion enabled: ${looping.join(", ")}`,
      ).toEqual([]);
    });
  }
});
