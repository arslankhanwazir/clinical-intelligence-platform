# Repository Hygiene & Triage Report (T10 — DRAFT)

**Status:** `DRAFT` — Read-only triage prepared on branch `fix/t10-cleanup` from `main` (`ae35acf`). Per task instructions, **no branch was deleted, no PR was closed, and no `LICENSE` file was added without an owner decision**.

## 1. GitHub Pull Requests (`0` open; all `51` pull requests are closed)

Verified against `https://api.github.com/repos/arslankhanwazir/clinical-intelligence-platform/pulls?state=all&per_page=100` (`44` merged, `7` closed without merge):

| PR | Status | Head Branch | Base Branch | Title |
|---|---|---|---|---|
| `#51` | merged | `docs/readme-current` | `main` | docs(readme): mark T7 merged, D9 resolved, and state the proprietary licence |
| `#50` | merged | `chore/licence` | `main` | chore: add proprietary licence (all rights reserved; synthetic demonstration) |
| `#49` | merged | `fix/t11-final` | `main` | test(t11): add E5 second-reviewer and no-EHR-writeback regression tests |
| `#48` | merged | `fix/t15-untrack-nextenv` | `main` | chore(t15): untrack generated web/next-env.d.ts |
| `#47` | merged | `fix/t16-measurement` | `main` | docs(t16): fill host PC specs in S7b measurement evidence and keep limit placeholder |
| `#46` | merged | `fix/t14-s5-limitation` | `main` | docs(t14): add S5 accepted limitation record and link from checklist |
| `#45` | merged | `fix/t10-cleanup` | `main` | docs(t10): record repository hygiene triage and pending decisions |
| `#44` | merged | `fix/t9-docs` | `main` | docs(t9): update README, ADR-0007, readiness checklist, and evidence map |
| `#43` | merged | `fix/t8-model-writeup` | `main` | docs(t8): document POS-CTRL-001 and ADV-INSUFF-001 failure triage |
| `#42` | merged | `fix/t7-patient-reads` | `main` | feat(t7): wire patient and timeline reads and label fixture screens |
| `#41` | merged | `fix/t5-t6` | `main` | Fix/t5 t6 |
| `#40` | merged | `fix/audit-tasks` | `main` | Fix/audit tasksFix audit tasks T1 to T4 (CI gate, digest, audit chain, auth wiring) |
| `#39` | merged | `docs/measurement-evidence` | `main` | docs: target PC measurement evidence (3 runs, llama3.2:1b, 7 of 9 each) |
| `#38` | merged | `docs/runbooks-drill-benchmark-e8` | `main` | docs: restore drill runbook, target PC measurement runbook, E8 mapping |
| `#37` | merged | `docs/readiness-checklist` | `main` | docs: production readiness checklist (8 Dec 2026): done, open, blocked |
| `#36` | merged | `accept-adr-0007` | `feature/syntelio-v2-command-center` | docs: accept ADR-0007 canonical frontend line |
| `#35` | merged | `feature/syntelio-v2-command-center` | `main` | Frontend line: S2–S9 backend, redesigned UI, pilot drafts (not for merge until owner checks) |
| `#34` | merged | `work/e7-threat-hazard` | `feature/syntelio-v2-command-center` | docs(e7): threat model and hazard register refresh (no ratings assigned) |
| `#33` | merged | `work/e6-pilot-drafts` | `feature/syntelio-v2-command-center` | docs(e6): pilot document drafts (DRAFT, not approved) |
| `#32` | merged | `work/e4-digest` | `feature/syntelio-v2-command-center` | feat(api): record the Ollama model digest on each decision run (E4) |
| `#31` | merged | `work/e1-e2` | `feature/syntelio-v2-command-center` | feat(web): finalise after clinician decision (E1); in-page notices replace dialogs |
| `#30` | merged | `docs-readme-update` | `feature/syntelio-v2-command-center` | docs: update README with verified status and safety boundaries |
| `#29` | merged | `s3-finalise-endpoint` | `feature/syntelio-v2-command-center` | feat(api): finalise endpoint gated on clinician review (S3) |
| `#28` | merged | `s6-keyboard-motion-tests` | `feature/syntelio-v2-command-center` | test(s6): keyboard and reduced-motion checks on all main routes |
| `#27` | merged | `s1-frontend-adr` | `feature/syntelio-v2-command-center` | docs(s1): ADR-0007 canonical frontend line (proposed) |
| `#26` | merged | `integrate/s5-s8-s9` | `feature/syntelio-v2-command-center` | Integrate/s5 s8 s9 |
| `#25` | merged | `integrate/s2-s4` | `feature/syntelio-v2-command-center` | Integrate/s2 s4 |
| `#24` | merged | `feature/m12-decision-run` | `main` | Feature/m12 decision run |
| `#23` | closed | `feature/syntelio-frontend-finish` | `feature/m11-deployment-hardening` | SYNTELIO frontend visual completion |
| `#22` | merged | `feature/provider-smoke-tests` | `feature/m9-clinical-workspace` | Add isolated three-provider smoke tests and competitor benchmark |
| `#21` | merged | `feature/m10-clinical-evaluation-security-qa` | `feature/m9-clinical-workspace` | M10: synthetic clinical evaluation and security QA |
| `#20` | closed | `feature/m8-ai-synthesis-verifier-closeout` | `feature/m7-evidence-provenance` | M8 close-out: canonical local AI gateway and server-enforced synthetic inputs |
| `#19` | closed | `feature/m8-ai-synthesis-verifier` | `feature/m7-evidence-provenance` | M8: local AI draft gateway, evidence verifier and safe abstention |
| `#18` | closed | `feature/m8-synthesis-verification` | `feature/m7-evidence-provenance` | M8: local synthesis gateway and deterministic verification |
| `#17` | closed | `feature/m7-evidence-provenance` | `feature/m6-rule-gating-kernel` | M7 synthetic evidence pipeline: page provenance, rights and freshness gates |
| `#16` | closed | `m1-m2-remote-closeout-2026-11-29` | `main` | M1/M2 remote close-out: clinical reviewer, source rights and DRAP evidence pack |
| `#15` | merged | `feature/m6-rule-gating-kernel` | `main` | M6 technical foundation: immutable rule-pack registry and safe evaluator |
| `#14` | closed | `research/competitive-evidence-review-2026-11-29` | `main` | Research: competitive and clinical evidence review (29 Nov 2026) |
| `#13` | merged | `docs/m5-main-status-consistency` | `main` | docs: reconcile M5 status after merge |
| `#12` | merged | `docs/m5-merge-status` | `main` | docs: record M5 merge on main |
| `#11` | merged | `feat/m5-patient-context-contract` | `main` | feat: complete M5 synthetic patient context foundation |
| `#10` | merged | `chore/m4-quality-gates` | `main` | chore: complete M4 API quality gates |
| `#9` | merged | `fix/m4-hardening` | `main` | feat: harden M4 tenant authorization and API security |
| `#8` | merged | `fix/m4-ci-migrations` | `main` | fix: apply database migrations before API CI tests |
| `#7` | merged | `m4/secure-platform-foundation` | `main` | feat: establish NORTHSTAR secure API foundation |
| `#6` | merged | `m3/architecture-security` | `main` | docs: record M3 architecture owner approval |
| `#5` | merged | `m3/architecture-security` | `main` | docs: approve M3 architecture for synthetic development |
| `#4` | merged | `m1-m2/final-owner-work-20261128` | `main` | docs: finalize owner-controlled M1 and M2 review package |
| `#3` | merged | `m2/clinical-safety-regulatory` | `main` | docs: prepare M2 clinical safety and regulatory review |
| `#2` | merged | `m1/product-owner-approval` | `main` | docs: record M1 product-owner approval and clarifications |
| `#1` | merged | `m0/close-out` | `main` | docs: close independent project foundation milestone |

