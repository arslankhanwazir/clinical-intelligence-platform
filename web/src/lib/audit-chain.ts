import type { AuditEventItem } from "@/lib/api-client";

// Linkage check on the displayed newest-first window of events (GET /api/v1/audit/events returns
// occurred_at DESC with a limit parameter, so the oldest row in the window is not guaranteed to be
// the genesis event): for i > 0, events[i].event_hash must equal events[i - 1].previous_hash.
// Because the endpoint returns a limited window, the genesis check (/^0+$/) is skipped ("window only").
// This compares stored hash strings only; it does not recompute SHA-256 over event contents.
export interface AuditWindowLinkage {
  adjacentLinksOk: boolean[];
  blockOk: boolean[];
  linksOk: number;
  linksTotal: number;
  allLinksValid: boolean;
  windowOnly: true;
}

export function checkNewestFirstAuditWindow(events: readonly AuditEventItem[]): AuditWindowLinkage {
  const adjacentLinksOk: boolean[] = [];
  for (let i = 1; i < events.length; i++) {
    adjacentLinksOk.push(events[i].event_hash === events[i - 1].previous_hash);
  }
  const blockOk = events.map((_, i) => {
    if (events.length <= 1) return true;
    if (i === 0) return adjacentLinksOk[0];
    if (i === events.length - 1) return adjacentLinksOk[i - 1];
    return adjacentLinksOk[i - 1] && adjacentLinksOk[i];
  });
  const linksOk = adjacentLinksOk.filter(Boolean).length;
  const linksTotal = adjacentLinksOk.length;
  return {
    adjacentLinksOk,
    blockOk,
    linksOk,
    linksTotal,
    allLinksValid: linksOk === linksTotal,
    windowOnly: true,
  };
}
