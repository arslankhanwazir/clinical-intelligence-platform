"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  AlertTriangle, ArrowLeft, ArrowRight, BookOpen, CheckCircle2, ChevronRight,
  ClipboardCheck, Clock3, Database, FileCheck2, FileSearch, Fingerprint,
  Info, LockKeyhole, MessageSquareText, ShieldAlert, ShieldCheck, Sparkles,
  User, X
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { ProvenanceMap } from "@/components/provenance-map";
import {
  createAiDraft,
  EvidenceCitation,
  SyntheticDraftResponse
} from "@/lib/api-client";
import {
  demoEncounters,
  demoPatients,
  demoWorkflowSteps,
  ObservationRecord
} from "@/lib/demo-data";
import { formatDate, initials } from "@/lib/utils";
import { DecisionLineagePanel } from "@/components/decision-lineage-panel";
import { submitDraftFinalisation, submitDraftReview, ApiClientError, type AuthContext, type DraftFinalisationRecord, type DraftReviewRecord } from "@/lib/api-client";

async function sha256Hex(text: string): Promise<string> {
  const bytes = new TextEncoder().encode(text);
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest)).map((b) => b.toString(16).padStart(2, "0")).join("");
}

export function EncounterWorkspace({ encounterId, auth }: { encounterId: string; auth?: AuthContext }) {
  // Resolve the selected encounter and corresponding patient
  const encounter = demoEncounters.find((item) => item.id === encounterId) ?? demoEncounters[0];
  const patient = demoPatients.find((p) => p.id === encounter.patientId) ?? demoPatients[0];

  const [reviewState, setReviewState] = useState<"Pending" | "Accepted in demo" | "Rejected in demo" | "Edited in demo" | "Recorded: accepted" | "Recorded: rejected" | "Recorded: edited">("Pending");
  const [reviewRecord, setReviewRecord] = useState<DraftReviewRecord | null>(null);
  const [reviewError, setReviewError] = useState<string | null>(null);
  const [finalisation, setFinalisation] = useState<DraftFinalisationRecord | null>(null);
  const [reviewerNote, setReviewerNote] = useState("");
  const [activeModalCitation, setActiveModalCitation] = useState<EvidenceCitation | null>(null);
  const [isEditingDraft, setIsEditingDraft] = useState(false);
  const [customDraftText, setCustomDraftText] = useState("");
  const [auditLog, setAuditLog] = useState<Array<{ time: string; actor: string; action: string; outcome: string }>>([
    {
      time: "09:40:10",
      actor: "demo.clinician",
      action: "Encounter context loaded",
      outcome: "Success"
    }
  ]);

  // AI draft state following canonical M8 contract
  const [aiDraft, setAiDraft] = useState<SyntheticDraftResponse | null>(null);
  const [loadingDraft, setLoadingDraft] = useState(false);
  const [draftError, setDraftError] = useState<string | null>(null);
  const [draftReloadCount, setDraftReloadCount] = useState(0);

  // Load canonical M8 draft on initial render
  useEffect(() => {
    let mounted = true;
    async function loadDraft() {
      setLoadingDraft(true);
      setDraftError(null);
      try {
        const response = await createAiDraft(auth, { case_id: "SYNTH-CASE-001" });
        if (mounted) {
          setAiDraft(response);
          if (response.summary) setCustomDraftText(response.summary);
        }
      } catch (err) {
        if (mounted) {
          setAiDraft(null);
          setDraftError(err instanceof Error ? err.message : "Failed to load draft");
        }
      } finally {
        if (mounted) setLoadingDraft(false);
      }
    }
    loadDraft();
    return () => {
      mounted = false;
    };
  }, [encounterId, auth, draftReloadCount]);

  const isFixture = Boolean(aiDraft?.is_synthetic_fixture);

  // Live review is possible only with a signed-in session and a stored draft run (decision_run_id).
  const liveRunId = auth && aiDraft?.decision_run_id ? aiDraft.decision_run_id : null;

  const handleFinaliseError = (err: unknown, fallback: string) => {
    if (err instanceof ApiClientError && err.status === 403 && err.message === "step_up_required") {
      setReviewError("Stronger authentication is required to finalise.");
    } else {
      setReviewError(err instanceof Error ? err.message : fallback);
    }
  };

  const attestLive = async () => {
    if (!auth || !liveRunId) return;
    setReviewError(null);
    try {
      const done = await submitDraftFinalisation(auth, liveRunId);
      setFinalisation(done);
      setAuditLog((prev) => [
        { time: new Date().toLocaleTimeString(), actor: done.finaliser_sub, action: "Draft finalised", outcome: `Finalisation record ${done.id.slice(0, 8)} (no EHR write-back)` },
        ...prev
      ]);
    } catch (err) {
      handleFinaliseError(err, "The draft could not be finalised.");
    }
  };

  const recordLive = async (decision: "accepted" | "rejected" | "edited", editedText?: string) => {
    if (!auth || !liveRunId) return;
    const note = reviewerNote.trim();
    if (note.length < 3) {
      setReviewError("Enter a review note of at least 3 characters before recording the decision.");
      return;
    }
    setReviewError(null);
    try {
      const record = await submitDraftReview(auth, liveRunId, {
        decision,
        rationale: note,
        edited_text_sha256: decision === "edited" && editedText !== undefined ? await sha256Hex(editedText) : null
      });
      setReviewRecord(record);
      setReviewState(decision === "accepted" ? "Recorded: accepted" : decision === "rejected" ? "Recorded: rejected" : "Recorded: edited");
      setAuditLog((prev) => [
        { time: new Date().toLocaleTimeString(), actor: record.reviewer_sub, action: `Clinician ${decision} the draft`, outcome: `Recorded on audit ledger (review ${record.id.slice(0, 8)})` },
        ...prev
      ]);
      // Only explicit Accept & Attest finalises immediately; Edit records the review until Attest & Finalise is clicked.
      if (decision === "accepted") {
        await attestLive();
      }
    } catch (err) {
      handleFinaliseError(err, "The review could not be recorded.");
    }
  };

  const handleReviewAction = (action: "Accept" | "Reject" | "Edit") => {
    if (liveRunId && action !== "Edit") {
      void recordLive(action === "Accept" ? "accepted" : "rejected");
      return;
    }
    const time = new Date().toLocaleTimeString();
    if (action === "Accept") {
      setReviewState("Accepted in demo");
      setAuditLog((prev) => [
        { time, actor: "demo.clinician", action: "Accepted draft in local review", outcome: "Recorded locally (no EHR write-back)" },
        ...prev
      ]);
    } else if (action === "Reject") {
      setReviewState("Rejected in demo");
      setAuditLog((prev) => [
        { time, actor: "demo.clinician", action: "Rejected draft in local review", outcome: "Recorded locally (no EHR write-back)" },
        ...prev
      ]);
    } else {
      setIsEditingDraft(true);
    }
  };

  const handleSaveEdit = () => {
    if (liveRunId) {
      setIsEditingDraft(false);
      void recordLive("edited", customDraftText);
      return;
    }
    setIsEditingDraft(false);
    setReviewState("Edited in demo");
    const time = new Date().toLocaleTimeString();
    setAuditLog((prev) => [
      { time, actor: "demo.clinician", action: "Clinician edited draft text", outcome: "Draft modified locally" },
      ...prev
    ]);
  };

  return (
    <>
      <PageHeading
        eyebrow="Encounter workspace · 3-column clinical layout"
        title={`Follow-up Review · ${encounter.id}`}
        description={`${encounter.type} · Patient ${patient.name} (${patient.id}). Draft decision-support surface with strict source provenance.`}
        action={
          <Link href="/encounters" className="button button-secondary">
            <ArrowLeft size={14} /> Encounter list
          </Link>
        }
      />

      {/* Operational context bar */}
      <div className="sx-ctxbar mb-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <StatusPill tone="info">Synthetic demo encounter</StatusPill>
          <StatusPill tone="warning">No EHR write-back</StatusPill>
          <StatusPill tone="neutral">{encounter.state}</StatusPill>
          <span className="text-[11px] text-muted">
            Site: <strong className="text-ink">{patient.site}</strong>
          </span>
          <span className="text-[11px] text-muted">
            Encounter date: <strong className="text-ink">{formatDate(encounter.date)}</strong>
          </span>
        </div>
        <div className="flex items-center gap-2 text-[10px] text-muted">
          <span>Assigned Clinician: <strong className="text-ink">{encounter.owner}</strong></span>
          <span>·</span>
          <span>SLA: {encounter.ageLabel}</span>
        </div>
      </div>

      {/* Three-column layout from Blueprint Document 03 */}
      <div className="sx-cols grid grid-cols-1 items-start gap-5 min-[1360px]:grid-cols-[minmax(260px,.85fr)_minmax(380px,1.4fr)_minmax(300px,1.1fr)]">
        
        {/* COLUMN 1: PATIENT RECORD & CONTEXT */}
        <section className="space-y-4" aria-label="Patient record column">
          <section className="panel" aria-labelledby="patient-context-heading">
            <div className="panel-header">
              <div>
                <h2 id="patient-context-heading" className="panel-title">Patient Context</h2>
                <p className="panel-subtitle">Resolved patient identity & demographics</p>
              </div>
              <div className="avatar !h-8 !w-8">{initials(patient.name)}</div>
            </div>
            <div className="panel-body space-y-3">
              <div className="rounded-lg bg-slate-50 p-3">
                <div className="flex items-center justify-between">
                  <div className="text-sm font-extrabold text-ink">{patient.name}</div>
                  <span className="font-mono text-[10px] text-muted">{patient.id}</span>
                </div>
                <div className="mt-1 text-[11px] text-muted">
                  {patient.age} years · {patient.sex} · {patient.site}
                </div>
              </div>

              {/* Vitals and Observations */}
              <div>
                <div className="mb-2 flex items-center justify-between">
                  <span className="data-label">Recorded Observations</span>
                  <span className="text-[10px] text-muted">{patient.observations.length} items</span>
                </div>
                <div className="space-y-2">
                  {patient.observations.map((obs: ObservationRecord) => (
                    <div key={obs.label} className="rounded-lg border border-slate-100 bg-white p-2.5">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-bold text-ink">{obs.label}</span>
                        <StatusPill tone={obs.state === "Recorded" ? "success" : obs.state === "Conflicted" ? "danger" : "warning"}>
                          {obs.state}
                        </StatusPill>
                      </div>
                      <div className="mt-1 flex items-baseline gap-1.5">
                        <span className="text-base font-extrabold tabular-nums text-ink">{obs.value}</span>
                        {obs.unit ? <span className="text-[10px] font-semibold text-muted">{obs.unit}</span> : null}
                      </div>
                      <div className="mt-1 flex items-center justify-between text-[9px] text-muted">
                        <span>{obs.recordedAt}</span>
                        <span className="font-mono">{obs.source}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Medications & Allergies */}
              <div className="border-t border-slate-100 pt-3">
                <span className="data-label">Active Medications</span>
                <div className="mt-1 space-y-1">
                  {patient.medicines.map((med) => (
                    <div key={med} className="rounded-md bg-slate-50 px-2.5 py-1.5 text-[11px] font-medium text-ink">
                      {med}
                    </div>
                  ))}
                </div>
              </div>

              <div className="border-t border-slate-100 pt-3">
                <span className="data-label">Documented Allergies</span>
                <div className="mt-1 space-y-1">
                  {patient.allergies.map((all) => (
                    <div key={all} className="rounded-md bg-slate-50 px-2.5 py-1.5 text-[11px] font-medium text-ink">
                      {all}
                    </div>
                  ))}
                </div>
              </div>

              {/* Data quality notice */}
              <div className="rounded-lg border border-[#f4e4c8] bg-[#fff9f0] p-2.5 text-[10px] text-[#905b13]">
                <div className="flex items-center gap-1.5 font-bold">
                  <AlertTriangle size={13} /> Data Quality & Gating
                </div>
                <div className="mt-1 leading-relaxed">
                  Missing essential baseline renal labs (Creatinine/eGFR). Clinician must evaluate completeness before treatment adjustment.
                </div>
              </div>

              <Link
                href={`/patients/${patient.id}`}
                className="evidence-link block pt-1 text-[11px]"
              >
                Open longitudinal timeline for {patient.name} <ArrowRight size={13} className="inline" />
              </Link>
            </div>
          </section>
        </section>

        {/* COLUMN 2: CLINICAL WORKFLOW & REVIEW */}
        <section className="space-y-4" aria-label="Clinical workflow column">
          {/* Stepper Header */}
          <div className="panel" aria-labelledby="workflow-steps-heading">
            <div className="panel-header">
              <div>
                <h2 id="workflow-steps-heading" className="panel-title">Discrete Clinical Workflow</h2>
                <p className="panel-subtitle">Transparent execution order: facts → rules → evidence → draft → human review</p>
              </div>
              <StatusPill tone="info">Deterministic first</StatusPill>
            </div>
            <div className="panel-body">
              <div className="space-y-1">
                {demoWorkflowSteps.map((step) => (
                  <div className="workflow-step" key={step.number}>
                    <div className={step.state === "Complete" ? "step-number step-done" : "step-number"}>
                      {step.number}
                    </div>
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center justify-between">
                        <span className="text-[11px] font-extrabold text-ink">{step.title}</span>
                        <span className="text-[9px] font-bold text-muted">{step.state}</span>
                      </div>
                      <div className="text-[10px] text-muted">{step.detail}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <ProvenanceMap draft={aiDraft} />

          {/* AI-Generated Draft Preview (M8 Canonical Contract) */}
          <div className="panel" aria-labelledby="ai-draft-heading">
            <div className="panel-header">
              <div>
                <h2 id="ai-draft-heading" className="panel-title">Clinical Synthesis Draft</h2>
                <p className="panel-subtitle">Canonical M8 schema draft · Server-owned synthetic case {aiDraft?.case_id ?? "SYNTH-CASE-001"}</p>
              </div>
              <div className="flex items-center gap-2">
                <StatusPill tone={aiDraft?.status === "draft" ? "info" : "warning"}>
                  {loadingDraft ? "Generating..." : aiDraft?.status === "draft" ? "Draft for review" : "Abstained"}
                </StatusPill>
              </div>
            </div>
            <div className="panel-body space-y-4">
              {loadingDraft ? (
                <div className="py-8 text-center text-xs text-muted">
                  <div className="mx-auto mb-2 h-6 w-6 animate-spin rounded-full border-2 border-accent border-t-transparent" />
                  Generating schema-constrained clinical draft from approved evidence...
                </div>
              ) : draftError ? (
                <div role="alert" className="flex items-center justify-between gap-3 rounded-lg border border-rose-300 bg-rose-50 p-3 text-xs text-rose-900">
                  <div>
                    <div className="font-bold">Live API request failed</div>
                    <div>{draftError}</div>
                  </div>
                  <button
                    type="button"
                    className="button button-secondary !py-1 !text-xs"
                    onClick={() => setDraftReloadCount((c) => c + 1)}
                  >
                    Retry
                  </button>
                </div>
              ) : aiDraft ? (
                <>
                  {/* Summary card */}
                  <div className="rounded-xl border border-[#dce6f3] bg-[#f8faff] p-4">
                    <div className="mb-2 flex items-center justify-between">
                      <div className="flex items-center gap-2 text-[10px] font-extrabold uppercase tracking-wider text-[#315fc6]">
                        <MessageSquareText size={14} /> Draft Synthesis Summary
                      </div>
                      <span className="text-[9px] text-muted">Prompt: {aiDraft.prompt_version}</span>
                    </div>

                    {isEditingDraft ? (
                      <div className="space-y-2">
                        <textarea
                          className="input min-h-24 text-xs leading-relaxed"
                          value={customDraftText}
                          onChange={(e) => setCustomDraftText(e.target.value)}
                        />
                        <div className="flex gap-2">
                          <button className="button button-primary !py-1 !text-[11px]" onClick={handleSaveEdit}>
                            Save edited draft
                          </button>
                          <button className="button button-secondary !py-1 !text-[11px]" onClick={() => setIsEditingDraft(false)}>
                            Cancel
                          </button>
                        </div>
                      </div>
                    ) : (
                      <p className="text-[13px] leading-relaxed text-ink">
                        {customDraftText || aiDraft.summary}
                      </p>
                    )}

                    <div className="mt-3 flex flex-wrap items-center gap-2 pt-2 border-t border-[#e2ecf9]">
                      <span className="rounded bg-white px-2 py-0.5 text-[10px] font-mono text-[#315fc6] border border-[#d2e2fa]">
                        Case: {aiDraft.case_id}
                      </span>
                      <span className="rounded bg-white px-2 py-0.5 text-[10px] font-mono text-[#315fc6] border border-[#d2e2fa]">
                        Jurisdiction: {aiDraft.jurisdiction}
                      </span>
                      {isFixture ? (
                        <span className="rounded bg-amber-50 px-2 py-0.5 text-[10px] text-amber-900 border border-amber-200">
                          Model: {aiDraft.model ?? "llama3.2:3b"} (Configured · Unavailable locally)
                        </span>
                      ) : (
                        <span className="rounded bg-emerald-50 px-2 py-0.5 text-[10px] text-emerald-900 border border-emerald-200">
                          Model: {aiDraft.model ?? "Unavailable"} ({aiDraft.provider} · Live API · {aiDraft.status})
                        </span>
                      )}
                      <span className="rounded bg-white px-2 py-0.5 text-[10px] text-muted border border-slate-200">
                        Prompt: {aiDraft.prompt_version}
                      </span>
                    </div>

                    <div role="status" className="mt-2.5 rounded-lg border border-[#c7dafc] bg-[#eef4ff] px-2.5 py-2 text-[10px] text-[#1e3a8a] leading-relaxed">
                      <strong>Fixed case scope:</strong> {isFixture ? "Demonstration drafts use" : "Live API drafts evaluate"} the fixed server-owned synthetic case (<code>{aiDraft.case_id}</code>) regardless of the selected encounter route (<code>{encounterId}</code>).
                    </div>
                  </div>

                  {/* Grounded Claims with Fact & Evidence Support */}
                  <div>
                    <h3 className="mb-2 text-xs font-extrabold text-ink">
                      {isFixture ? "Grounded Demonstration Claims" : "Grounded Draft Claims"} ({aiDraft.claims.length})
                    </h3>
                    <div className="space-y-2.5">
                      {aiDraft.claims.map((claim, idx) => (
                        <div key={idx} className="rounded-lg border border-slate-100 bg-white p-3 shadow-xs">
                          <div className="text-xs font-semibold leading-relaxed text-ink">
                            {idx + 1}. {claim.text}
                          </div>
                          
                          {/* Claim supports */}
                          <div className="mt-2.5 grid grid-cols-1 gap-2 pt-2 border-t border-slate-100 sm:grid-cols-2">
                            {/* Patient facts support */}
                            <div className="rounded bg-slate-50 p-2 text-[10px]">
                              <span className="font-bold text-muted">Fact support:</span>
                              {claim.fact_support.map((fs) => (
                                <div key={fs.fact_id} className="mt-1">
                                  <span className="font-semibold text-ink">{fs.label}:</span> {fs.value} {fs.unit}
                                  <span className="ml-1 text-[9px] font-mono text-muted">({fs.source_reference})</span>
                                </div>
                              ))}
                            </div>

                            {/* Evidence support */}
                            <div className="rounded bg-[#f0f7ff] p-2 text-[10px]">
                              <span className="font-bold text-[#2054b8]">Evidence citation:</span>
                              {claim.evidence_support.map((es) => (
                                <div key={es.citation_id} className="mt-1">
                                  <div className="font-mono text-[9px] text-[#2054b8]">{es.citation.source_id} · p.{es.citation.page_number}</div>
                                  <div className="italic text-slate-700 mt-0.5">&ldquo;{es.exact_quote}&rdquo;</div>
                                  <button
                                    type="button"
                                    onClick={() => setActiveModalCitation(es.citation)}
                                    className="mt-1 text-[9px] font-bold text-accent underline"
                                  >
                                    View exact source snippet
                                  </button>
                                </div>
                              ))}
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Missing Fields and Clinician Questions */}
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    <div className="rounded-lg border border-slate-100 p-3">
                      <div className="data-label">Identified Missing Fields</div>
                      <div className="mt-1 space-y-1">
                        {aiDraft.missing_fields.map((mf) => (
                          <div key={mf.field_id} className="text-xs text-ink flex items-center justify-between">
                            <span>{mf.label}</span>
                            <span className="text-[9px] font-mono text-caution uppercase">{mf.reason_code}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                    <div className="rounded-lg border border-slate-100 p-3">
                      <div className="data-label">Questions for Clinician</div>
                      <div className="mt-1 space-y-1">
                        {aiDraft.clinician_questions.map((q, qIdx) => (
                          <div key={qIdx} className="text-[11px] text-ink leading-snug">
                            • {q.question}
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>

                  {/* Deterministic Rules & Verification Banner */}
                  <div className="rounded-lg bg-slate-50 p-3 text-[11px] space-y-1.5 border border-slate-100">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-ink">Deterministic Rule Status</span>
                      <StatusPill tone="neutral">No approved pack active</StatusPill>
                    </div>
                    <div className="text-[10px] text-muted leading-relaxed">
                      Rule pack <span className="font-mono text-ink">RP-HTN-001</span> is in submitted state; not clinician-approved. Rule results are marked <code className="text-ink">not_provided</code> in the model request.
                    </div>
                  </div>

                  {/* Mandatory Clinical Disclaimer */}
                  <div className="flex items-start gap-2.5 rounded-lg bg-[#fff7e9] p-3 text-[10px] leading-relaxed text-[#865716]">
                    <AlertTriangle size={15} className="mt-0.5 shrink-0" />
                    <span>{aiDraft.disclaimer}</span>
                  </div>
                </>
              ) : null}
            </div>
          </div>

          {/* Clinician Review & Attestation Gate */}
          <div className="panel" aria-labelledby="review-gate-heading">
            <div className="panel-header">
              <div>
                <h2 id="review-gate-heading" className="panel-title">Human Clinician Review Gate</h2>
                <p className="panel-subtitle">Review, edit, accept, or reject the decision draft</p>
              </div>
              <LockKeyhole size={16} className="text-muted" />
            </div>
            <div className="panel-body space-y-3">
              <div>
                <label htmlFor="clinician-review-note" className="mb-1.5 block text-[11px] font-bold text-ink">
                  Clinician review note (audited on submission)
                </label>
                <textarea
                  id="clinician-review-note"
                  className="input min-h-20 resize-y text-xs"
                  placeholder="Record clinical rationale, corrections, or follow-up orders..."
                  value={reviewerNote}
                  onChange={(e) => setReviewerNote(e.target.value)}
                />
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold text-ink">Decision state:</span>
                  <StatusPill
                    tone={
                      reviewState === "Pending"
                        ? "warning"
                        : reviewState.startsWith("Recorded")
                        ? "success"
                        : reviewState === "Accepted in demo"
                        ? "success"
                        : reviewState === "Edited in demo"
                        ? "info"
                        : "danger"
                    }
                  >
                    {reviewState}
                  </StatusPill>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  {liveRunId && reviewRecord ? (
                    reviewRecord.decision !== "rejected" && !finalisation ? (
                      <button
                        className="button button-primary !py-2 !text-xs"
                        type="button"
                        onClick={() => void attestLive()}
                      >
                        <CheckCircle2 size={14} /> Attest &amp; Finalise
                      </button>
                    ) : null
                  ) : (
                    <>
                      <button
                        className="button button-secondary !py-2 !text-xs"
                        type="button"
                        onClick={() => handleReviewAction("Edit")}
                      >
                        Edit draft
                      </button>
                      <button
                        className="button button-danger !py-2 !text-xs"
                        type="button"
                        onClick={() => handleReviewAction("Reject")}
                      >
                        Reject draft
                      </button>
                      <button
                        className="button button-primary !py-2 !text-xs"
                        type="button"
                        onClick={() => handleReviewAction("Accept")}
                      >
                        <CheckCircle2 size={14} /> {liveRunId ? "Accept & Attest" : "Accept & Attest (Demo)"}
                      </button>
                    </>
                  )}
                </div>
              </div>

              {reviewError ? (
                <div role="alert" className="rounded-lg bg-red-50 p-2.5 text-[11px] text-red-800">{reviewError}</div>
              ) : null}
              {liveRunId && auth ? (
                <DecisionLineagePanel key={`${liveRunId}-${reviewRecord?.id ?? "none"}-${finalisation?.id ?? "none"}`} runId={liveRunId} auth={auth} />
              ) : null}
              {liveRunId ? (
                <div className="rounded-lg bg-slate-50 p-2.5 text-[10px] text-muted leading-relaxed">
                  <strong>Recorded review:</strong> Decisions are stored on the tamper-evident audit ledger with the draft hash and your identity{reviewRecord ? ` (review ${reviewRecord.id.slice(0, 8)}, ${new Date(reviewRecord.created_at).toLocaleString()})` : ""}.{finalisation ? ` Finalised as record ${finalisation.id.slice(0, 8)}.` : reviewRecord?.decision === "edited" ? " Review saved without finalising; click Attest & Finalise to finalise." : ""} Automated chart sign-off and EHR write-back are strictly prohibited.
                </div>
              ) : (
                <div className="rounded-lg bg-slate-50 p-2.5 text-[10px] text-muted leading-relaxed">
                  <strong>Simulated demo interaction:</strong> Review actions update local browser demonstration state only. No backend attestation, cryptographic signature, or audit event is persisted. Automated chart sign-off and EHR write-back are strictly prohibited.
                </div>
              )}
            </div>
          </div>
        </section>

        {/* COLUMN 3: EVIDENCE LEDGER & PROVENANCE */}
        <section className="space-y-4" aria-label="Evidence ledger column">
          <section className="panel" aria-labelledby="evidence-ledger-heading">
            <div className="panel-header">
              <div>
                <h2 id="evidence-ledger-heading" className="panel-title">Evidence Ledger</h2>
                <p className="panel-subtitle">M7 exact guideline citations & document hashes</p>
              </div>
              <FileSearch size={16} className="text-muted" />
            </div>
            <div className="panel-body space-y-3">
              {aiDraft?.evidence.length ? (
                aiDraft.evidence.map((item) => (
                  <div key={item.citation_id} className="rounded-xl border border-slate-100 bg-white p-3 shadow-xs">
                    <div className="flex items-center justify-between gap-2">
                      <StatusPill tone={isFixture ? "neutral" : "info"}>
                        {isFixture ? "Demonstration Citation" : "Live Evidence Citation"}
                      </StatusPill>
                      <span className="font-mono text-[9px] text-muted">{item.citation.source_id}</span>
                    </div>
                    <div className="mt-2 text-xs font-extrabold text-ink">
                      {item.citation.title}
                    </div>
                    <div className="mt-1 text-[10px] text-muted">
                      v{item.citation.version} · Jurisdiction {item.citation.jurisdiction}
                    </div>

                    <div className="mt-2 flex flex-wrap gap-1.5 text-[9px]">
                      <span className="rounded bg-slate-100 px-2 py-0.5 font-bold text-ink">Page {item.citation.page_number}</span>
                      <span className="rounded bg-slate-100 px-2 py-0.5 text-slate-700">{item.citation.section_title}</span>
                    </div>

                    <div className="mt-2 rounded bg-slate-50 p-2 text-[10px] italic text-slate-700">
                      &ldquo;{item.citation.snippet}&rdquo;
                    </div>

                    <div className="mt-2 flex items-center justify-between pt-2 border-t border-slate-100">
                      <div className="flex items-center gap-1 font-mono text-[9px] text-muted">
                        <Fingerprint size={11} /> {item.citation.document_sha256.slice(0, 12)}…
                      </div>
                      <button
                        type="button"
                        onClick={() => setActiveModalCitation(item.citation)}
                        className="text-[10px] font-bold text-[#315fc6] hover:underline"
                      >
                        Inspect excerpt <ChevronRight size={11} className="inline" />
                      </button>
                    </div>
                  </div>
                ))
              ) : (
                <div className="py-4 text-center text-xs text-muted">No evidence citations loaded.</div>
              )}
            </div>
          </section>

          {/* Verification Engine Results */}
          <section className="panel" aria-labelledby="verification-heading">
            <div className="panel-header">
              <div>
                <h2 id="verification-heading" className="panel-title">Output Verification</h2>
                <p className="panel-subtitle">Independent verifier payload</p>
              </div>
              <ShieldCheck size={16} className="text-muted" />
            </div>
            <div className="panel-body space-y-2.5 text-xs">
              <div className="flex items-center justify-between">
                <span className="text-muted">Verification Status</span>
                <StatusPill
                  tone={
                    isFixture
                      ? "neutral"
                      : aiDraft?.verification?.status === "passed"
                        ? "success"
                        : aiDraft?.verification?.status === "rejected"
                          ? "danger"
                          : "warning"
                  }
                >
                  {isFixture ? "Simulated Fixture (Not live)" : (aiDraft?.verification?.status ?? "Not run")}
                </StatusPill>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-muted">Live Verifier Execution</span>
                <span className="font-mono text-[11px] text-muted">
                  {isFixture
                    ? "Not run (Demonstration mode)"
                    : aiDraft?.verification?.status === "passed"
                      ? "Passed (Live verifier)"
                      : aiDraft?.verification?.status === "rejected"
                        ? "Rejected (Live verifier)"
                        : "Not run"}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-muted">Reported Reason Codes</span>
                <span className="font-mono text-[10px] text-muted">
                  {aiDraft?.verification?.reason_codes?.length
                    ? aiDraft.verification.reason_codes.join(", ")
                    : aiDraft?.reason_codes?.length
                      ? aiDraft.reason_codes.join(", ")
                      : "None"}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-muted">Model Inference Status</span>
                <span className="font-mono text-[10px] text-muted">
                  {isFixture
                    ? "Configured (Unavailable locally)"
                    : aiDraft?.model
                      ? `${aiDraft.provider}: ${aiDraft.model}`
                      : aiDraft
                        ? `${aiDraft.provider}: unavailable`
                        : "Unavailable"}
                </span>
              </div>
              {isFixture || !aiDraft ? (
                <div className="mt-2 rounded-lg bg-amber-50/70 border border-amber-200 p-2.5 text-[10px] text-amber-900 leading-relaxed">
                  <strong>Demonstration response:</strong> This draft is generated from a synthetic test fixture. No live local Ollama model was run, and no live claim verifier was executed.
                </div>
              ) : (
                <div className="mt-2 rounded-lg border border-emerald-200 bg-emerald-50/70 p-2.5 text-[10px] text-emerald-900 leading-relaxed">
                  <strong>Live API response:</strong> Draft status is <code>{aiDraft.status}</code> with verifier status <code>{aiDraft.verification.status}</code> on fixed server case <code>{aiDraft.case_id}</code>.
                </div>
              )}
              <div className="rounded-lg bg-slate-50 p-2 text-[10px] text-muted">
                {isFixture ? "Checks in schema:" : "Checks run:"}{" "}
                {aiDraft?.verification?.checks?.length ? aiDraft.verification.checks.join(", ") : "None"}
              </div>
            </div>
          </section>

          {/* Encounter Audit Log */}
          <section className="panel" aria-labelledby="encounter-audit-heading">
            <div className="panel-header">
              <div>
                <h2 id="encounter-audit-heading" className="panel-title">Encounter Audit Trail</h2>
                <p className="panel-subtitle">Session action history (Simulated local demo trail)</p>
              </div>
              <Clock3 size={15} className="text-muted" />
            </div>
            <div className="panel-body space-y-2">
              {auditLog.map((log, idx) => (
                <div key={idx} className="flex items-start justify-between gap-2 border-b border-slate-100 pb-1.5 last:border-0 text-[10px]">
                  <div>
                    <div className="font-bold text-ink">{log.action}</div>
                    <div className="text-muted">{log.actor} · {log.outcome}</div>
                  </div>
                  <span className="font-mono text-muted shrink-0">{log.time}</span>
                </div>
              ))}
            </div>
          </section>
        </section>
      </div>

      {/* Evidence Source Inspection Modal */}
      {activeModalCitation ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4 backdrop-blur-xs">
          <div className="w-full max-w-2xl rounded-2xl border border-boundary bg-white p-6 shadow-2xl">
            <div className="flex items-start justify-between gap-3 border-b border-slate-100 pb-3">
              <div>
                <StatusPill tone="info">M7 Evidence Document Inspection</StatusPill>
                <h3 className="mt-2 text-base font-extrabold text-ink">{activeModalCitation.title}</h3>
                <p className="text-xs text-muted">
                  Source ID: <code className="font-mono text-ink">{activeModalCitation.source_id}</code> · Version {activeModalCitation.version} · Jurisdiction {activeModalCitation.jurisdiction}
                </p>
              </div>
              <button
                type="button"
                className="rounded-lg p-1.5 text-muted hover:bg-slate-100"
                aria-label="Close modal"
                onClick={() => setActiveModalCitation(null)}
              >
                <X size={18} />
              </button>
            </div>

            <div className="my-4 space-y-3">
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="rounded-lg bg-slate-50 p-2.5">
                  <span className="data-label">Page & Section</span>
                  <div className="mt-0.5 font-bold text-ink">Page {activeModalCitation.page_number} · {activeModalCitation.section_locator}</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-2.5">
                  <span className="data-label">Licence & Rights</span>
                  <div className="mt-0.5 font-bold text-ink">{activeModalCitation.licence ?? "Synthetic Evaluation Only"}</div>
                </div>
              </div>

              <div className="rounded-xl border border-slate-200 bg-[#fbfcfe] p-4 text-xs leading-relaxed text-ink">
                <div className="mb-1 text-[10px] font-bold uppercase tracking-wider text-muted">Original Evidence Chunk Text</div>
                <div className="italic">&ldquo;{activeModalCitation.snippet}&rdquo;</div>
              </div>

              <div className="space-y-1 font-mono text-[10px] text-muted">
                <div>Document SHA-256: {activeModalCitation.document_sha256}</div>
                <div>Chunk SHA-256: {activeModalCitation.chunk_sha256}</div>
              </div>
            </div>

            <div className="flex justify-end border-t border-slate-100 pt-3">
              <button
                type="button"
                className="button button-secondary"
                onClick={() => setActiveModalCitation(null)}
              >
                Close preview
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </>
  );
}
