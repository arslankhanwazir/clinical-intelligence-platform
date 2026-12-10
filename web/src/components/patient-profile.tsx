"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle, ArrowLeft, ArrowRight, CalendarClock, Clock3,
  FileText, HeartPulse, Info, Pill, PlusCircle, ShieldAlert,
  ShieldCheck, UserCheck
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import {
  fetchPatient,
  fetchPatientTimeline,
  isApiConfigured,
  type LivePatientContext,
  type LivePatientTimeline,
  type PatientTimelineItem
} from "@/lib/api-client";
import { demoEncounters, demoPatients } from "@/lib/demo-data";
import { useSessionAuth } from "@/lib/session-context";
import { formatDate, initials } from "@/lib/utils";

function extractCodeText(resourceData: Record<string, unknown>, key = "code"): string | null {
  const node = resourceData[key];
  if (typeof node === "string" && node.trim()) return node.trim();
  if (node && typeof node === "object") {
    const obj = node as { text?: unknown; coding?: Array<{ display?: unknown; code?: unknown }> };
    if (typeof obj.text === "string" && obj.text.trim()) return obj.text.trim();
    const first = obj.coding?.[0];
    if (first) {
      if (typeof first.display === "string" && first.display.trim()) return first.display.trim();
      if (typeof first.code === "string" && first.code.trim()) return first.code.trim();
    }
  }
  return null;
}

function extractPatientName(patient: LivePatientContext): string {
  const rawName = patient.resource_data?.name;
  if (typeof rawName === "string" && rawName.trim()) return rawName.trim();
  if (Array.isArray(rawName) && rawName.length > 0) {
    const first = rawName[0] as { text?: unknown; given?: unknown; family?: unknown };
    if (typeof first?.text === "string" && first.text.trim()) return first.text.trim();
    const given = Array.isArray(first?.given) ? first.given.filter((g) => typeof g === "string").join(" ") : "";
    const family = typeof first?.family === "string" ? first.family : "";
    const full = `${given} ${family}`.trim();
    if (full) return full;
  }
  return `Patient ${patient.patient_id.slice(0, 8)}`;
}

function extractAgeLabel(resourceData: Record<string, unknown>): string {
  const birthDate = resourceData.birthDate;
  if (typeof birthDate === "string" && /^\d{4}-\d{2}-\d{2}/.test(birthDate)) {
    const dob = new Date(birthDate);
    if (!Number.isNaN(dob.getTime())) {
      const years = Math.max(0, new Date().getUTCFullYear() - dob.getUTCFullYear());
      return `${years} years (DOB ${birthDate.slice(0, 10)})`;
    }
  }
  return "Not recorded";
}

function extractGenderLabel(resourceData: Record<string, unknown>): string {
  const gender = resourceData.gender;
  if (typeof gender === "string" && gender.trim()) {
    const clean = gender.trim();
    return clean.charAt(0).toUpperCase() + clean.slice(1);
  }
  return "Unspecified";
}

function extractSiteLabel(patient: LivePatientContext): string {
  const org = patient.resource_data?.managingOrganization as { display?: unknown } | undefined;
  if (org && typeof org.display === "string" && org.display.trim()) return org.display.trim();
  return patient.source_system || "Authorized tenant source";
}

function formatTimelineEvent(item: PatientTimelineItem): {
  title: string;
  date: string;
  description: string;
  source: string;
  state: string;
} {
  const data = item.resource_data ?? {};
  const label =
    extractCodeText(data, "code") ??
    extractCodeText(data, "medicationCodeableConcept") ??
    extractCodeText(data, "type") ??
    (typeof data.title === "string" ? data.title : null);
  const vq = data.valueQuantity as { value?: unknown; unit?: unknown } | undefined;
  const valStr =
    vq && vq.value !== undefined
      ? `${String(vq.value)}${vq.unit ? ` ${String(vq.unit)}` : ""}`
      : typeof data.valueString === "string"
        ? data.valueString
        : typeof data.status === "string"
          ? `Status: ${data.status}`
          : "Imported FHIR record";
  return {
    title: label ? `${item.resource_type}: ${label}` : item.resource_type,
    date: item.effective_time ?? item.provenance?.received_at ?? "Timestamp unavailable",
    description: valStr,
    source: item.provenance?.source_system
      ? `${item.provenance.source_system} · ${item.source_record_id}`
      : item.source_record_id,
    state: "Live record"
  };
}

