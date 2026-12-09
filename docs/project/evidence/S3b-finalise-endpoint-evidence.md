# Step S3b evidence: finalisation gate for AI drafts (M12 item 20)

Status: engineering written; NOT yet verified. Owner runs the checks below.

## What it adds
- `POST /api/v1/ai/drafts/{run_id}/finalise` (clinician role). Calls `finalisation_blocker` first.
  Returns 409 `clinician_review_required` with no review, 409 `draft_rejected_by_clinician`
  after a rejection, 409 `draft_already_finalised` on a second attempt, 404 for an unknown run.
  Only a draft with outcome `draft` and an accepted or edited review can be finalised.
- `GET /api/v1/ai/drafts/{run_id}/finalisation` reads the record.
- Append-only table `ai_draft_finalisations` (migration 0014): tenant row-level security with
  FORCE on PostgreSQL, update and delete rejected, foreign keys to the run and the review.
- Audit event `ai.draft.finalised` with the finalisation id, review id and draft hash.
- CI grant for the application role on the new table.

## What it does not do
- No chart write-back, no EHR action, no medication or prescription action.
- No step-up authentication yet (the admin screen describes it as required on finalisation).
- The web "Accept and Attest" control records a review only. It does not call this endpoint yet.
- It does not make any draft clinically safe. A clinician decision is still required.

## Checks to run (from services/api, with the migrated test database)
`alembic upgrade head`, `alembic heads` (one head, 0014_m12_draft_finalisations),
`pytest -q`, `ruff check .`, `ruff format --check .`, `mypy app`.
