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
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-red-200 bg-red-50/70 p-3.5 text-xs shadow-xs">
        <div className="flex items-center gap-2.5 text-red-900">
          <ShieldAlert size={18} className="text-red-700 shrink-0" />
          <span>
            <strong>Clinical Rule Execution Blocked:</strong> Clinical rule execution is strictly blocked pending qualified clinician review and formal clinical approval. No clinical rule pack is approved or activated for live patient care.
          </span>
        </div>
        <StatusPill tone="danger">Execution Blocked</StatusPill>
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

                {/* Rule Pack Manifest & Governance State */}
                <div className="mt-4 space-y-3">
                  <div className="rounded-lg border border-red-200 bg-red-50/50 p-3 text-xs space-y-1.5">
                    <div className="font-bold text-red-900 flex items-center gap-1.5">
                      <ShieldAlert size={15} className="text-red-700" /> Clinical Rule Execution Blocked
                    </div>
                    <p className="text-[11px] text-red-800 leading-relaxed">
                      Clinical rule execution is strictly blocked pending qualified clinical review and formal regulatory/clinical sign-off. No clinical rule pack is authorized or activated for live patient care.
                    </p>
                  </div>

                  <h4 className="text-xs font-extrabold text-ink">Rule Pack Manifest & Parameter Schema</h4>
                  <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 text-xs">
                    <div className="rounded-lg border border-slate-100 bg-slate-50 p-2.5">
                      <div className="font-bold text-ink">Target Jurisdiction</div>
                      <div className="text-[11px] text-muted mt-0.5">Synthetic Jurisdiction {selectedPack.jurisdiction} (Engineering evaluation only)</div>
                    </div>
                    <div className="rounded-lg border border-slate-100 bg-slate-50 p-2.5">
                      <div className="font-bold text-ink">Workflow Lifecycle State</div>
                      <div className="text-[11px] text-muted mt-0.5 capitalize">{selectedPack.workflow_state} (Not clinically approved)</div>
                    </div>
                    <div className="rounded-lg border border-slate-100 bg-slate-50 p-2.5">
                      <div className="font-bold text-ink">Input Schema Requirements</div>
                      <div className="text-[11px] text-muted mt-0.5">Systolic (mmHg), Diastolic (mmHg), Timestamp, Site ID</div>
                    </div>
                    <div className="rounded-lg border border-slate-100 bg-slate-50 p-2.5">
                      <div className="font-bold text-ink">Abstention Policy</div>
                      <div className="text-[11px] text-muted mt-0.5">Mandatory abstention on missing, conflicted, or stale vitals</div>
                    </div>
                  </div>

                  {/* Governance & Lifecycle Safeguards */}
                  <div className="rounded-lg border border-slate-200 bg-white p-3 space-y-2 text-xs">
                    <div className="font-bold text-ink flex items-center gap-1.5">
                      <ShieldCheck size={14} className="text-teal" /> Multi-Clinician Approval Lifecycle
                    </div>
                    <p className="text-[11px] text-muted leading-relaxed">
                      Before any rule pack can be activated for clinical decision support, the platform requires multi-clinician adjudication, formal hazard analysis, and signed clinical safety sign-off. Candidate engineering manifests are restricted to technical testing environments.
                    </p>
                  </div>

                  {/* Independent Test Cases */}
                  <div className="rounded-lg bg-slate-50 p-3 text-xs space-y-2 border border-slate-100">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-ink">Engineering Unit Test Harness</span>
                      <StatusPill tone="neutral">Software Tests Only (18 fixtures)</StatusPill>
                    </div>
                    <div className="text-[11px] text-muted leading-relaxed">
                      Software unit test fixtures verify technical input schema validation and parser boundaries only. These are NOT clinician-adjudicated clinical expected outputs and carry zero clinical endorsement or treatment guidance.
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
                <StatusPill tone="neutral">Candidate Rule Kernel Interface</StatusPill>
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
{`# Candidate Rule Kernel Interface (M6 Architecture Boundary)
# Clinical rule execution is BLOCKED pending clinical approval.

class RuleEvaluationRequest:
    case_id: str
    jurisdiction: str  # e.g. "ZZ"
    facts: list[FactItem]

class CandidateRuleKernel:
    """
    Candidate interface contract.
    Automated treatment advice and diagnostic claims are strictly forbidden.
    Execution requires approved manifest and signed clinical approval.
    """
    def validate_inputs(self, request: RuleEvaluationRequest) -> ValidationResult:
        # Technical schema validation: types, units, and timestamps
        ...

    def evaluate(self, request: RuleEvaluationRequest) -> RuleOutput:
        # Live execution is BLOCKED pending clinical approval
        raise ClinicalApprovalRequiredError(
            "Clinical rule execution blocked: requires qualified clinical review and sign-off."
        )`}
              </pre>
              <p className="text-[11px] text-muted">
                <strong>Safety Architecture:</strong> Rule kernels operate under deterministic boundaries in application code. Live execution is blocked until formal clinical sign-off is completed. No clinical recommendations are generated.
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
