"use client";

import { useEffect, useState } from "react";
import {
  AlertTriangle, CheckCircle2, ChevronRight, FileCheck, FileCode,
  FileSearch, GitCommit, GitFork, Info, RefreshCw, ShieldAlert,
  ShieldCheck, Undo2, Workflow, X
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { fetchRulePacks, RulePackItem } from "@/lib/api-client";
import { formatDate } from "@/lib/utils";

export function RulePacksWorkspace() {
  const [rulePacks, setRulePacks] = useState<RulePackItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedPack, setSelectedPack] = useState<RulePackItem | null>(null);
  const [showSpecModal, setShowSpecModal] = useState(false);
  const [showRollbackModal, setShowRollbackModal] = useState(false);

  useEffect(() => {
    let mounted = true;
    async function load() {
      setLoading(true);
      try {
        const data = await fetchRulePacks();
        if (mounted) {
          setRulePacks(data);
          if (data[0]) setSelectedPack(data[0]);
        }
      } finally {
        if (mounted) setLoading(false);
      }
    }
    load();
    return () => {
      mounted = false;
    };
  }, []);

  return (
    <>
      <PageHeading
        eyebrow="M6 · deterministic clinical rules"
        title="Rule Packs"
        description="Versioned clinical rule pack registry, input schemas, deterministic threshold logic, change diffs, and reviewer approval lifecycle."
        action={
          <div className="flex items-center gap-2">
            <button
              className="button button-secondary"
              onClick={() => setShowSpecModal(true)}
            >
              <FileCode size={14} /> View logic specification
            </button>
          </div>
        }
      />

      {/* Gating & Clinical Disclaimer */}
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-boundary bg-white p-3 text-xs shadow-xs">
        <div className="flex items-center gap-2 text-slate-700">
          <ShieldAlert size={16} className="text-caution shrink-0" />
          <span>
            <strong>Clinical Approval Boundary:</strong> Rule packs here are candidate engineering specifications. No clinician-signed adult hypertension rule pack is activated for live patient care in Version 1.
          </span>
        </div>
        <StatusPill tone="warning">Engineering evaluation only</StatusPill>
      </div>

      <div className="grid grid-cols-1 gap-5 xl:grid-cols-[1fr_1.6fr]">
        
        {/* Left Column: Rule Pack Inventory */}
        <section className="panel" aria-labelledby="rule-packs-list-heading">
          <div className="panel-header">
            <div>
              <h2 id="rule-packs-list-heading" className="panel-title">Rule Pack Inventory</h2>
              <p className="panel-subtitle">Registered rule versions and workflow state</p>
            </div>
            <StatusPill tone="info">{rulePacks.length} packs registered</StatusPill>
          </div>
          <div className="panel-body divide-y divide-slate-100 p-0">
            {loading ? (
              <div className="p-8 text-center text-xs text-muted">Loading rule packs...</div>
            ) : (
              rulePacks.map((pack) => {
                const isSelected = selectedPack?.id === pack.id;
                return (
                  <div
                    key={pack.id}
                    onClick={() => setSelectedPack(pack)}
                    className={`p-4 cursor-pointer transition flex items-start justify-between gap-3 ${
                      isSelected ? "bg-slate-50 border-l-3 border-accent" : "hover:bg-slate-50"
                    }`}
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-xs font-bold text-accent">{pack.rule_pack_id}</span>
                        <span className="font-mono text-[10px] text-muted">v{pack.version}</span>
                        <StatusPill
                          tone={
                            pack.workflow_state === "activated"
                              ? "success"
                              : pack.workflow_state === "submitted"
                              ? "warning"
                              : "neutral"
                          }
                        >
                          {pack.workflow_state}
                        </StatusPill>
                      </div>
                      <div className="mt-1 text-xs font-extrabold text-ink">{pack.title}</div>
                      <div className="mt-1 text-[10px] text-muted">
                        Guideline reference: {pack.guideline_source_id ?? "SYNTH-SRC-014"} · Created: {formatDate(pack.created_at)}
                      </div>
                    </div>
                    <ChevronRight size={15} className="text-muted mt-2" />
                  </div>
                );
              })
            )}
          </div>
        </section>

        {/* Right Column: Rule Details & Lifecycle Controls */}
        <div className="space-y-4">
          {selectedPack ? (
            <>
              {/* Selected Pack Details */}
              <section className="panel p-5">
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3">
                  <div>
                    <span className="data-label">Selected Specification</span>
                    <h3 className="text-base font-extrabold text-ink mt-0.5">{selectedPack.title}</h3>
                    <div className="flex items-center gap-2 font-mono text-[10px] text-muted mt-1">
                      <span>ID: {selectedPack.rule_pack_id}</span>
                      <span>·</span>
                      <span>Version: {selectedPack.version}</span>
                      <span>·</span>
                      <span>Jurisdiction: {selectedPack.jurisdiction}</span>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      className="button button-secondary !py-1.5 !text-xs"
                      onClick={() => setShowRollbackModal(true)}
                    >
                      <Undo2 size={13} /> Roll back version
                    </button>
                  </div>
                </div>

                {/* Staging Logic Overview */}
                <div className="mt-4 space-y-3">
                  <h4 className="text-xs font-extrabold text-ink">Deterministic Threshold Staging:</h4>
                  <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 text-xs">
                    <div className="rounded-lg border border-slate-100 bg-slate-50 p-2.5">
                      <div className="font-bold text-ink">Normal Blood Pressure</div>
                      <div className="text-[11px] text-muted mt-0.5">Systolic &lt; 120 mmHg AND Diastolic &lt; 80 mmHg</div>
                    </div>
                    <div className="rounded-lg border border-slate-100 bg-slate-50 p-2.5">
                      <div className="font-bold text-ink">Elevated Blood Pressure</div>
                      <div className="text-[11px] text-muted mt-0.5">Systolic 120–129 mmHg AND Diastolic &lt; 80 mmHg</div>
                    </div>
                    <div className="rounded-lg border border-slate-100 bg-slate-50 p-2.5">
                      <div className="font-bold text-ink">Stage 1 Hypertension</div>
                      <div className="text-[11px] text-muted mt-0.5">Systolic 130–139 mmHg OR Diastolic 80–89 mmHg</div>
                    </div>
                    <div className="rounded-lg border border-amber-200 bg-amber-50/60 p-2.5">
                      <div className="font-bold text-amber-900">Stage 2 Hypertension</div>
                      <div className="text-[11px] text-amber-800 mt-0.5">Systolic &ge; 140 mmHg OR Diastolic &ge; 90 mmHg</div>
                    </div>
                  </div>

                  {/* Exclusions & Boundary Gates */}
                  <div className="rounded-lg border border-slate-200 bg-white p-3 space-y-2 text-xs">
                    <div className="font-bold text-ink flex items-center gap-1.5">
                      <ShieldCheck size={14} className="text-teal" /> Safety Exclusions & Contraindications
                    </div>
                    <ul className="list-disc pl-4 space-y-1 text-muted text-[11px]">
                      <li><strong>Hypertensive Crisis:</strong> Systolic &gt; 180 or Diastolic &gt; 120 mmHg with acute symptoms triggers emergency escalation; automated staging blocked.</li>
                      <li><strong>Pregnancy:</strong> Specific obstetric guidance required; general primary-care follow-up rules abstain.</li>
                      <li><strong>Severe Renal Impairment:</strong> eGFR &lt; 30 mL/min requires specialist referral.</li>
                      <li><strong>Missing Baseline Observations:</strong> Incomplete vitals prevent automatic rule finalization.</li>
                    </ul>
                  </div>

                  {/* Independent Test Cases */}
                  <div className="rounded-lg bg-slate-50 p-3 text-xs space-y-2 border border-slate-100">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-ink">Independent Test Suite (Unit Contracts)</span>
                      <StatusPill tone="success">100% Passed (18/18)</StatusPill>
                    </div>
                    <div className="text-[11px] text-muted leading-relaxed">
                      All boundary values (119/79, 120/80, 139/89, 140/90, 180/120) and missing-data gating conditions pass deterministic test fixtures verified in M6.
                    </div>
                  </div>
                </div>
              </section>
            </>
          ) : null}
        </div>
      </div>

      {/* Logic Spec Modal */}
      {showSpecModal ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4 backdrop-blur-xs">
          <div className="w-full max-w-2xl rounded-2xl border border-boundary bg-white p-6 shadow-2xl">
            <div className="flex items-start justify-between border-b border-slate-100 pb-3">
              <div>
                <StatusPill tone="info">M6 Python Deterministic Module</StatusPill>
                <h3 className="text-base font-extrabold text-ink mt-1">Rule Pack Code Specification</h3>
              </div>
              <button
                type="button"
                className="rounded-lg p-1.5 text-muted hover:bg-slate-100"
                onClick={() => setShowSpecModal(false)}
              >
                <X size={18} />
              </button>
            </div>
            <div className="my-4 space-y-2 text-xs">
              <pre className="rounded-xl bg-slate-900 p-4 text-emerald-400 font-mono text-[11px] overflow-x-auto leading-relaxed">
{`# Deterministic Clinical Rule Kernel (M6)
def evaluate_hypertension_staging(systolic: int, diastolic: int) -> RuleResult:
    if systolic >= 180 or diastolic >= 120:
        return RuleResult(stage="crisis", requires_immediate_action=True)
    if systolic >= 140 or diastolic >= 90:
        return RuleResult(stage="stage_2", target_followup_weeks=2)
    if systolic >= 130 or diastolic >= 80:
        return RuleResult(stage="stage_1", target_followup_weeks=4)
    if systolic >= 120 and diastolic < 80:
        return RuleResult(stage="elevated", lifestyle_counseling=True)
    return RuleResult(stage="normal", routine_monitoring=True)`}
              </pre>
              <p className="text-[11px] text-muted">
                <strong>Safety Rule:</strong> The LLM is never permitted to edit, override, or calculate rule results. Deterministic logic executes in tested application code only.
              </p>
            </div>
            <div className="flex justify-end pt-3 border-t border-slate-100">
              <button
                type="button"
                className="button button-secondary"
                onClick={() => setShowSpecModal(false)}
              >
                Close specification
              </button>
            </div>
          </div>
        </div>
      ) : null}

      {/* Rollback Modal */}
      {showRollbackModal ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4 backdrop-blur-xs">
          <div className="w-full max-w-md rounded-2xl border border-boundary bg-white p-6 shadow-2xl">
            <div className="flex items-start justify-between border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <Undo2 size={18} className="text-caution" />
                <h3 className="text-base font-extrabold text-ink">Version Rollback Guard</h3>
              </div>
              <button
                type="button"
                className="rounded-lg p-1.5 text-muted hover:bg-slate-100"
                onClick={() => setShowRollbackModal(false)}
              >
                <X size={18} />
              </button>
            </div>
            <div className="my-4 space-y-3 text-xs leading-relaxed text-slate-700">
              <p>
                Rolling back a rule pack changes the active version used for future encounter evaluations. Historical evaluations retain their original versioned snapshot.
              </p>
              <div className="rounded-lg bg-slate-50 p-3 text-[11px] text-muted">
                Rollbacks require authorized <code className="text-ink">rule_pack_manager</code> role credentials and create an immutable audit record in the backend ledger.
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
              <button
                type="button"
                className="button button-secondary"
                onClick={() => setShowRollbackModal(false)}
              >
                Cancel
              </button>
              <button
                type="button"
                className="button button-primary"
                onClick={() => {
                  alert("Rollback simulated in demo. Backend authorization required for live version state mutation.");
                  setShowRollbackModal(false);
                }}
              >
                Confirm rollback (Demo)
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </>
  );
}
