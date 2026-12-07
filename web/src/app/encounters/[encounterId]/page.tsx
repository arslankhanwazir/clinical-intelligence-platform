import { notFound } from "next/navigation";
import { EncounterSession } from "@/components/encounter-session";
import { demoEncounters } from "@/lib/demo-data";

export default async function EncounterDetailPage({
  params
}: {
  params: Promise<{ encounterId: string }>;
}) {
  const { encounterId } = await params;
  if (!demoEncounters.some((item) => item.id === encounterId)) notFound();
  return <EncounterSession encounterId={encounterId} />;
}
