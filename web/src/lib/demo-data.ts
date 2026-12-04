export type WorkflowState =
  | "Draft ready for review"
  | "Missing information"
  | "Evidence check due"
  | "In progress"
  | "Review complete";

export interface ObservationRecord {
  label: string;
  value: string;
  unit: string;
  recordedAt: string;
  source: string;
  state: "Recorded" | "Needs review" | "Stale" | "Conflicted";
  factId?: string;
}

export interface TimelineEvent {
  date: string;
  title: string;
  description: string;
  source: string;
  state: string;
}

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
  observations: ObservationRecord[];
  timeline: TimelineEvent[];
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
    conditions: [
      "Essential primary hypertension · recorded history",
      "Seasonal allergic rhinitis · recorded history"
    ],
    medicines: [
      "Amlodipine 5 mg daily · sample record",
      "Cetirizine 10 mg as needed · sample record"
    ],
    allergies: [
      "Pollen extract · sample record",
      "No active medication allergy recorded in this fixture"
    ],
    observations: [
      {
        label: "Blood pressure",
        value: "152/94",
        unit: "mmHg",
        recordedAt: "2026-11-28 09:42",
        source: "SYNTH-SRC-OBS-01",
        state: "Recorded",
        factId: "bp_reading"
      },
      {
        label: "Pulse",
        value: "74",
        unit: "bpm",
        recordedAt: "2026-11-28 09:42",
        source: "SYNTH-SRC-OBS-02",
        state: "Recorded",
        factId: "pulse_reading"
      },
      {
        label: "Body weight",
        value: "68.4",
        unit: "kg",
        recordedAt: "2026-11-28 09:40",
        source: "SYNTH-SRC-OBS-03",
        state: "Needs review",
        factId: "weight_reading"
      },
      {
        label: "Serum creatinine",
        value: "Not recorded",
        unit: "",
        recordedAt: "Missing",
        source: "Synthetic input gate",
        state: "Needs review",
        factId: "serum_creatinine"
      }
    ],
    timeline: [
      {
        date: "2026-11-28",
        title: "Follow-up encounter opened",
        description: "A synthetic follow-up review workspace was created with vital signs recorded.",
        source: "SYNTH-E-104",
        state: "Draft"
      },
      {
        date: "2026-10-14",
        title: "Observation imported",
        description: "Blood pressure value (148/92 mmHg) added to synthetic context.",
        source: "SYNTH-OBS-221",
        state: "Recorded"
      },
      {
        date: "2026-08-06",
        title: "Medication list reconciled",
        description: "Sample monotherapy record (Amlodipine 5 mg) stored with source timestamp.",
        source: "SYNTH-MED-019",
        state: "Recorded"
      }
    ]
  },
  {
    id: "SYNTH-P-1077",
    name: "Noah Williams",
    age: 46,
    sex: "Male",
    site: "North Clinic · Demo",
    lastEncounter: "2026-11-27",
    conditions: ["Mild intermittent asthma · recorded history"],
    medicines: ["Salbutamol inhaler 100 mcg as needed · sample record"],
    allergies: ["No allergy details supplied in this fixture"],
    observations: [
      {
        label: "Blood pressure",
        value: "136/84",
        unit: "mmHg",
        recordedAt: "2026-11-27 11:18",
        source: "SYNTH-SRC-OBS-11",
        state: "Recorded",
        factId: "bp_reading"
      },
      {
        label: "Pulse",
        value: "81",
        unit: "bpm",
        recordedAt: "2026-11-27 11:18",
        source: "SYNTH-SRC-OBS-12",
        state: "Recorded",
        factId: "pulse_reading"
      },
      {
        label: "Peak flow",
        value: "Missing",
        unit: "L/min",
        recordedAt: "Missing",
        source: "Synthetic input gate",
        state: "Needs review",
        factId: "peak_flow"
      }
    ],
    timeline: [
      {
        date: "2026-11-27",
        title: "Encounter registered",
        description: "A routine checkup was recorded with missing respiratory baseline.",
        source: "SYNTH-E-107",
        state: "Needs review"
      },
      {
        date: "2026-10-02",
        title: "Medication record updated",
        description: "Inhaler prescription renewed in synthetic demonstration records.",
        source: "SYNTH-MED-015",
        state: "Recorded"
      }
    ]
  },
  {
    id: "SYNTH-P-1093",
    name: "Ava Patel",
    age: 32,
    sex: "Female",
    site: "East Clinic · Demo",
    lastEncounter: "2026-11-25",
    conditions: ["Migraine with aura · recorded history"],
    medicines: ["No active cardiovascular medicine listed"],
    allergies: ["Penicillin · self-reported allergy in fixture"],
    observations: [
      {
        label: "Blood pressure",
        value: "118/76",
        unit: "mmHg",
        recordedAt: "2026-11-25 14:06",
        source: "SYNTH-SRC-OBS-21",
        state: "Recorded",
        factId: "bp_reading"
      },
      {
        label: "Pulse",
        value: "69",
        unit: "bpm",
        recordedAt: "2026-11-25 14:06",
        source: "SYNTH-SRC-OBS-22",
        state: "Recorded",
        factId: "pulse_reading"
      },
      {
        label: "Height",
        value: "164",
        unit: "cm",
        recordedAt: "2026-11-25 14:05",
        source: "SYNTH-SRC-OBS-23",
        state: "Recorded",
        factId: "height_reading"
      }
    ],
    timeline: [
      {
        date: "2026-11-25",
        title: "Consultation note created",
        description: "Evidence review pending for migraine follow-up protocol guidelines.",
        source: "SYNTH-E-112",
        state: "In review"
      }
    ]
  },
  {
    id: "SYNTH-P-1105",
    name: "Tariq Mahmood",
    age: 64,
    sex: "Male",
    site: "Central Clinic · Demo",
    lastEncounter: "2026-11-29",
    conditions: [
      "Stage 1 hypertension · recorded history",
      "Type 2 diabetes mellitus · under evaluation"
    ],
    medicines: [
      "Lisinopril 10 mg daily · sample record",
      "Metformin 500 mg twice daily · sample record"
    ],
    allergies: ["Sulfa drugs · sample record"],
    observations: [
      {
        label: "Blood pressure",
        value: "144/88",
        unit: "mmHg",
        recordedAt: "2026-11-29 16:30",
        source: "SYNTH-SRC-OBS-31",
        state: "Recorded",
        factId: "bp_reading"
      },
      {
        label: "Fasting glucose",
        value: "142 vs 98 (conflict)",
        unit: "mg/dL",
        recordedAt: "2026-11-29 08:15",
        source: "Conflicting lab feeds (synthetic)",
        state: "Conflicted",
        factId: "fasting_glucose"
      },
      {
        label: "HbA1c",
        value: "7.4",
        unit: "%",
        recordedAt: "2026-10-10",
        source: "SYNTH-SRC-OBS-33",
        state: "Stale",
        factId: "hba1c"
      }
    ],
    timeline: [
      {
        date: "2026-11-29",
        title: "Conflicting lab values flagged",
        description: "Two differing fasting glucose values were ingested on the same date. Requires clinician reconciliation.",
        source: "SYNTH-E-115",
        state: "Conflicted"
      },
      {
        date: "2026-09-12",
        title: "Routine visit",
        description: "Initial ACE inhibitor titration recorded.",
        source: "SYNTH-E-098",
        state: "Recorded"
      }
    ]
  }
];

