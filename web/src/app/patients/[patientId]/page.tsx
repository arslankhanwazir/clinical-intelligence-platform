import { notFound } from "next/navigation";
import { PatientProfile } from "@/components/patient-profile";
import { demoPatients } from "@/lib/demo-data";

const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export default async function PatientProfilePage({
  params
}: {
  params: Promise<{ patientId: string }>;
}) {
  const { patientId } = await params;
  if (!demoPatients.some((patient) => patient.id === patientId) && !UUID_PATTERN.test(patientId)) {
    notFound();
  }
  return <PatientProfile patientId={patientId} />;
}
