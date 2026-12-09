"use client";

import { EncounterWorkspace } from "@/components/encounter-workspace";
import { useSessionAuth } from "@/lib/session-context";

// Passes the in-memory clinician session (if any) into the encounter workspace.
export function EncounterSession({ encounterId }: { encounterId: string }) {
  const { auth } = useSessionAuth();
  return <EncounterWorkspace encounterId={encounterId} auth={auth ?? undefined} />;
}
