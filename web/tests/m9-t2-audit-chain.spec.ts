import { test, expect } from "@playwright/test";
import type { AuditEventItem } from "../src/lib/api-client";
import { checkNewestFirstAuditWindow } from "../src/lib/audit-chain";

function makeNewestFirstFixture(tamperPreviousHash = false): AuditEventItem[] {
  return [
    {
      id: 3,
      occurred_at: "2026-12-09T10:02:00Z",
      actor_sub: "clinician@demo.clinic",
      action: "ai.draft.finalised",
      resource_type: "ai_draft_finalisation",
      resource_id: "run-3",
      outcome: "finalised",
      correlation_id: "corr-3",
      previous_hash: tamperPreviousHash ? "f".repeat(64) : "hash-event-2",
      event_hash: "hash-event-3",
    },
    {
      id: 2,
      occurred_at: "2026-12-09T10:01:00Z",
      actor_sub: "clinician@demo.clinic",
      action: "ai.draft.reviewed",
      resource_type: "ai_draft_review",
      resource_id: "run-2",
      outcome: "accepted",
      correlation_id: "corr-2",
      previous_hash: "hash-event-1",
      event_hash: "hash-event-2",
    },
    {
      id: 1,
      occurred_at: "2026-12-09T10:00:00Z",
      actor_sub: "clinician@demo.clinic",
      action: "ai.draft.generated",
      resource_type: "ai_synthesis_draft",
      resource_id: "run-1",
      outcome: "draft",
      correlation_id: "corr-1",
      // Non-zero previous_hash simulates a mid-chain window (oldest row in window is not genesis).
      previous_hash: "hash-event-0-earlier",
      event_hash: "hash-event-1",
    },
  ];
}

test.describe("T2 audit-explorer newest-first chain linkage", () => {
  test("passes on a 3-event newest-first window without requiring genesis zeros", () => {
    const result = checkNewestFirstAuditWindow(makeNewestFirstFixture(false));
    expect(result.windowOnly).toBe(true);
    expect(result.linksTotal).toBe(2);
    expect(result.linksOk).toBe(2);
    expect(result.allLinksValid).toBe(true);
    expect(result.adjacentLinksOk).toEqual([true, true]);
    expect(result.blockOk).toEqual([true, true, true]);
  });

  test("detects a broken link when previous_hash is tampered", () => {
    const result = checkNewestFirstAuditWindow(makeNewestFirstFixture(true));
    expect(result.linksTotal).toBe(2);
    expect(result.linksOk).toBe(1);
    expect(result.allLinksValid).toBe(false);
    expect(result.adjacentLinksOk).toEqual([false, true]);
    expect(result.blockOk).toEqual([false, false, true]);
  });

  test("renders newest-first strip matching table order and window-only stored-hash wording", async ({
    page,
  }) => {
    await page.goto("/audit-security");
    await expect(page.getByText(/window only/i).first()).toBeVisible();
    await expect(page.getByText(/3 of 3/)).toBeVisible();
    await expect(page.getByText(/does not recompute SHA-256/i)).toBeVisible();

    const stripSeqs = await page.locator(".au-block-seq").allTextContents();
    expect(stripSeqs).toEqual(["#104", "#103", "#102", "#101"]);
    await expect(page.locator(".au-block.is-bad, .au-link.is-bad")).toHaveCount(0);
  });
});