## 2. Remote Branches Triage (`git branch -r`)

### 2.1 Merged into `origin/main` (`45` branches excluding `origin/main` and `origin/HEAD`)
Candidates for deletion only after owner approval (`O7`):
- `origin/accept-adr-0007`
- `origin/chore/m4-quality-gates`
- `origin/docs-readme-update`
- `origin/docs/m5-main-merge-closeout`
- `origin/docs/m5-main-status-consistency`
- `origin/docs/measurement-evidence`
- `origin/docs/readiness-checklist`
- `origin/docs/runbooks-drill-benchmark-e8`
- `origin/feat/m5-patient-context-contract`
- `origin/feature/m10-clinical-evaluation-security-qa`
- `origin/feature/m11-deployment-hardening`
- `origin/feature/m12-context-flags`
- `origin/feature/m12-decision-run`
- `origin/feature/m12-model-remediation`
- `origin/feature/m12-review-event`
- `origin/feature/m12-stored-context-fingerprint`
- `origin/feature/m6-rule-gating-kernel`
- `origin/feature/m7-evidence-provenance`
- `origin/feature/m8-ai-synthesis-verifier`
- `origin/feature/m8-ai-synthesis-verifier-closeout`
- `origin/feature/m9-clinical-workspace`
- `origin/feature/provider-smoke-tests`
- `origin/feature/syntelio-frontend-finish`
- `origin/feature/syntelio-v2-command-center`
- `origin/fix/audit-tasks`
- `origin/fix/m4-ci-migrations`
- `origin/fix/m4-hardening`
- `origin/integrate/s2-s4`
- `origin/integrate/s5-s8-s9`
- `origin/m0/close-out`
- `origin/m1-m2/final-owner-work-20261128`
- `origin/m1/product-owner-approval`
- `origin/m2/clinical-safety-regulatory`
- `origin/m3/architecture-security`
- `origin/m4/secure-platform-foundation`
- `origin/s1-frontend-adr`
- `origin/s3-finalise-endpoint`
- `origin/s6-keyboard-motion-tests`
- `origin/s8-patient-audit-adr`
- `origin/s9-evidence-map`
- `origin/work/e1-e2`
- `origin/work/e4-digest`
- `origin/work/e6-pilot-drafts`
- `origin/work/e7-threat-hazard`
- `origin/work/m7-evidence-rebase`

