export type WorkflowState = "Draft ready for review" | "Missing information" | "Evidence check due" | "In progress";

export interface DemoPatient {
  id: string;
  name: string;
  age: number;
  sex: string;
  site: string;
  lastEncounter: string;
  conditions: string[];
  medicines: string[];
  allergies: string[];
  observations: Array<{
    label: string;
    value: string;
    unit: string;
    recordedAt: string;
    source: string;
    state: "Recorded" | "Needs review";
  }>;
  timeline: Array<{
    date: string;
    title: string;
    description: string;
    source: string;
    state: string;
  }>;
}

export interface DemoEncounter {
  id: string;
  patientId: string;
  date: string;
  type: string;
  owner: string;
  state: WorkflowState;
  nextAction: string;
  ageLabel: string;
}

export const demoPatients: DemoPatient[] = [
  {
    id: "SYNTH-P-1042",
    name: "Mira Chen",
    age: 58,
    sex: "Female",
    site: "North Clinic · Demo",
    lastEncounter: "2026-11-28",
    conditions: ["Hypertension · recorded history", "Seasonal allergy · recorded history"],
    medicines: ["Amlodipine 5 mg · sample record", "Cetirizine 10 mg · sample record"],
    allergies: ["Pollen · sample record", "No medication allergy recorded in this fixture"],
    observations: [
      { label: "Blood pressure", value: "128/78", unit: "mmHg", recordedAt: "2026-11-28 09:42", source: "Synthetic observation fixture", state: "Recorded" },
      { label: "Pulse", value: "74", unit: "bpm", recordedAt: "2026-11-28 09:42", source: "Synthetic observation fixture", state: "Recorded" },
      { label: "Weight", value: "68.4", unit: "kg", recordedAt: "2026-11-28 09:40", source: "Synthetic observation fixture", state: "Needs review" }
    ],
    timeline: [
      { date: "2026-11-28", title: "Follow-up encounter opened", description: "A synthetic review workspace was created.", source: "SYNTH-E-104", state: "Draft" },
      { date: "2026-10-14", title: "Observation imported", description: "Blood pressure value added to the synthetic record.", source: "SYNTH-OBS-221", state: "Recorded" },
      { date: "2026-08-06", title: "Medication list reconciled", description: "Sample medicines stored with source and timestamp.", source: "SYNTH-MED-019", state: "Recorded" }
    ]
  },
  {
    id: "SYNTH-P-1077",
    name: "Noah Williams",
    age: 46,
    sex: "Male",
    site: "North Clinic · Demo",
    lastEncounter: "2026-11-27",
    conditions: ["Asthma · recorded history"],
    medicines: ["Salbutamol inhaler · sample record"],
    allergies: ["No allergy details supplied in this fixture"],
    observations: [
      { label: "Pulse", value: "81", unit: "bpm", recordedAt: "2026-11-27 11:18", source: "Synthetic observation fixture", state: "Recorded" },
      { label: "Weight", value: "79.2", unit: "kg", recordedAt: "2026-11-27 11:14", source: "Synthetic observation fixture", state: "Recorded" }
    ],
    timeline: [
      { date: "2026-11-27", title: "Encounter closed in demo data", description: "No clinical conclusion is represented.", source: "SYNTH-E-103", state: "Recorded" },
      { date: "2026-10-02", title: "Medication record updated", description: "A sample medicine entry was added.", source: "SYNTH-MED-015", state: "Recorded" }
    ]
  },
  {
    id: "SYNTH-P-1093",
    name: "Ava Patel",
    age: 32,
    sex: "Female",
    site: "East Clinic · Demo",
    lastEncounter: "2026-11-25",
    conditions: ["Migraine · recorded history"],
    medicines: ["No active medicine listed"],
    allergies: ["No allergy details supplied in this fixture"],
    observations: [
      { label: "Pulse", value: "69", unit: "bpm", recordedAt: "2026-11-25 14:06", source: "Synthetic observation fixture", state: "Recorded" },
      { label: "Height", value: "164", unit: "cm", recordedAt: "2026-11-25 14:05", source: "Synthetic observation fixture", state: "Recorded" }
    ],
    timeline: [
      { date: "2026-11-25", title: "Follow-up note created", description: "A synthetic note awaits human review.", source: "SYNTH-E-101", state: "Draft" }
    ]
  }
];

export const demoEncounters: DemoEncounter[] = [
  { id: "SYNTH-E-104", patientId: "SYNTH-P-1042", date: "2026-11-30", type: "Adult primary-care follow-up", owner: "Dr. Demo Clinician", state: "Draft ready for review", nextAction: "Review evidence-linked draft", ageLabel: "12 min" },
  { id: "SYNTH-E-107", patientId: "SYNTH-P-1077", date: "2026-11-30", type: "Follow-up review", owner: "Unassigned", state: "Missing information", nextAction: "Check missing observation", ageLabel: "34 min" },
  { id: "SYNTH-E-112", patientId: "SYNTH-P-1093", date: "2026-11-30", type: "Evidence review", owner: "Dr. Demo Clinician", state: "Evidence check due", nextAction: "Inspect source freshness", ageLabel: "1 hr" }
];

export const demoEvidence = [
  { id: "SYNTH-SRC-014", title: "Synthetic follow-up reference", publisher: "NORTHSTAR project fixture", version: "1.0", jurisdiction: "ZZ", page: "2", section: "Follow-up workflow", hash: "a4c2…92d1", status: "Approved · demo only", reviewDue: "2027-01-31" },
  { id: "SYNTH-SRC-018", title: "Synthetic documentation note", publisher: "NORTHSTAR project fixture", version: "1.1", jurisdiction: "ZZ", page: "4", section: "Required data fields", hash: "1f7b…4c80", status: "Approved · demo only", reviewDue: "2027-02-14" }
];

export const demoWorkflowSteps = [
  { number: "01", title: "Read patient record", detail: "Synthetic facts and source timestamps", state: "Complete" },
  { number: "02", title: "Check data quality", detail: "One required item is missing", state: "Needs review" },
  { number: "03", title: "Apply approved rules", detail: "No active clinical rule pack is supplied", state: "Not run" },
  { number: "04", title: "Retrieve evidence", detail: "Two synthetic source references attached", state: "Complete" },
  { number: "05", title: "Prepare draft", detail: "Draft is illustrative and not a care instruction", state: "Demo draft" }
] as const;

export const demoAuditRows = [
  { time: "09:42:18", actor: "demo.clinician", action: "Opened synthetic encounter", resource: "SYNTH-E-104", result: "Demo event" },
  { time: "09:41:52", actor: "demo.system", action: "Loaded synthetic evidence fixture", resource: "SYNTH-SRC-014", result: "Demo event" },
  { time: "09:40:10", actor: "demo.clinician", action: "Viewed patient timeline", resource: "SYNTH-P-1042", result: "Demo event" }
];
