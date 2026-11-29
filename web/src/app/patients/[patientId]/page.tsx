import { notFound } from "next/navigation";
import { PatientProfile } from "@/components/patient-profile";
import { demoPatients } from "@/lib/demo-data";

export default async function PatientProfilePage({
  params
}: {
  params: Promise<{ patientId: string }>;
}) {
  const { patientId } = await params;
  if (!demoPatients.some((patient) => patient.id === patientId)) notFound();
  return <PatientProfile patientId={patientId} />;
}