### 2.2 Unmerged Remote Branches (`8` branches — do NOT delete without explicit owner sign-off)
- `origin/feature/m9-frontend-workspace` (`49 files changed, 3694 insertions(+), 6 deletions(-)` from merge-base; older pre-SYNTELIO M9 scaffold superseded by ADR-0007 / PR #35)
- `origin/feature/m8-synthesis-verification` (`20 files changed, 1779 insertions(+), 6 deletions(-)` from merge-base; older M8 line superseded by merged M8 PRs)
- `origin/docs/m5-merge-status` (`6 files changed, 11 insertions(+), 11 deletions(-)` from merge-base)
- `origin/fix/t5-t6` (prior T5/T6 remote branch; T5 and T6 Option B are now on `main`)
- `origin/fix/t7-patient-reads` (merged via PR `#42`)
- `origin/fix/t8-model-writeup` (merged via PR `#43`)
- `origin/m1-m2-remote-closeout-2026-11-29` (head of closed PR `#16`)
- `origin/research/competitive-evidence-review-2026-11-29` (head of closed PR `#14`)

### 2.3 Unmerged Local Branch Kept Intact
- `work/s5-prompt-v1.2` (`0211ab0`, experimental v1.2.0 prompt that scored `0 of 9` schema errors) — **keep unmerged; never merge into `main`.**

## 3. Web Lint in CI Verification

- Verified in `.github/workflows/m10-security-qa.yml` (`frontend-regression` job): CI already executes `npm run typecheck`, `npm run lint`, `npm run build`, and `npx playwright test tests/m9` in working directory `web`.

## 4. Decisions Required Before Cleanup / Release (`O1`, `O7`)

1. **Repository visibility & Licence (`O1` — Updated 2026-12-10):** A proprietary `LICENSE` (`All rights reserved`) was added via PR `#50` / `#51`. Decide whether the repository should remain public or become private (`O1`).
2. **Branch Cleanup (`O7` — Owner Confirmation Required):** All `51` PRs are closed (`44` merged, `7` closed without merge). Confirm which merged/superseded remote branches above to delete.
