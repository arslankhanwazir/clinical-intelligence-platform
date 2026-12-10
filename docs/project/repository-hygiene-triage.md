# Repository Hygiene & Triage Report (T10 — DRAFT)

**Status:** `DRAFT` — Read-only triage prepared on branch `fix/t10-cleanup` from `main` (`ae35acf`). Per task instructions, **no branch was deleted, no PR was closed, and no `LICENSE` file was added without an owner decision**.

## 1. Open GitHub Pull Requests (`5` open)

Verified against `https://api.github.com/repos/arslankhanwazir/clinical-intelligence-platform/pulls?state=open` and `git log origin/main..<head>`:

| PR | Title | Head Branch | Base Branch | Draft | Unmerged Commits Not in `origin/main` | Owner Action (`O7`) |
|---|---|---|---|---|---|---|
| `#23` | SYNTELIO frontend visual completion | `feature/syntelio-frontend-finish` | `feature/m11-deployment-hardening` | Yes | `0` | Superseded by ADR-0007 / `main`; candidate to close |
| `#20` | M8 close-out: canonical local AI gateway and server-enforced synthetic inputs | `feature/m8-ai-synthesis-verifier-closeout` | `feature/m7-evidence-provenance` | Yes | `0` | Already in `main`; candidate to close |
| `#17` | M7 synthetic evidence pipeline: page provenance, rights and freshness gates | `feature/m7-evidence-provenance` | `feature/m6-rule-gating-kernel` | No | `0` | Already in `main`; candidate to close |
| `#16` | M1/M2 remote close-out: clinical reviewer, source rights and DRAP evidence pack | `m1-m2-remote-closeout-2026-11-29` | `main` | No | `11` commits (`8 files changed, 457 insertions(+)`) | **Review before closing** |
| `#14` | Research: competitive and clinical evidence review (29 Nov 2026) | `research/competitive-evidence-review-2026-11-29` | `main` | No | `3` commits (`3 files changed, 377 insertions(+)`) | **Review before closing** |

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
- `origin/fix/t7-patient-reads` (active T7 task branch on remote)
- `origin/fix/t8-model-writeup` (active T8 task branch on remote)
- `origin/m1-m2-remote-closeout-2026-11-29` (head of open PR #16)
- `origin/research/competitive-evidence-review-2026-11-29` (head of open PR #14)

### 2.3 Unmerged Local Branch Kept Intact
- `work/s5-prompt-v1.2` (`0211ab0`, experimental v1.2.0 prompt that scored `0 of 9` schema errors) — **keep unmerged; never merge into `main`.**

## 3. Web Lint in CI Verification

- Verified in `.github/workflows/m10-security-qa.yml` (`frontend-regression` job): CI already executes `npm run typecheck`, `npm run lint`, `npm run build`, and `npx playwright test tests/m9` in working directory `web`.

## 4. Decisions Required Before Cleanup / Release (`O1`, `O7`)

1. **Repository visibility & Licence (`O1` — DECISION REQUIRED):** Repository currently has no `LICENSE` file and `README.md` marks licence as undecided (`Not yet chosen. This is an owner decision.`). Decide whether to make the repository private (`O1`), or keep it public and add an open-source license or explicit "All rights reserved" notice.
2. **PRs & Branch Cleanup (`O7` — Owner Confirmation Required):** Confirm which of PRs `#23`, `#20`, `#17`, `#16`, `#14` to close and which merged/superseded branches above to delete.
