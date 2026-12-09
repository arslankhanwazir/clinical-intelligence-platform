"use client";

import { useCallback, useEffect, useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import {
  ChevronRight, FileCode, GitCommit, Pause, Play, ShieldAlert, ShieldCheck, Undo2, X, Activity
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusPill } from "@/components/status-pill";
import { AnimatedNumber } from "@/components/animated-number";
import { DataSourceKind, fetchRulePacks, RulePackItem } from "@/lib/api-client";
import { useSessionAuth } from "@/lib/session-context";
import { formatDate } from "@/lib/utils";

const LIFECYCLE = ["draft", "submitted", "approved", "activated"] as const;
const lifecycleIndex = (state: string) => {
  const i = LIFECYCLE.indexOf(state as (typeof LIFECYCLE)[number]);
  return i < 0 ? 0 : i;
};

const CODE_SPEC = `# Candidate Rule Kernel Interface (M6 Architecture Boundary)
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
        )`;

export function RulePacksWorkspace() {
  const { auth } = useSessionAuth();
  const [notice, setNotice] = useState<string | null>(null);
  const reduceMotion = useReducedMotion();
  const [rulePacks, setRulePacks] = useState<RulePackItem[]>([]);
  const [sourceKind, setSourceKind] = useState<DataSourceKind>("synthetic");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [selectedPack, setSelectedPack] = useState<RulePackItem | null>(null);
  const [showSpecModal, setShowSpecModal] = useState(false);
  const [showRollbackModal, setShowRollbackModal] = useState(false);
  const [livePaused, setLivePaused] = useState(false);

  const loadRulePacks = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await fetchRulePacks(auth ?? undefined);
      setRulePacks(result.data);
      setSourceKind(result.source);
      setSelectedPack(result.data[0] ?? null);
    } catch (err) {
      setRulePacks([]);
      setSelectedPack(null);
      setSourceKind("live");
      setError(err instanceof Error ? err.message : "Failed to load rule packs");
    } finally {
      setLoading(false);
    }
  }, [auth]);

  useEffect(() => {
    void loadRulePacks();
  }, [loadRulePacks]);

  const activatedCount = rulePacks.filter((p) => p.workflow_state === "activated").length;
  const submittedCount = rulePacks.filter((p) => p.workflow_state === "submitted").length;
  const stats = [
    { label: "Packs registered", value: rulePacks.length, note: "Versioned registry entries" },
    { label: "Awaiting sign-off", value: submittedCount, note: "Submitted for clinician review" },
    { label: "Activated for care", value: activatedCount, note: "Zero clinical activations" },
    { label: "Engineering fixtures", value: 18, note: "Software tests only" }
  ];

  const current = selectedPack ? lifecycleIndex(selectedPack.workflow_state) : 0;

  return (
    <div className={`rp-live${livePaused ? " is-paused" : ""}`}>
      {notice ? (
        <div role="status" className="glass-panel mt-3 p-3 text-xs leading-relaxed">
          <strong>Demonstration notice:</strong> {notice}
        </div>
      ) : null}
      <PageHeading
        eyebrow="M6 · deterministic clinical rules"
        title="Rule Packs"
        description="Versioned clinical rule pack registry, input schemas, deterministic threshold logic, change diffs, and reviewer approval lifecycle."
        action={
          <div className="flex items-center gap-2">
            <button type="button" className="button button-secondary" onClick={() => setShowSpecModal(true)}>
              <FileCode size={14} /> View logic specification
            </button>
          </div>
        }
      />

      {/* Live status strip */}
      <div className="rp-status glass-panel">
        <div className="rp-status-left">
          <span className="rp-heartbeat" aria-hidden="true"><span /></span>
          <span className="rp-status-text">Rule engine: <strong>standby</strong> · evaluation gate closed</span>
        </div>
        <button type="button" className="rp-pause" aria-pressed={livePaused} onClick={() => setLivePaused((v) => !v)}>
          {livePaused ? <Play size={12} /> : <Pause size={12} />} {livePaused ? "Play live motion" : "Pause live motion"}
        </button>
      </div>

      {/* Gating & Clinical Disclaimer */}
      <div className="rp-blocked glass-panel">
        <div className="rp-blocked-text">
          <ShieldAlert size={18} className="rp-blocked-ico" />
          <span>
            <strong>Clinical Rule Execution Blocked:</strong> Clinical rule execution is strictly blocked pending qualified clinician review and formal clinical approval. No clinical rule pack is approved or activated for live patient care.
          </span>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <StatusPill tone={sourceKind === "live" ? "success" : "neutral"}>
            {sourceKind === "live" ? "Live API" : "Synthetic fixture"}
          </StatusPill>
          <StatusPill tone="danger">Execution Blocked</StatusPill>
        </div>
      </div>

      {error ? (
        <div role="alert" className="glass-panel mt-3 flex items-center justify-between gap-3 border border-rose-300 bg-rose-50/90 p-3 text-xs text-rose-900">
          <span><strong>Live API request failed:</strong> {error}</span>
          <button type="button" className="button button-secondary !py-1 !text-xs" onClick={() => void loadRulePacks()}>Retry</button>
        </div>
      ) : null}

      {/* Counters */}
      <section className="rp-stats" aria-label="Rule pack summary">
        {stats.map((s, i) => (
          <div key={s.label} className="rp-stat glass-panel" style={{ animationDelay: `${i * 0.08}s` }}>
            <span className="data-label">{s.label}</span>
            <AnimatedNumber value={s.value} className="rp-stat-value" />
            <span className="rp-stat-note">{s.note}</span>
          </div>
        ))}
      </section>

      <div className="rp-grid">
        {/* Inventory */}
        <section className="rp-card glass-panel" aria-labelledby="rule-packs-list-heading">
          <div className="rp-head">
            <div>
              <h2 id="rule-packs-list-heading" className="rp-title">Rule Pack Inventory</h2>
              <p className="rp-sub">Registered rule versions and workflow state</p>
            </div>
            <StatusPill tone="info">{rulePacks.length} packs registered</StatusPill>
          </div>
          <ul className="rp-list">
            {loading ? (
              <li className="rp-empty">Loading rule packs...</li>
            ) : error ? (
              <li className="rp-empty">Unable to load live rule packs.</li>
            ) : (
              rulePacks.map((pack, index) => {
                const isSelected = selectedPack?.id === pack.id;
                return (
                  <li key={pack.id} className="rp-item-wrap" style={{ animationDelay: `${0.06 + index * 0.07}s` }}>
                    <button
                      type="button"
                      onClick={() => setSelectedPack(pack)}
                      aria-pressed={isSelected}
                      className={`rp-item${isSelected ? " is-selected" : ""}`}
                    >
                      {isSelected ? (
                        <motion.span layoutId="rp-selected" className="rp-selected-pill" aria-hidden="true" transition={reduceMotion ? { duration: 0 } : { type: "spring", stiffness: 420, damping: 36 }} />
                      ) : null}
                      <div className="rp-item-body">
                        <div className="rp-item-top">
                          <span className="rp-id">{pack.rule_pack_id}</span>
                          <span className="rp-ver">v{pack.version}</span>
                          <StatusPill tone={pack.workflow_state === "activated" ? "success" : pack.workflow_state === "submitted" ? "warning" : "neutral"}>
                            {pack.workflow_state}
                          </StatusPill>
                        </div>
                        <div className="rp-item-title">{pack.title}</div>
                        <div className="rp-item-meta">Guideline reference: {pack.guideline_source_id ?? "SYNTH-SRC-014"} · Created: {formatDate(pack.created_at)}</div>
                      </div>
                      <ChevronRight size={15} className="rp-chev" />
                    </button>
                  </li>
                );
              })
            )}
          </ul>
        </section>

        {/* Details */}
        <div className="rp-detail-col">
          {selectedPack ? (
            <section className="rp-card rp-detail glass-panel">
              <div className="rp-head">
                <div>
                  <span className="data-label">Selected Specification</span>
                  <h3 className="rp-detail-title">{selectedPack.title}</h3>
                  <div className="rp-detail-meta">
                    <span>ID: {selectedPack.rule_pack_id}</span><span>·</span>
                    <span>Version: {selectedPack.version}</span><span>·</span>
                    <span>Jurisdiction: {selectedPack.jurisdiction}</span>
                  </div>
                </div>
                <button type="button" className="button button-secondary !py-1.5 !text-xs" onClick={() => setShowRollbackModal(true)}>
                  <Undo2 size={13} /> Roll back version
                </button>
              </div>

              {/* Lifecycle rail */}
              <div className="rp-lifecycle" aria-label={`Lifecycle: ${selectedPack.workflow_state}`}>
                <div className="rp-rail">
                  <motion.div
                    className="rp-rail-fill"
                    initial={false}
                    animate={{ scaleX: LIFECYCLE.length > 1 ? current / (LIFECYCLE.length - 1) : 0 }}
                    transition={reduceMotion ? { duration: 0 } : { duration: 0.9, ease: [0.2, 0.8, 0.2, 1] }}
                  />
                  <span className="rp-signal" aria-hidden="true" />
                </div>
                <ol className="rp-steps">
                  {LIFECYCLE.map((s, i) => (
                    <li key={s} className={i < current ? "is-done" : i === current ? "is-current" : "is-todo"}>
                      <span className="rp-node"><GitCommit size={11} /></span>
                      <span className="rp-step-label">{s}</span>
                    </li>
                  ))}
                </ol>
              </div>

              <div className="rp-blocked-mini">
                <div className="rp-blocked-mini-head"><ShieldAlert size={15} /> Clinical Rule Execution Blocked</div>
                <p>Clinical rule execution is strictly blocked pending qualified clinical review and formal regulatory/clinical sign-off. No clinical rule pack is authorized or activated for live patient care.</p>
              </div>

              <h4 className="rp-h4">Rule Pack Manifest &amp; Parameter Schema</h4>
              <div className="rp-manifest">
                <div className="rp-cell"><div className="rp-cell-title">Target Jurisdiction</div><div className="rp-cell-body">Synthetic Jurisdiction {selectedPack.jurisdiction} (Engineering evaluation only)</div></div>
                <div className="rp-cell"><div className="rp-cell-title">Workflow Lifecycle State</div><div className="rp-cell-body capitalize">{selectedPack.workflow_state} (Not clinically approved)</div></div>
                <div className="rp-cell"><div className="rp-cell-title">Input Schema Requirements</div><div className="rp-cell-body">Systolic (mmHg), Diastolic (mmHg), Timestamp, Site ID</div></div>
                <div className="rp-cell"><div className="rp-cell-title">Abstention Policy</div><div className="rp-cell-body">Mandatory abstention on missing, conflicted, or stale vitals</div></div>
              </div>

              <div className="rp-gov">
                <div className="rp-gov-title"><ShieldCheck size={14} /> Multi-Clinician Approval Lifecycle</div>
                <p>Before any rule pack can be activated for clinical decision support, the platform requires multi-clinician adjudication, formal hazard analysis, and signed clinical safety sign-off. Candidate engineering manifests are restricted to technical testing environments.</p>
              </div>

              <div className="rp-harness">
                <div className="rp-harness-head">
                  <span>Engineering Unit Test Harness</span>
                  <StatusPill tone="neutral">Software Tests Only (18 fixtures)</StatusPill>
                </div>
                <p>Software unit test fixtures verify technical input schema validation and parser boundaries only. These are NOT clinician-adjudicated clinical expected outputs and carry zero clinical endorsement or treatment guidance.</p>
              </div>
            </section>
          ) : null}
        </div>
      </div>

      {/* Logic Spec Modal */}
      <AnimatePresence>
        {showSpecModal ? (
          <motion.div key="spec" className="rp-overlay" role="presentation" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: reduceMotion ? 0 : 0.25 }}>
            <motion.div
              role="dialog"
              aria-modal="true"
              aria-labelledby="spec-title"
              className="rp-dialog rp-dialog-wide glass-panel"
              initial={reduceMotion ? false : { y: 36, rotateX: -12, scale: 0.96 }}
              animate={{ y: 0, rotateX: 0, scale: 1 }}
              exit={reduceMotion ? {} : { y: 24, rotateX: -8, scale: 0.97 }}
              transition={{ type: "spring", stiffness: 240, damping: 26 }}
            >
              <div className="rp-dialog-head">
                <div>
                  <StatusPill tone="neutral">Candidate Rule Kernel Interface</StatusPill>
                  <h3 id="spec-title" className="rp-dialog-title">Rule Pack Code Specification</h3>
                </div>
                <button type="button" className="rp-close" onClick={() => setShowSpecModal(false)} aria-label="Close code specification">
                  <X size={18} />
                </button>
              </div>
              <div className="rp-code-wrap">
                <pre className="rp-code">{CODE_SPEC}</pre>
              </div>
              <p className="rp-dialog-note"><strong>Safety Architecture:</strong> Rule kernels operate under deterministic boundaries in application code. Live execution is blocked until formal clinical sign-off is completed. No clinical recommendations are generated.</p>
              <div className="rp-dialog-foot">
                <button type="button" className="button button-secondary" onClick={() => setShowSpecModal(false)}>Close specification</button>
              </div>
            </motion.div>
          </motion.div>
        ) : null}
      </AnimatePresence>

      {/* Rollback Guard */}
      <AnimatePresence>
        {showRollbackModal ? (
          <motion.div key="rollback" className="rp-overlay" role="presentation" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: reduceMotion ? 0 : 0.25 }}>
            <motion.div
              role="dialog"
              aria-modal="true"
              aria-labelledby="rollback-title"
              className="rp-dialog glass-panel"
              initial={reduceMotion ? false : { y: 36, rotateX: -12, scale: 0.96 }}
              animate={{ y: 0, rotateX: 0, scale: 1 }}
              exit={reduceMotion ? {} : { y: 24, rotateX: -8, scale: 0.97 }}
              transition={{ type: "spring", stiffness: 240, damping: 26 }}
            >
              <div className="rp-dialog-head">
                <div className="rp-dialog-title-row">
                  <Undo2 size={18} className="rp-caution-ico" />
                  <h3 id="rollback-title" className="rp-dialog-title">Version Rollback Guard</h3>
                </div>
                <button type="button" className="rp-close" onClick={() => setShowRollbackModal(false)} aria-label="Close rollback guard">
                  <X size={18} />
                </button>
              </div>
              <p className="rp-dialog-body">
                Rolling back a rule pack changes the active version used for future encounter evaluations. Historical evaluations retain their original versioned snapshot.
              </p>
              <div className="rp-dialog-box">
                Rollbacks require authorized <code>rule_pack_manager</code> role credentials and create an immutable audit record in the backend ledger.
              </div>
              <div className="rp-dialog-foot rp-dialog-foot-2">
                <button type="button" className="button button-secondary" onClick={() => setShowRollbackModal(false)}>Cancel</button>
                <button
                  type="button"
                  className="button button-primary"
                  onClick={() => {
                    setNotice("Rollback simulated in demo. Backend authorization required for live version state mutation.");
                    setShowRollbackModal(false);
                  }}
                >
                  Confirm rollback (Demo)
                </button>
              </div>
            </motion.div>
          </motion.div>
        ) : null}
      </AnimatePresence>

      <div className="rp-foot"><Activity size={12} aria-hidden="true" /> Live indicators animate for presentation. They do not reflect a running rule engine.</div>
    </div>
  );
}