export function PatientProfile({ patientId }: { patientId: string }) {
  const { auth } = useSessionAuth();
  const demoPatient = demoPatients.find((item) => item.id === patientId);
  const relatedEncounters = demoEncounters.filter((e) => e.patientId === patientId);

  const [livePatient, setLivePatient] = useState<LivePatientContext | null>(null);
  const [liveTimeline, setLiveTimeline] = useState<LivePatientTimeline | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const isLiveSession = Boolean(auth && isApiConfigured());

  const loadLiveProfile = useCallback(async () => {
    if (!auth || !isApiConfigured()) {
      setLivePatient(null);
      setLiveTimeline(null);
      setError(null);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const [patientRes, timelineRes] = await Promise.all([
        fetchPatient(auth, patientId),
        fetchPatientTimeline(auth, patientId)
      ]);
      setLivePatient(patientRes.data);
      setLiveTimeline(timelineRes.data);
    } catch (err) {
      setLivePatient(null);
      setLiveTimeline(null);
      setError(err instanceof Error ? err.message : "Failed to load live patient context");
    } finally {
      setLoading(false);
    }
  }, [auth, patientId]);

  useEffect(() => {
    void loadLiveProfile();
  }, [loadLiveProfile]);

  if (isLiveSession) {
    if (loading) {
      return (
        <div className="panel p-8 text-center max-w-lg mx-auto mt-10">
          <div className="mx-auto mb-3 h-6 w-6 animate-spin rounded-full border-2 border-accent border-t-transparent" />
          <div className="text-xs font-bold text-ink">Loading authorized patient context &amp; timeline...</div>
        </div>
      );
    }

    if (error || !livePatient) {
      return (
        <div role="alert" className="panel mx-auto mt-10 max-w-lg border border-rose-300 bg-rose-50/90 p-6 text-rose-950">
          <div className="flex items-center gap-2 text-sm font-extrabold">
            <ShieldAlert size={18} />
            Live API request failed
          </div>
          <p className="mt-2 text-xs leading-relaxed">
            {error ?? `Patient ${patientId} could not be retrieved from the live API.`}
          </p>
          <div className="mt-4 flex flex-wrap items-center gap-2">
            <button type="button" className="button button-primary !text-xs" onClick={() => void loadLiveProfile()}>
              Retry
            </button>
            <Link href="/patients" className="button button-secondary !text-xs">
              <ArrowLeft size={14} /> Return to patient directory
            </Link>
          </div>
        </div>
      );
    }

    const displayName = extractPatientName(livePatient);
    const ageLabel = extractAgeLabel(livePatient.resource_data);
    const sexLabel = extractGenderLabel(livePatient.resource_data);
    const siteLabel = extractSiteLabel(livePatient);
    const items = liveTimeline?.items ?? [];
    const conditions = items
      .filter((i) => i.resource_type === "Condition")
      .map((i) => extractCodeText(i.resource_data, "code") ?? i.resource_id);
    const medicines = items
      .filter((i) => i.resource_type === "MedicationStatement")
      .map(
        (i) =>
          extractCodeText(i.resource_data, "medicationCodeableConcept") ??
          (typeof i.resource_data.medication === "string" ? i.resource_data.medication : i.resource_id)
      );
    const allergies = items
      .filter((i) => i.resource_type === "AllergyIntolerance")
      .map((i) => extractCodeText(i.resource_data, "code") ?? i.resource_id);
    const observations = items
      .filter((i) => i.resource_type === "Observation")
      .map((i) => {
        const vq = i.resource_data.valueQuantity as { value?: unknown; unit?: unknown } | undefined;
        return {
          key: i.resource_id,
          label: extractCodeText(i.resource_data, "code") ?? "Observation",
          value: vq?.value !== undefined ? String(vq.value) : String(i.resource_data.valueString ?? "Recorded"),
          unit: vq?.unit ? String(vq.unit) : "",
          recordedAt: i.effective_time ?? i.provenance?.received_at ?? "Unknown",
          source: i.provenance?.source_system ?? i.source_record_id,
          state: livePatient.data_quality.length > 0 ? "Needs review" : "Recorded"
        };
      });
    const timelineEvents = items.map(formatTimelineEvent);
    const lastActivity = timelineEvents[0]?.date ?? livePatient.provenance.received_at ?? "Unknown";

    return (
      <>
        <PageHeading
          eyebrow="Patient workspace · longitudinal timeline"
          title={displayName}
          description={`Authorized patient context · ${livePatient.patient_id} · ${ageLabel} · ${sexLabel} · ${siteLabel}`}
          action={
            <Link href="/patients" className="button button-secondary">
              <ArrowLeft size={14} /> Patient list
            </Link>
          }
        />

        <div className="sx-profile-grid grid grid-cols-1 gap-5 xl:grid-cols-[1fr_1.85fr]">
          <div className="space-y-5">
            <section className="panel sx-identity" aria-labelledby="patient-identity-heading">
              <div className="panel-body !pt-5">
                <div className="flex items-center gap-3.5">
                  <div className="sx-avatar-xl">{initials(displayName)}</div>
                  <div>
                    <h2 id="patient-identity-heading" className="text-base font-extrabold text-ink">{displayName}</h2>
                    <div className="font-mono text-xs text-muted">{livePatient.patient_id}</div>
                    <div className="mt-1 flex flex-wrap items-center gap-2">
                      <StatusPill tone="success">Live API</StatusPill>
                      <StatusPill tone="neutral">Tenant: {auth?.tenantId}</StatusPill>
                    </div>
                  </div>
                </div>

                <div className="mt-5 grid grid-cols-2 gap-3">
                  <div className="rounded-lg bg-slate-50 p-3">
                    <div className="data-label">Age / DOB</div>
                    <div className="data-value mt-1">{ageLabel}</div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-3">
                    <div className="data-label">Sex</div>
                    <div className="data-value mt-1">{sexLabel}</div>
                  </div>
                  <div className="col-span-2 rounded-lg bg-slate-50 p-3">
                    <div className="data-label">Source System</div>
                    <div className="data-value mt-1">{siteLabel}</div>
                  </div>
                </div>

                <div className="mt-4 flex items-center gap-2 text-[10px] text-muted">
                  <CalendarClock size={13} /> Last activity recorded on {lastActivity}
                </div>
              </div>
            </section>

            <section className="panel" aria-labelledby="conditions-heading">
              <div className="panel-header">
                <div>
                  <h3 id="conditions-heading" className="panel-title">Recorded Conditions</h3>
                  <p className="panel-subtitle">Source-attributed diagnosis labels</p>
                </div>
                <HeartPulse size={16} className="text-muted" />
              </div>
              <div className="panel-body space-y-2">
                {conditions.length > 0 ? (
                  conditions.map((item, idx) => (
                    <div key={`${item}-${idx}`} className="rounded-lg border border-slate-100 bg-white px-3 py-2 text-xs font-semibold text-ink">
                      {item}
                    </div>
                  ))
                ) : (
                  <div className="text-xs text-muted">No recorded conditions in live timeline.</div>
                )}
              </div>
            </section>

            <section className="panel" aria-labelledby="meds-allergies-heading">
              <div className="panel-header">
                <h3 id="meds-allergies-heading" className="panel-title">Medicines &amp; Allergies</h3>
                <Pill size={16} className="text-muted" />
              </div>
              <div className="panel-body space-y-3">
                <div>
                  <span className="data-label">Active Medicines</span>
                  <div className="mt-1.5 space-y-1.5">
                    {medicines.length > 0 ? (
                      medicines.map((item, idx) => (
                        <div key={`${item}-${idx}`} className="rounded-md bg-slate-50 p-2 text-xs font-medium text-ink">{item}</div>
                      ))
                    ) : (
                      <div className="text-xs text-muted">None recorded in live timeline.</div>
                    )}
                  </div>
                </div>
                <div className="divider" />
                <div>
                  <span className="data-label">Documented Allergies</span>
                  <div className="mt-1.5 space-y-1.5">
                    {allergies.length > 0 ? (
                      allergies.map((item, idx) => (
                        <div key={`${item}-${idx}`} className="rounded-md bg-slate-50 p-2 text-xs font-medium text-ink">{item}</div>
                      ))
                    ) : (
                      <div className="text-xs text-muted">None recorded in live timeline.</div>
                    )}
                  </div>
                </div>
              </div>
            </section>
          </div>

          <div className="space-y-5">
            <section className="panel sx-obs" aria-labelledby="observations-heading">
              <div className="panel-header">
                <div>
                  <h3 id="observations-heading" className="panel-title">Clinical Observations</h3>
                  <p className="panel-subtitle">Observation value, timestamp, source provenance &amp; quality state</p>
                </div>
                <StatusPill tone="success">Source-attributed</StatusPill>
              </div>
              <div className="table-wrap">
                <table className="data-table" aria-label="Clinical observations table">
                  <thead>
                    <tr>
                      <th>Observation</th>
                      <th>Value &amp; Unit</th>
                      <th>Recorded At</th>
                      <th>Source Attribution</th>
                      <th>Quality State</th>
                    </tr>
                  </thead>
                  <tbody>
                    {observations.length > 0 ? (
                      observations.map((item) => (
                        <tr key={item.key}>
                          <td className="font-bold text-ink">{item.label}</td>
                          <td>
                            <span className="font-extrabold tabular-nums text-ink">{item.value}</span>{" "}
                            {item.unit ? <span className="text-[10px] font-semibold text-muted">{item.unit}</span> : null}
                          </td>
                          <td className="text-[10px]">{item.recordedAt}</td>
                          <td className="font-mono text-[10px] text-muted">{item.source}</td>
                          <td>
                            <StatusPill tone={item.state === "Recorded" ? "success" : "warning"}>{item.state}</StatusPill>
                          </td>
                        </tr>
                      ))
                    ) : (
                      <tr>
                        <td colSpan={5} className="text-center text-xs text-muted">No observations returned in live timeline.</td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
              {livePatient.data_quality.length > 0 ? (
                <div className="border-t border-slate-100 px-5 pb-4 pt-3 text-[10px] text-amber-900">
                  Data quality flags ({livePatient.data_quality.length}): {livePatient.data_quality.map((f) => `${f.code} (${f.reason})`).join("; ")}
                </div>
              ) : null}
            </section>

            <section className="panel sx-timeline" aria-labelledby="longitudinal-timeline-heading">
              <div className="panel-header">
                <div>
                  <h3 id="longitudinal-timeline-heading" className="panel-title">Longitudinal Clinical Timeline</h3>
                  <p className="panel-subtitle">Chronological event stream from GET /api/v1/patient-context/patients/{"{id}"}/timeline</p>
                </div>
                <FileText size={16} className="text-muted" />
              </div>
              <div className="panel-body space-y-5 pt-3">
                {timelineEvents.length > 0 ? (
                  timelineEvents.map((event, idx) => (
                    <div key={`${event.source}-${idx}`} className="timeline-line">
                      <span className="timeline-dot" />
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="text-xs font-extrabold text-ink">{event.title}</div>
                        <span className="text-[10px] text-muted">{event.date}</span>
                      </div>
                      <p className="mb-1 mt-1 text-[11px] leading-relaxed text-muted">{event.description}</p>
                      <div className="flex items-center gap-2 text-[10px]">
                        <span className="font-mono font-semibold text-[#315fc6]">{event.source}</span>
                        <span className="text-slate-300">·</span>
                        <StatusPill tone="success">{event.state}</StatusPill>
                      </div>
                    </div>
                  ))
                ) : (
                  <div className="text-xs text-muted">No timeline items recorded for this patient.</div>
                )}
              </div>
            </section>
          </div>
        </div>
      </>
    );
  }

  const patient = demoPatient;

  if (!patient) {
    return (
      <div className="panel p-8 text-center max-w-lg mx-auto mt-10">
        <ShieldAlert size={36} className="mx-auto text-caution mb-3" />
        <h2 className="text-base font-extrabold text-ink">Synthetic Patient Not Found</h2>
        <p className="mt-2 text-xs text-muted leading-relaxed">
          The requested patient identifier <code className="font-mono text-ink font-bold">{patientId}</code> does not exist in this tenant’s synthetic cohort. Sign in to API to query live backend patient UUIDs.
        </p>
        <div className="mt-5">
          <Link href="/patients" className="button button-primary">
            <ArrowLeft size={14} /> Return to patient directory
          </Link>
        </div>
      </div>
    );
  }

  return (
    <>
      <PageHeading
        eyebrow="Patient workspace · longitudinal timeline"
        title={patient.name}
        description={`Synthetic clinical profile · ${patient.id} · ${patient.age} years old · ${patient.sex} · ${patient.site}`}
        action={
          <div className="flex items-center gap-2">
            <Link href="/patients" className="button button-secondary">
              <ArrowLeft size={14} /> Patient list
            </Link>
            {relatedEncounters[0] ? (
              <Link href={`/encounters/${relatedEncounters[0].id}`} className="button button-primary">
                Open active encounter <ArrowRight size={14} />
              </Link>
            ) : null}
          </div>
        }
      />

      <div className="sx-profile-grid grid grid-cols-1 gap-5 xl:grid-cols-[1fr_1.85fr]">
        
        {/* Left Column: Demographics, History, Medicines */}
        <div className="space-y-5">
          <section className="panel sx-identity" aria-labelledby="patient-identity-heading">
            <div className="panel-body !pt-5">
              <div className="flex items-center gap-3.5">
                <div className="sx-avatar-xl">
                  {initials(patient.name)}
                </div>
                <div>
                  <h2 id="patient-identity-heading" className="text-base font-extrabold text-ink">{patient.name}</h2>
                  <div className="font-mono text-xs text-muted">{patient.id}</div>
                  <div className="mt-1 flex flex-wrap items-center gap-2">
                    <StatusPill tone="neutral">Synthetic fixture</StatusPill>
                    <StatusPill tone="info">Synthetic record</StatusPill>
                    <StatusPill tone="neutral">Tenant: Demo Clinic</StatusPill>
                  </div>
                </div>
              </div>

              <div className="mt-5 grid grid-cols-2 gap-3">
                <div className="rounded-lg bg-slate-50 p-3">
                  <div className="data-label">Age</div>
                  <div className="data-value mt-1">{patient.age} years</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3">
                  <div className="data-label">Sex</div>
                  <div className="data-value mt-1">{patient.sex}</div>
                </div>
                <div className="col-span-2 rounded-lg bg-slate-50 p-3">
                  <div className="data-label">Registered Facility</div>
                  <div className="data-value mt-1">{patient.site}</div>
                </div>
              </div>

              <div className="mt-4 flex items-center gap-2 text-[10px] text-muted">
                <CalendarClock size={13} /> Last activity recorded on {formatDate(patient.lastEncounter)}
              </div>
            </div>
          </section>

          {/* Recorded History */}
          <section className="panel" aria-labelledby="conditions-heading">
            <div className="panel-header">
              <div>
                <h3 id="conditions-heading" className="panel-title">Recorded Conditions</h3>
                <p className="panel-subtitle">Source-attributed diagnosis labels</p>
              </div>
              <HeartPulse size={16} className="text-muted" />
            </div>
            <div className="panel-body space-y-2">
              {patient.conditions.map((item) => (
                <div key={item} className="rounded-lg border border-slate-100 bg-white px-3 py-2 text-xs font-semibold text-ink">
                  {item}
                </div>
              ))}
              <div className="text-[10px] leading-relaxed text-muted pt-1">
                Labels are normalized from synthetic intake records; not autonomous diagnostic classifications.
              </div>
            </div>
          </section>

          {/* Medicines & Allergies */}
          <section className="panel" aria-labelledby="meds-allergies-heading">
            <div className="panel-header">
              <h3 id="meds-allergies-heading" className="panel-title">Medicines & Allergies</h3>
              <Pill size={16} className="text-muted" />
            </div>
            <div className="panel-body space-y-3">
              <div>
                <span className="data-label">Active Medicines</span>
                <div className="mt-1.5 space-y-1.5">
                  {patient.medicines.map((item) => (
                    <div key={item} className="rounded-md bg-slate-50 p-2 text-xs text-ink font-medium">
                      {item}
                    </div>
                  ))}
                </div>
              </div>

              <div className="divider" />

              <div>
                <span className="data-label">Documented Allergies</span>
                <div className="mt-1.5 space-y-1.5">
                  {patient.allergies.map((item) => (
                    <div key={item} className="rounded-md bg-slate-50 p-2 text-xs text-ink font-medium">
                      {item}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </section>

          {/* Associated Encounters */}
          {relatedEncounters.length > 0 ? (
            <section className="panel" aria-labelledby="associated-encounters-heading">
              <div className="panel-header">
                <div>
                  <h3 id="associated-encounters-heading" className="panel-title">Associated Encounters</h3>
                  <p className="panel-subtitle">Direct workspaces for this patient</p>
                </div>
                <CalendarClock size={16} className="text-muted" />
              </div>
              <div className="panel-body space-y-2">
                {relatedEncounters.map((enc) => (
                  <Link
                    key={enc.id}
                    href={`/encounters/${enc.id}`}
                    className="flex items-center justify-between rounded-lg border border-slate-100 p-2.5 hover:bg-slate-50 transition"
                  >
                    <div>
                      <div className="font-mono text-xs font-bold text-accent">{enc.id}</div>
                      <div className="text-[10px] text-muted">{enc.type} · {enc.date}</div>
                    </div>
                    <StatusPill tone={enc.state === "Draft ready for review" ? "info" : "warning"}>
                      {enc.state}
                    </StatusPill>
                  </Link>
                ))}
              </div>
            </section>
          ) : null}
        </div>

        {/* Right Column: Observations & Longitudinal Timeline */}
        <div className="space-y-5">
          
          {/* Observations Table */}
          <section className="panel sx-obs" aria-labelledby="observations-heading">
            <div className="panel-header">
              <div>
                <h3 id="observations-heading" className="panel-title">Clinical Observations</h3>
                <p className="panel-subtitle">Observation value, timestamp, source provenance & quality state</p>
              </div>
              <StatusPill tone="info">Source-attributed</StatusPill>
            </div>
            <div className="table-wrap">
              <table className="data-table" aria-label="Clinical observations table">
                <thead>
                  <tr>
                    <th>Observation</th>
                    <th>Value & Unit</th>
                    <th>Recorded At</th>
                    <th>Source Attribution</th>
                    <th>Quality State</th>
                  </tr>
                </thead>
                <tbody>
                  {patient.observations.map((item) => (
                    <tr key={item.label}>
                      <td className="font-bold text-ink">{item.label}</td>
                      <td>
                        <span className="font-extrabold tabular-nums text-ink">{item.value}</span>{" "}
                        {item.unit ? <span className="text-[10px] text-muted font-semibold">{item.unit}</span> : null}
                      </td>
                      <td className="text-[10px]">{item.recordedAt}</td>
                      <td className="font-mono text-[10px] text-muted">{item.source}</td>
                      <td>
                        <StatusPill
                          tone={
                            item.state === "Recorded"
                              ? "success"
                              : item.state === "Conflicted"
                              ? "danger"
                              : "warning"
                          }
                        >
                          {item.state}
                        </StatusPill>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="px-5 pb-4 pt-3 text-[10px] text-muted border-t border-slate-100">
              Synthetic fixture observations are displayed with recorded units, ingestion timestamps, and source attribution. Observations are not currently evaluated against active clinical guidelines; automated clinical scoring is disabled.
            </div>
          </section>

          {/* Longitudinal Timeline */}
          <section className="panel sx-timeline" aria-labelledby="longitudinal-timeline-heading">
            <div className="panel-header">
              <div>
                <h3 id="longitudinal-timeline-heading" className="panel-title">Longitudinal Clinical Timeline</h3>
                <p className="panel-subtitle">Chronological event stream with source links</p>
              </div>
              <FileText size={16} className="text-muted" />
            </div>
            <div className="panel-body space-y-5 pt-3">
              {patient.timeline.map((event, idx) => (
                <div key={event.source + idx} className="timeline-line">
                  <span className="timeline-dot" />
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="text-xs font-extrabold text-ink">{event.title}</div>
                    <span className="text-[10px] text-muted">{formatDate(event.date)}</span>
                  </div>
                  <p className="mb-1 mt-1 text-[11px] text-muted leading-relaxed">{event.description}</p>
                  <div className="flex items-center gap-2 text-[10px]">
                    <span className="font-mono text-[#315fc6] font-semibold">{event.source}</span>
                    <span className="text-slate-300">·</span>
                    <StatusPill tone="neutral">{event.state}</StatusPill>
                  </div>
                </div>
              ))}
            </div>
          </section>

          {/* Governance Notice */}
          <div className="flex items-start gap-2.5 rounded-xl border border-boundary bg-white/80 p-3.5 text-[11px] text-muted leading-relaxed">
            <Info size={15} className="mt-0.5 shrink-0 text-accent" />
            <span>
              All patient context events retain original source IDs, received timestamps, and transformation versions. Incomplete or conflicting observations are surfaced as explicit data-quality states.
            </span>
          </div>
        </div>
      </div>
    </>
  );
}