export const demoEncounters: DemoEncounter[] = [
  {
    id: "SYNTH-E-104",
    patientId: "SYNTH-P-1042",
    date: "2026-11-30",
    type: "Adult primary-care follow-up",
    owner: "Dr. Demo Clinician",
    state: "Draft ready for review",
    nextAction: "Review evidence-linked draft & missing fields",
    ageLabel: "12 min ago"
  },
  {
    id: "SYNTH-E-107",
    patientId: "SYNTH-P-1077",
    date: "2026-11-30",
    type: "Follow-up review",
    owner: "Dr. Sarah Khan",
    state: "Missing information",
    nextAction: "Check missing observation & data quality",
    ageLabel: "34 min ago"
  },
  {
    id: "SYNTH-E-112",
    patientId: "SYNTH-P-1093",
    date: "2026-11-30",
    type: "Evidence review",
    owner: "Dr. Demo Clinician",
    state: "Evidence check due",
    nextAction: "Inspect guideline source freshness & expiry",
    ageLabel: "1 hr ago"
  },
  {
    id: "SYNTH-E-115",
    patientId: "SYNTH-P-1105",
    date: "2026-11-30",
    type: "Complex chronic follow-up",
    owner: "Dr. Bilal Ahmed",
    state: "Missing information",
    nextAction: "Resolve conflicting fasting glucose values",
    ageLabel: "2 hr ago"
  }
];

export const demoEvidence = [
  {
    id: "SYNTH-SRC-014",
    title: "Synthetic Adult Primary-Care Hypertension Follow-up Protocol",
    publisher: "NORTHSTAR Project Synthetic Guidelines",
    version: "1.0",
    jurisdiction: "ZZ",
    page: "2",
    section: "Section 2.1 · Blood Pressure Thresholds",
    hash: "a4c28f993d08e1c678a946b281f9a0367b14c3e8027d14e304918e69882292d1",
    status: "Approved · demo only",
    reviewDue: "2027-01-31"
  },
  {
    id: "SYNTH-SRC-018",
    title: "Synthetic Documentation & Data Quality Standards",
    publisher: "NORTHSTAR Project Synthetic Guidelines",
    version: "1.1",
    jurisdiction: "ZZ",
    page: "4",
    section: "Section 1.4 · Required Data Fields & Gating",
    hash: "1f7b82c34d09a1e567b845c290e1a6245d12e3f6018d12e304819d6788114c80",
    status: "Approved · demo only",
    reviewDue: "2027-02-14"
  }
];

export const demoWorkflowSteps = [
  { number: "01", title: "Read patient record", detail: "Synthetic facts, timestamps, units", state: "Complete" },
  { number: "02", title: "Check data quality", detail: "Gating identifies missing/conflicted facts", state: "Needs review" },
  { number: "03", title: "Apply approved rules", detail: "Deterministic rule pack RP-HTN-001 (unapproved draft)", state: "Rule engine draft" },
  { number: "04", title: "Retrieve evidence", detail: "2 citations matched from SYNTH-SRC-014", state: "Complete" },
  { number: "05", title: "Prepare draft", detail: "Canonical M8 schema draft with citations and verifier", state: "Draft prepared" }
] as const;

export const demoAuditRows = [
  { time: "09:42:18", actor: "demo.clinician", action: "Opened synthetic encounter", resource: "SYNTH-E-104", result: "Demo event" },
  { time: "09:41:52", actor: "system.verifier", action: "Validated draft citations and facts", resource: "SYNTH-CASE-001", result: "Passed" },
  { time: "09:40:10", actor: "demo.clinician", action: "Viewed patient timeline", resource: "SYNTH-P-1042", result: "Demo event" },
  { time: "09:35:04", actor: "auth.system", action: "Tenant session authenticated", resource: "Demo Clinic", result: "Success" }
];
